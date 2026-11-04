"""The control change: the day from which the rule governs the integration branch."""

from datetime import date
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.governance.findings import Refused
from cmkit.record import store

COLUMNS = ["Branch", "Controlled from", "Decided by", "Reason", "Recorded at", "Plan"]
CONVERTED, AUDITED = "converted", "audited release"


def record(
    settings: settings_module.Settings,
    folder: Path,
    day: str,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
    plan: str = "",
) -> None:
    """Record the day from which the rule governs the integration branch, replacing an earlier."""
    fault = sheet.bad_day(day)
    if fault:
        raise Refused(fault)
    if day > date.today().isoformat():
        raise Refused(f"{day} is after today; the control day is a day the rule already governs")
    if not dry_run:
        with store.connect(folder) as db:
            db.execute(
                "INSERT OR REPLACE INTO control_change"
                " (branch, controlled_from, decided_by, reason, recorded_at, plan)"
                " VALUES (?,?,?,?,?,?)",
                (settings.integration_branch, day, by, reason, at, plan or None),
            )


def current(folder: Path, branch: str) -> dict[str, Any] | None:
    """Return the control change recorded for the branch, or None."""
    with store.connect(folder) as db:
        row = db.execute(
            "SELECT branch, controlled_from, decided_by, reason, recorded_at,"
            " COALESCE(plan, 'not stated') FROM control_change WHERE branch = ?",
            (branch,),
        ).fetchone()
    return dict(zip(COLUMNS, row, strict=True)) if row else None


def record_commit(
    settings: settings_module.Settings,
    folder: Path,
    commit: str,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
    plan: str = "",
    kind: str = CONVERTED,
    tag: str = "",
    audit: str = "",
) -> str:
    """Record the commit from which the rule governs the converted integration branch.

    Outcomes: the commit's whole id, recorded unless a dry run; Refused for a prefix shorter
    than seven characters, a commit the store does not list on the branch, or a prefix that
    names more than one.
    """
    branch = settings.integration_branch
    if len(commit) < 7:
        raise Refused(f"{commit} is shorter than seven characters; give the commit's id")
    with store.connect(folder) as db:
        found = [
            str(row[0])
            for row in db.execute(
                'SELECT id FROM "commit" WHERE branch = ? AND repository = ? COLLATE NOCASE'
                " AND id LIKE ?",
                (branch, settings.require_repository(), f"{commit}%"),
            )
        ]
    if not found:
        raise Refused(f"{commit} is no commit the store lists on {branch}")
    if len(found) > 1:
        raise Refused(f"{commit} names more than one commit on {branch}; give more of its id")
    if not dry_run:
        with store.connect(folder) as db:
            db.execute(
                "INSERT OR REPLACE INTO control_commit (branch, commit_id, decided_by, reason,"
                " recorded_at, kind, tag, audit, plan) VALUES (?,?,?,?,?,?,?,?,?)",
                (branch, found[0], by, reason, at, kind, tag or None, audit or None, plan or None),
            )
    return found[0]


def record_tag(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    by: str,
    reason: str,
    audit: str,
    plan: str,
    at: str,
    dry_run: bool,
) -> str:
    """Record the commit of a release audited before the kit as the branch's control commit.

    Outcomes: the commit's whole id, of the kind audited release, so the commits it reaches read
    before control; Refused with no audit reference, or a tag the store lacks or that marks no
    commit of the branch.
    """
    if not audit:
        raise Refused("Give --audit, where the record of the earlier audit is kept")
    with store.connect(folder) as db:
        marked = db.execute("SELECT commit_id FROM tag WHERE name = ?", (tag,)).fetchone()
    if marked is None:
        raise Refused(f"No tag {tag} in the store; run cm record load tags")
    return record_commit(
        settings, folder, str(marked[0]), by, reason, at, dry_run, plan, AUDITED, tag, audit
    )


def current_commit(folder: Path, branch: str) -> dict[str, Any] | None:
    """Return the control commit recorded for the branch, or None."""
    with store.connect(folder) as db:
        row = db.execute(
            "SELECT branch, commit_id, decided_by, reason, recorded_at,"
            " COALESCE(kind, 'converted'), COALESCE(tag, ''), COALESCE(audit, ''),"
            " COALESCE(plan, 'not stated') FROM control_commit WHERE branch = ?",
            (branch,),
        ).fetchone()
    names = [
        "Branch",
        "Commit",
        "Decided by",
        "Reason",
        "Recorded at",
        "Kind",
        "Tag",
        "Audit",
        "Plan",
    ]
    return dict(zip(names, row, strict=True)) if row else None
