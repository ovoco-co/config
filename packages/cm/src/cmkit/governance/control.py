"""The control change: the day from which the rule governs the integration branch."""

from datetime import date

from kitcore import account

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.change import listing
from cmkit.database import records
from cmkit.database.controls import Control
from cmkit.governance.findings import Refused


def record(
    settings: settings_module.Settings,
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
        session = records.current()
        session.controls.put(
            Control(
                *listing.line_of(settings),
                day,
                decided_by=by,
                reason=reason,
                recorded_at=at,
                plan=plan or None,
                decided_account=account.signed_in(),
            )
        )
        session.commit()
