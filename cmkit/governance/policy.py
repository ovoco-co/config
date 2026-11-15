"""The integration branch's policy in effect, one line for each part."""

from pathlib import Path
from typing import Any

from cmkit.change import listing
from cmkit.governance import acceptance, close, control
from cmkit.record import store

NONE = "none"


def _control(db: Any, line: listing.Line) -> str:
    held = listing.control_commit(db, line)
    if held:
        commit, by, kind, tag, audit, plan = (
            held[k] for k in ("commit_id", "decided_by", "kind", "tag", "audit", "plan")
        )
        point = (
            f"from release {tag}, commit {str(commit)[:8]}, audit {audit}"
            if kind == "audited release"
            else f"from commit {str(commit)[:8]}, converted"
        )
        return f"{point}, decided by {by}; plan {plan or 'not stated'}"
    day = db.execute(
        f"SELECT controlled_from, decided_by, plan FROM control_change WHERE {listing.ON_LINE}",
        line,
    ).fetchone()
    if day:
        return f"from {day[0]}, decided by {day[1]}; plan {day[2] or 'not stated'}"
    return NONE


def lines(folder: Path, line: listing.Line, today: str) -> list[tuple[str, str]]:
    """Return the control point, the report period, the newest close, and the acceptances.

    Outcomes: each part reads none where it has no decision; a report period past its end day
    reads ended; a last part, Withdrawn control, where the branch has a withdrawn control
    commit or control release.
    """
    period = acceptance.period(folder, line)
    in_effect = [
        r["acceptance_id"]
        for r in acceptance.records(folder, line)
        if r["effectivity"] == acceptance.COMMITS
        and r["disposition"] in acceptance.IN_EFFECT
        and not r["withdrawn_at"]
    ]
    with store.connect(folder) as db:
        point = _control(db, line)
        closed = close.newest(db, line)
        earlier = db.execute(
            f"SELECT COUNT(*) FROM commit_acceptance WHERE {listing.ON_LINE}"
            " AND COALESCE(acceptance_id, '') = '' AND withdrawn_at IS NULL",
            line,
        ).fetchone()[0]
    reporting = (
        f"{period[0]} {'until' if today <= period[1] else 'ended'} {period[1]}" if period else NONE
    )
    accepted = ", ".join(in_effect)
    if earlier:
        accepted = ", ".join(filter(None, [accepted, f"{earlier} commits an earlier kit accepted"]))
    gone = "; ".join(
        (f"release {w['Tag']}, " if w["Kind"] == control.AUDITED else "")
        + f"commit {w['Commit'][:8]}, {w['Kind']}, withdrawn by {w['Withdrawn by']}"
        f" on {w['Withdrawn at'][:10]}: {w['Reason']}"
        for w in control.withdrawn(folder, line)
    )
    return [
        ("Control", point),
        ("Report period", reporting),
        ("Closed release", f"{closed[0]} at commit {closed[1][:8]}" if closed else NONE),
        ("Acceptances", accepted or NONE),
        *([("Withdrawn control", gone)] if gone else []),
    ]
