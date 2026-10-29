"""The control change: the day from which the rule governs the integration branch."""

from datetime import date
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.governance.findings import Refused
from cmkit.record import store

COLUMNS = ["Branch", "Controlled from", "Decided by", "Reason", "Recorded at"]


def record(
    settings: settings_module.Settings,
    folder: Path,
    day: str,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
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
                "INSERT OR REPLACE INTO control_change VALUES (?,?,?,?,?)",
                (settings.integration_branch, day, by, reason, at),
            )


def current(folder: Path, branch: str) -> dict[str, Any] | None:
    """Return the control change recorded for the branch, or None."""
    with store.connect(folder) as db:
        row = db.execute(
            "SELECT branch, controlled_from, decided_by, reason, recorded_at FROM control_change"
            " WHERE branch = ?",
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
                "INSERT OR REPLACE INTO control_commit VALUES (?,?,?,?,?)",
                (branch, found[0], by, reason, at),
            )
    return found[0]


def current_commit(folder: Path, branch: str) -> dict[str, Any] | None:
    """Return the control commit recorded for the branch, or None."""
    with store.connect(folder) as db:
        row = db.execute(
            "SELECT branch, commit_id, decided_by, reason, recorded_at FROM control_commit"
            " WHERE branch = ?",
            (branch,),
        ).fetchone()
    names = ["Branch", "Commit", "Decided by", "Reason", "Recorded at"]
    return dict(zip(names, row, strict=True)) if row else None
