"""The control change: the day from which the rule governs the integration branch."""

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
