"""The integration branch's policy in effect, one line for each part."""

from pathlib import Path

from cmkit.change import listing
from cmkit.database import records
from cmkit.governance import acceptance, close
from cmkit.store import store

NONE = "none"


def _control(line: listing.Line) -> str:
    day = records.current().controls.get(*line)
    if day:
        return (
            f"from {day.controlled_from}, decided by {day.decided_by};"
            f" plan {day.plan or 'not stated'}"
        )
    return NONE


def lines(folder: Path, line: listing.Line, today: str) -> list[tuple[str, str]]:
    """Return the control point, the report period, the newest close, and the acceptances.

    Outcomes: each part reads none where it has no decision; a report period past its end day
    reads ended.
    """
    period = acceptance.period(line)
    in_effect = [
        r["acceptance_id"]
        for r in acceptance.held(line)
        if r["effectivity"] == acceptance.COMMITS
        and r["disposition"] in acceptance.IN_EFFECT
        and not r["withdrawn_at"]
    ]
    point = _control(line)
    with store.connect(folder) as db:
        closed = close.newest(db, line)
    reporting = (
        f"{period[0]} {'until' if today <= period[1] else 'ended'} {period[1]}" if period else NONE
    )
    accepted = ", ".join(in_effect)
    return [
        ("Control", point),
        ("Report period", reporting),
        ("Closed release", f"{closed[0]} at commit {closed[1][:8]}" if closed else NONE),
        ("Acceptances", accepted or NONE),
    ]
