"""The gate: judge one commit with the Change rule and stop the build."""

import json
import os
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from kitcore import credentials

from cmkit import branching, output, table
from cmkit import settings as settings_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.change import flags, listing
from cmkit.errors import Failure
from cmkit.governance import acceptance, close, policy, settle
from cmkit.record import load_code, load_work_items
from cmkit.store import store

__all__ = ["Client", "NotOnBranch", "Reader", "Result", "command", "run"]

VARIABLE = "BUILD_SOURCEVERSION"


class NotOnBranch(Failure):
    """The commit is on no branch of the repository that the gate covers, in the store."""


class Reader(load_work_items.Reader, load_code.CodeReader, Protocol):
    """What the gate needs: both loaders' calls, the commits a commit reaches, and the tags."""

    def tags(self, project: str, repository_id: str) -> list[dict[str, Any]]:
        """Return each tag ref, with its peeled id where it is annotated."""
        ...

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
    reported: str = ""
    ended: str = ""
    closed_fault: str = ""
    branch: str = ""
    kind: str = ""


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    settings: settings_module.Settings,
    reader: Reader,
    folder: Path,
    commit: str,
    load: bool,
    stop: bool = False,
    today: str = "",
    in_build: bool = False,
) -> Result:
    """Judge the commit, with the loads of the work items and the code section's repository.

    The command gives settings with the repository judged in the code section's place.

    Outcomes: the loads run unless load is False; the evidence is written and the result
    returned, with exit 0 when the commit passes and, with the loads, each commit of the branch
    it reaches passes too; exit 1 otherwise. Without the loads it judges the one commit. Through
    the end day of an approved report period, a gate that would exit 1 exits 0 in the mode
    report, unless stop is given; after the end day it stops and names the period ended. In a
    build, the code load reads the details of completed pull requests alone. A commit kept on a
    release branch or a protected branch of the repository's branching scheme is judged by the
    same rule, with the integration branch's decisions, and the load reads those branches too;
    NotOnBranch for a commit on no such branch.
    """
    store.create(folder)
    applied = settle.apply(settings, folder)
    loads: dict[str, Any] = {}
    if load:
        loads["work-items"] = asdict(load_work_items.load(settings, reader, folder, dry_run=False))
        alone = replace(settings, more_repositories={})
        loads["code"] = asdict(
            load_code.load(
                alone, reader, folder, dry_run=False, completed_only=in_build, protected=True
            )
        )
        loads["linked"] = load_work_items.load_linked(settings, reader, folder)
    own_rows = listing.rows(settings, folder)
    rows = {r["Commit"]: r for r in own_rows}
    branch = settings.integration_branch
    repository = settings.require_repository()
    scheme = branching.of(settings, repository)
    on = branch
    with store.connect(folder) as db:
        whole = settle.matching(db, repository, branch, commit)
        for other in [] if whole else scheme.gated_branches(listing.branches_kept(db, repository)):
            whole = settle.matching(db, repository, other, commit)
            if whole:
                on = other
                break
    if on != branch:
        rows |= {r["Commit"]: r for r in listing.rows_on(settings, folder, on)}
    problem = settle.unfound(commit, whole, on)
    if not whole and len(commit) >= 8 and scheme.protected:
        problem = (
            f"Commit {commit} is not on {branch}, or on a release branch or a protected branch"
            f" of {repository}, in the store"
        )
    row = None if problem else rows.get(whole[0][:8])
    if row is None:
        raise NotOnBranch(problem or f"Commit {commit} is not on {branch} in the store")
    commit = whole[0]
    flagged: list[dict[str, Any]] = []
    project = repository_id = ""
    if load:
        _, project = settings.require_work_tracking()
        repository_id, _ = reader.repository(project, settings.require_repository())
        reach = {found[:8] for found in reader.commit_reach(project, repository_id, commit)}
        flagged = [
            r
            for short, r in rows.items()
            if short in reach and short != commit[:8] and r["Status"] not in listing.PASSING
        ]
    with store.connect(folder) as db:
        closed_fault = close.fault(
            db,
            branch,
            settings.require_repository(),
            reader if load else None,
            project,
            repository_id,
        )
    code = 0 if row["Status"] in listing.PASSING and not flagged and not closed_fault else 1
    today = today or _now()[:10]
    period = acceptance.period(folder, listing.line_of(settings))
    reported = ended = ""
    if code == 1 and period and today <= period[1] and not stop and not closed_fault:
        code, reported = 0, f"{period[0]} until {period[1]}"
    elif code == 1 and period and period[1] < today:
        ended = f"{period[0]} ended {period[1]}"
    recorded = f"{row['Status']}, {len(flagged)} flagged beneath" if flagged else row["Status"]
    beside = listing.beside(settings, folder, [row, *flagged])
    ran_at = _now()
    with store.connect(folder) as db:
        flags.note(db, listing.line_of(settings), own_rows, ran_at)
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
                    "branch": on,
                    "branch_kind": scheme.kind_of(on) or "integration branch",
                    "decisions": None
                    if applied is None
                    else {
                        "file": applied.file,
                        "controlled_from": applied.controlled_from,
                        "by": applied.by,
                        "accepted": applied.accepted,
                    },
                    "ran_at": ran_at,
                    "mode": "report" if reported else "stop",
                    "report_period": dict(zip(("acceptance", "until"), period, strict=True))
                    if period
                    else None,
                    "closed_fault": closed_fault,
                    "row": beside[0],
                    "flagged": beside[1:],
                    "loads": loads,
                    "settings": settings_evidence(settings, os.environ, describe),
                    "exit": code,
                },
                indent=2,
            ),
            encoding="utf-8",
            newline="\n",
        )
        db.execute(
            "UPDATE gate_run SET evidence = ? WHERE id = ?",
            (output.shown(evidence, folder), run_id),
        )
        db.commit()
    shown = (
        "\n".join(
            [
                applied.file,
                *(
                    f"  {part}: {text}"
                    for part, text in policy.lines(folder, listing.line_of(settings), today)
                ),
            ]
        )
        if applied
        else ""
    )
    return Result(
        commit,
        row,
        code,
        evidence,
        loads,
        flagged,
        shown,
        reported,
        ended,
        closed_fault,
        on,
        scheme.kind_of(on) or "integration branch",
    )


