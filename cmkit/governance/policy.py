"""The integration branch's policy in effect, one line for each part."""

from pathlib import Path
from typing import Any

from cmkit.governance import acceptance, close
from cmkit.record import store

NONE = "none"


def _control(db: Any, branch: str) -> str:
    held = db.execute(
        "SELECT commit_id, decided_by, COALESCE(kind, 'converted'), tag, audit, plan"
        " FROM control_commit WHERE branch = ?",
        (branch,),
    ).fetchone()
    if held:
        commit, by, kind, tag, audit, plan = held
        point = (
            f"from release {tag}, commit {str(commit)[:8]}, audit {audit}"
            if kind == "audited release"
            else f"from commit {str(commit)[:8]}, converted"
        )
        return f"{point}, decided by {by}; plan {plan or 'not stated'}"
    day = db.execute(
        "SELECT controlled_from, decided_by, plan FROM control_change WHERE branch = ?",
        (branch,),
    ).fetchone()
    if day:
        return f"from {day[0]}, decided by {day[1]}; plan {day[2] or 'not stated'}"
    return NONE


def lines(folder: Path, branch: str, today: str) -> list[tuple[str, str]]:
    """Return the control point, the report period, the newest close, and the acceptances.

    Outcomes: each part reads none where it has no decision; a report period past its end day
    reads ended.
    """
    period = acceptance.period(folder, branch)
    in_effect = [
        r["acceptance_id"]
        for r in acceptance.records(folder, branch)
        if r["effectivity"] == acceptance.COMMITS
        and r["disposition"] in acceptance.IN_EFFECT
        and not r["withdrawn_at"]
    ]
    with store.connect(folder) as db:
        point = _control(db, branch)
        closed = close.newest(db, branch)
        earlier = db.execute(
            "SELECT COUNT(*) FROM commit_acceptance WHERE branch = ?"
            " AND COALESCE(acceptance_id, '') = '' AND withdrawn_at IS NULL",
            (branch,),
        ).fetchone()[0]
    reporting = (
        f"{period[0]} {'until' if today <= period[1] else 'ended'} {period[1]}" if period else NONE
    )
    accepted = ", ".join(in_effect)
    if earlier:
        accepted = ", ".join(filter(None, [accepted, f"{earlier} commits an earlier kit accepted"]))
    return [
        ("Control", point),
        ("Report period", reporting),
        ("Closed release", f"{closed[0]} at commit {closed[1][:8]}" if closed else NONE),
        ("Acceptances", accepted or NONE),
    ]
