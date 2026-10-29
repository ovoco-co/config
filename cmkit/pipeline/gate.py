"""The gate: judge one commit with the Change rule and stop the build."""

import json
import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from cmkit import output, table
from cmkit import settings as settings_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.change import listing
from cmkit.errors import Failure
from cmkit.governance import settle
from cmkit.record import load_code, load_work_items, store

__all__ = ["Client", "NotOnBranch", "Reader", "Result", "command", "run"]

VARIABLE = "BUILD_SOURCEVERSION"


class NotOnBranch(Exception):
    """The commit is not on the integration branch in the store."""


class Reader(load_work_items.Reader, load_code.CodeReader, Protocol):
    """What the gate needs: both loaders' calls, and the commits a commit reaches."""

    def commit_reach(self, project: str, repository_id: str, commit: str) -> list[str]:
        """Return the id of every commit the commit reaches, itself included."""
        ...


@dataclass
class Result:
    """The gate's verdict on one commit."""

    commit: str
    row: dict[str, Any]
    exit: int
    evidence: Path
    loads: dict[str, Any] = field(default_factory=dict)
    flagged: list[dict[str, Any]] = field(default_factory=list)
    decisions: str = ""


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    settings: settings_module.Settings, reader: Reader, folder: Path, commit: str, load: bool
) -> Result:
    """Judge the commit, with the loads of the work items and the code section's repository.

    The command gives settings with the repository judged in the code section's place.

    Outcomes: the loads run unless load is False; the evidence is written and the result
    returned, with exit 0 when the commit passes and, with the loads, each commit of the branch
    it reaches passes too; exit 1 otherwise. Without the loads it judges the one commit.
    """
    store.create(folder)
    applied = settle.apply(settings, folder)
    loads: dict[str, Any] = {}
    if load:
        loads["work-items"] = asdict(load_work_items.load(settings, reader, folder, dry_run=False))
        alone = replace(settings, more_repositories={})
        loads["code"] = asdict(load_code.load(alone, reader, folder, dry_run=False))
    rows = {r["Commit"]: r for r in listing.rows(settings, folder)}
    branch = settings.integration_branch
    with store.connect(folder) as db:
        whole = settle.matching(db, settings.require_repository(), branch, commit)
    problem = settle.unfound(commit, whole, branch)
    row = None if problem else rows.get(whole[0][:8])
    if row is None:
        raise NotOnBranch(problem or f"Commit {commit} is not on {branch} in the store")
    commit = whole[0]
    flagged: list[dict[str, Any]] = []
    if load:
        _, project = settings.require_work_tracking()
        repository_id, _ = reader.repository(project, settings.require_repository())
        reach = {found[:8] for found in reader.commit_reach(project, repository_id, commit)}
        flagged = [
            r
            for short, r in rows.items()
            if short in reach and short != commit[:8] and r["Status"] not in listing.PASSING
        ]
    code = 0 if row["Status"] in listing.PASSING and not flagged else 1
    recorded = f"{row['Status']}, {len(flagged)} flagged beneath" if flagged else row["Status"]
    ran_at = _now()
    stamp = ran_at.replace("-", "").replace(":", "").replace("T", "-").rstrip("Z")
    evidence_folder = output.folder(settings.output_folder) / "evidence"
    evidence_folder.mkdir(exist_ok=True)
    with store.connect(folder) as db:
        cursor = db.execute(
            "INSERT INTO gate_run"
            " (commit_id, repository, status, pull_request_id, change_id, ran_at, evidence)"
            " VALUES (?,?,?,?,?,?,?)",
            (
                commit,
                settings.repository,
                recorded,
                row["Pull request"] or None,
                row["Change"] or None,
                ran_at,
                "",
            ),
        )
        run_id = cursor.lastrowid
        evidence = evidence_folder / f"gate-{row['Commit']}-{stamp}-{run_id}.json"
        evidence.write_text(
            json.dumps(
                {
                    "workspace": settings.name,
                    "network": settings.network,
                    "project": settings.project,
                    "repository": settings.repository,
                    "commit": commit,
                    "decisions": None
                    if applied is None
                    else {
                        "file": applied.file,
                        "controlled_from": applied.controlled_from,
                        "by": applied.by,
                        "accepted": applied.accepted,
                    },
                    "ran_at": ran_at,
                    "row": row,
                    "flagged": flagged,
                    "loads": loads,
                    "exit": code,
                },
                indent=2,
            )
        )
        db.execute(
            "UPDATE gate_run SET evidence = ? WHERE id = ?",
            (output.shown(evidence, folder), run_id),
        )
        db.commit()
    return Result(commit, row, code, evidence, loads, flagged, applied.text() if applied else "")


def build_variable(evidence: Path, environment: Mapping[str, str]) -> str | None:
    """Return the line that names the evidence folder to the build, or None outside a build.

    Outcomes: Azure Pipelines sets TF_BUILD to True in a build, and the line sets cmGateEvidence
    there, so the step that publishes the evidence runs only where the gate wrote some.
    """
    if environment.get("TF_BUILD", "").lower() != "true":
        return None
    return f"##vso[task.setvariable variable=cmGateEvidence]{evidence.parent}"


def command(
    settings: settings_module.Settings,
    commit: str | None,
    load: bool,
    as_json: bool,
    repository: str | None = None,
) -> tuple[int, str]:
    """Run the gate from the command, on the repository given, else the build's."""
    commit = commit or os.environ.get(VARIABLE)
    if not commit:
        raise Failure(f"No commit: pass --commit or set {VARIABLE}")
    try:
        settings = settings.as_code(settings_module.chosen(repository, os.environ))
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    reader: Reader | None = None
    if load:
        try:
            collection, _ = settings.require_work_tracking()
            settings.require_repository()
        except settings_module.SettingMissing as error:
            raise Failure(str(error)) from error
        token = os.environ.get(settings.token_variable)
        if not token:
            raise Failure(f"Environment variable {settings.token_variable} is not set")
        reader = Client(collection, token)
    try:
        result = run(settings, reader if reader else _NoReader(), settings.folder, commit, load)
    except (
        NotOnBranch,
        listing.NoCommits,
        listing.NoWorkItems,
        CredentialRefused,
        Unreachable,
        ServerError,
        store.NotAStore,
        store.StoreBusy,
        settle.Refused,
    ) as error:
        raise Failure(str(error)) from error
    lines = [table.render([result.row], limits={"Title": 32})]
    if result.flagged:
        lines.append("Flagged commits beneath it:")
        lines.append(table.render(result.flagged, limits={"Title": 32}))
    if result.decisions:
        lines.append(f"Decisions: {result.decisions}")
    lines.append(f"Evidence: {result.evidence}")
    variable = build_variable(result.evidence, os.environ)
    if variable:
        lines.append(variable)
    if as_json:
        body = {
            **result.row,
            "Flagged": result.flagged,
            "Decisions": result.decisions,
            "Evidence": str(result.evidence),
        }
        return result.exit, json.dumps(body, indent=2)
    return result.exit, "\n".join(lines)


class _NoReader:
    """Stands in when the gate does not load; any call is a fault."""

    def __getattr__(self, name: str) -> Any:
        raise AssertionError(f"the gate must not call {name} with --no-load")