def describe(folder: Path) -> tuple[str | None, str | None]:
    """Return the commit of the clone the folder is and the tag at it, each None where missing."""
    if not (folder / ".git").exists():
        return None, None

    def git(*args: str) -> str | None:
        done = subprocess.run(
            ["git", "-C", str(folder), *args], capture_output=True, text=True, check=False
        )
        return done.stdout.strip() or None if done.returncode == 0 else None

    return git("rev-parse", "HEAD"), git("describe", "--tags", "--exact-match")


def settings_evidence(
    settings: settings_module.Settings,
    environment: Mapping[str, str],
    described: Callable[[Path], tuple[str | None, str | None]],
) -> dict[str, str]:
    """Return the settings a gate run read: the layout, the commit and tag, and the build's values.

    Outcomes: each value as found, and none for a commit, a tag, or a definition version that
    is missing; inside the compliance stage, the stage's commit and tag are the settings
    commit and tag, else none.
    """
    commit, tag = described(settings.folder)
    return {
        "layout": settings.layout,
        "commit": commit or "none",
        "tag": tag or "none",
        "definition_version": environment.get("BUILD_DEFINITIONVERSION") or "none",
        "compliance_tag": (tag or "none")
        if environment.get("CM_COMPLIANCE_STAGE") == "true"
        else "none",
        "compliance_commit": (commit or "none")
        if environment.get("CM_COMPLIANCE_STAGE") == "true"
        else "none",
    }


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
    stop: bool = False,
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
        token = credentials.secret(settings.token_variable)
        if not token:
            raise Failure(credentials.missing(settings.token_variable))
        reader = Client(collection, token)
    try:
        result = run(
            settings,
            reader if reader else _NoReader(),
            settings.folder,
            commit,
            load,
            stop,
            in_build=os.environ.get("TF_BUILD", "").lower() == "true",
        )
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
    if result.branch != settings.integration_branch:
        lines.append(f"Branch: {result.branch}, {result.kind}")
    if result.flagged:
        lines.append("Flagged commits beneath it:")
        lines.append(table.render(result.flagged, limits={"Title": 32}))
    if result.decisions:
        lines.append(f"Decisions: {result.decisions}")
    if result.closed_fault:
        lines.append(result.closed_fault)
    if result.reported:
        lines.append(f"Reported, not stopped: {result.reported}")
    if result.ended:
        lines.append(f"Report period {result.ended}; the gate stops")
    lines.append(f"Evidence: {result.evidence}")
    variable = build_variable(result.evidence, os.environ)
    if variable:
        lines.append(variable)
    if as_json:
        body = {
            **result.row,
            "Flagged": result.flagged,
            "Decisions": result.decisions,
            "Reported": result.reported,
            "Branch": result.branch,
            "Evidence": str(result.evidence),
        }
        return result.exit, json.dumps(body, indent=2)
    return result.exit, "\n".join(lines)


class _NoReader:
    """Stands in when the gate does not load; any call is a fault."""

    def __getattr__(self, name: str) -> Any:
        raise AssertionError(f"the gate must not call {name} with --no-load")
