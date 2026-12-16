"""The release check of a media build: stop a release that may not ship (Pipeline)."""

import json
import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from kitcore import credentials

from cmkit import output, table
from cmkit import settings as settings_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.errors import Failure
from cmkit.governance import findings, settle
from cmkit.record import load_code, load_work_items
from cmkit.release import baseline, history, load_tags
from cmkit.store import store

VARIABLE = "BUILD_SOURCEBRANCH"
PREFIX = "refs/tags/"
MAY_SHIP = "The release may ship"


@dataclass
class Result:
    """What the check judged: the tag, its findings, its confirmation, the verdict, the exit."""

    tag: str
    since: str | None
    rows: list[dict[str, Any]]
    confirmation: baseline.Confirmation
    verdict: str
    exit: int
    evidence: Path
    decisions: str = ""
    loads: dict[str, Any] = field(default_factory=dict)


def tag_of(given: str | None, environ: Mapping[str, str]) -> str:
    """Return the tag given, or the tag a build was started from.

    Outcomes: Failure where neither names a tag.
    """
    if given:
        return given
    branch = environ.get(VARIABLE, "")
    if branch.startswith(PREFIX):
        return branch[len(PREFIX) :]
    raise Failure("The build has no tag: pass --tag, or run the check in a build that a tag starts")


def verdict(report: findings.Report, standing: baseline.Confirmation) -> tuple[int, str]:
    """Return the exit and the verdict: may ship only with no finding open and a confirmation.

    Outcomes: 1 while a finding is open or overdue, or the baseline is not confirmed or is
    withdrawn; 0 otherwise.
    """
    stopping = [r for r in report.rows if r["Disposition"] in findings.STOPPING]
    if stopping:
        return 1, f"The release may not ship: {len(stopping)} open or overdue"
    if standing.state != "confirmed":
        return 1, f"The baseline is {standing.state}; the release may not ship"
    return 0, MAY_SHIP


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    settings: settings_module.Settings, reader: Any, folder: Path, tag: str, load: bool
) -> Result:
    """Judge the release of a tag, with the loads and the decisions file, and record it.

    Outcomes: history.NoTag where the tag load did not return the tag; the evidence written and
    the run recorded as a gate run of the tag's commit.
    """
    store.create(folder)
    applied = settle.apply(settings, folder)
    loads: dict[str, Any] = {}
    if load:
        loads["work-items"] = asdict(load_work_items.load(settings, reader, folder, dry_run=False))
        alone = replace(settings, more_repositories={})
        loads["code"] = asdict(load_code.load(alone, reader, folder, dry_run=False))
        loads["linked"] = load_work_items.load_linked(settings, reader, folder)
        loads["tags"] = asdict(load_tags.load(settings, reader, folder, dry_run=False))
    report = findings.rows(settings, folder, tag, None)
    standing = baseline.confirmation(settings, folder, tag)
    code, said = verdict(report, standing)
    ran_at = _now()
    stamp = ran_at.replace("-", "").replace(":", "").replace("T", "-").rstrip("Z")
    evidence_folder = output.folder(settings.output_folder) / "evidence"
    evidence_folder.mkdir(exist_ok=True)
    with store.connect(folder) as db:
        commit = str(db.execute("SELECT commit_id FROM tag WHERE name = ?", (tag,)).fetchone()[0])
        cursor = db.execute(
            "INSERT INTO gate_run (commit_id, repository, status, ran_at, evidence)"
            " VALUES (?,?,?,?,?)",
            (commit, settings.repository, f"release {tag}: {said}", ran_at, ""),
        )
        run_id = cursor.lastrowid
        evidence = evidence_folder / f"release-check-{tag}-{stamp}-{run_id}.json"
        evidence.write_text(
            json.dumps(
                {
                    "workspace": settings.name,
                    "network": settings.network,
                    "project": settings.project,
                    "repository": settings.repository,
                    "tag": tag,
                    "commit": commit,
                    "since": report.since,
                    "findings": report.rows,
                    "confirmation": asdict(standing),
                    "decisions": applied.text() if applied else None,
                    "ran_at": ran_at,
                    "verdict": said,
                    "loads": loads,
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
    return Result(
        tag,
        report.since,
        report.rows,
        standing,
        said,
        code,
        evidence,
        applied.text() if applied else "",
        loads,
    )


def command(
    settings: settings_module.Settings, tag: str | None, load: bool, as_json: bool
) -> tuple[int, str]:
    """Run the release check from the command, on the tag given or the build's."""
    tag = tag_of(tag, os.environ)
    reader: Any = None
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
        result = run(settings, reader, settings.folder, tag, load)
    except (
        history.NoTag,
        CredentialRefused,
        Unreachable,
        ServerError,
        store.NotAStore,
        store.StoreBusy,
        settle.Refused,
    ) as error:
        raise Failure(str(error)) from error
    standing = result.confirmation
    confirmed = (
        f"Baseline: confirmed by {standing.by} at {standing.at}"
        if standing.state == "confirmed"
        else f"Baseline: {standing.state}"
    )
    if as_json:
        body = {
            "tag": tag,
            "since": result.since,
            "findings": result.rows,
            "confirmation": asdict(standing),
            "verdict": result.verdict,
            "decisions": result.decisions,
            "evidence": str(result.evidence),
        }
        return result.exit, json.dumps(body, indent=2)
    lines = [
        f"Release check of {tag}, since {result.since or 'its first commit'}",
        table.render(result.rows) if result.rows else "No finding",
        confirmed,
        *([f"Decisions: {result.decisions}"] if result.decisions else []),
        result.verdict,
        f"Evidence: {result.evidence}",
    ]
    return result.exit, "\n".join(lines)
