"""The control change: the day from which the rule governs the integration branch."""

import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.change import listing
from cmkit.governance.findings import Refused
from cmkit.store import store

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
            store.require_later_keys(db)
            db.execute(
                "INSERT OR REPLACE INTO control_change"
                " (repository, branch, controlled_from, decided_by, reason, recorded_at, plan,"
                " decided_account) VALUES (?,?,?,?,?,?,?,?)",
                (
                    *listing.line_of(settings),
                    day,
                    by,
                    reason,
                    at,
                    plan or None,
                    account.signed_in(),
                ),
            )


def current(folder: Path, line: listing.Line) -> dict[str, Any] | None:
    """Return the control change recorded for the branch, or None."""
    with store.connect(folder) as db:
        row = db.execute(
            "SELECT branch, controlled_from, decided_by, reason, recorded_at,"
            f" COALESCE(plan, 'not stated') FROM control_change WHERE {listing.ON_LINE}",
            line,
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

    Outcomes: the commit's whole id, recorded unless a dry run, in place of the control commit
    that stands, with each withdrawn one kept; Refused for a prefix shorter than seven
    characters, a commit the store does not list on the branch, or a prefix that names more
    than one.
    """
    line = listing.line_of(settings)
    branch = line.branch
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
            store.require_later_keys(db)
            db.execute(
                f"DELETE FROM control_commit WHERE {listing.ON_LINE} AND withdrawn_at IS NULL", line
            )
            db.execute(
                "INSERT OR REPLACE INTO control_commit (repository, branch, commit_id,"
                " decided_by, reason, recorded_at, kind, tag, audit, plan, decided_account)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    *line,
                    found[0],
                    by,
                    reason,
                    at,
                    kind,
                    tag or None,
                    audit or None,
                    plan or None,
                    account.signed_in(),
                ),
            )
    return found[0]


def withdraw(
    settings: settings_module.Settings,
    folder: Path,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
) -> dict[str, Any]:
    """Mark the branch's control commit withdrawn, keep it, and return it as it stood.

    Outcomes: the control commit or control release with who withdrew it, when, and why, and
    the branch's converted commits deleted, so each commit reads as before that control,
    unless a dry run; Refused where the branch has none that stands.
    """
    line = listing.line_of(settings)
    branch = line.branch
    held = current_commit(folder, line)
    if held is None:
        raise Refused(f"{branch} has no control commit or control release to withdraw")
    if not dry_run:
        with store.connect(folder) as db:
            store.require_later_keys(db)
            db.execute(
                "UPDATE control_commit SET withdrawn_by = ?, withdrawn_at = ?,"
                " withdrawn_reason = ?, withdrawn_account = ?"
                f" WHERE {listing.ON_LINE} AND withdrawn_at IS NULL",
                (by, at, reason, account.signed_in(), *line),
            )
            db.execute(f"DELETE FROM converted_commit WHERE {listing.ON_LINE}", line)
    return held


def withdrawn(folder: Path, line: listing.Line) -> list[dict[str, Any]]:
    """Return the branch's withdrawn control commits, oldest withdrawal first."""
    with store.connect(folder) as db:
        try:
            rows = db.execute(
                "SELECT commit_id, COALESCE(kind, 'converted'), COALESCE(tag, ''), withdrawn_by,"
                f" withdrawn_at, withdrawn_reason FROM control_commit WHERE {listing.ON_LINE}"
                " AND withdrawn_at IS NOT NULL ORDER BY withdrawn_at, recorded_at",
                line,
            ).fetchall()
        except sqlite3.OperationalError:
            return []
    names = ("Commit", "Kind", "Tag", "Withdrawn by", "Withdrawn at", "Reason")
    return [dict(zip(names, (str(v or "") for v in row), strict=True)) for row in rows]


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
        raise Refused(
            "Give --audit, where the record of the release's audit made before the kit is kept"
        )
    with store.connect(folder) as db:
        store.require_later_keys(db)
        marked = db.execute("SELECT commit_id FROM tag WHERE name = ?", (tag,)).fetchone()
    if marked is None:
        raise Refused(f"No tag {tag} in the store; run cm record load tags")
    return record_commit(
        settings, folder, str(marked[0]), by, reason, at, dry_run, plan, AUDITED, tag, audit
    )


def current_commit(folder: Path, line: listing.Line) -> dict[str, Any] | None:
    """Return the control commit that stands for the branch, or None."""
    with store.connect(folder) as db:
        held = listing.control_commit(db, line)
    if held is None:
        return None
    return {
        "Branch": line.branch,
        "Commit": held["commit_id"],
        "Decided by": held["decided_by"],
        "Reason": held["reason"],
        "Recorded at": held["recorded_at"],
        "Kind": held["kind"],
        "Tag": held["tag"] or "",
        "Audit": held["audit"] or "",
        "Plan": held["plan"] or "not stated",
    }
