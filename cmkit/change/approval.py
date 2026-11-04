"""Whether a change's approval stands, read from its state history."""

from collections.abc import Sequence
from typing import Any

from cmkit import sheet

History = Sequence[tuple[str, str, str]]


def stands(
    history: History, approved_state: str, withdrawn: Sequence[str]
) -> tuple[str, str] | None:
    """Return who approved the change and when, or None when no approval stands.

    The history is each state the change entered, oldest first, with who moved it and when.
    Outcomes: None for a change never moved into the approved state; None for one moved,
    after its latest approval, to the state it started in or to a withdrawn state; otherwise
    the person and the time of its latest move into the approved state.
    """
    approved = sheet.key(approved_state)
    states = [sheet.key(state) for state, _, _ in history]
    if approved not in states:
        return None
    last = len(states) - 1 - states[::-1].index(approved)
    stops = {sheet.key(state) for state in withdrawn}
    if states[0] != approved:
        stops.add(states[0])
    if any(state in stops for state in states[last + 1 :]):
        return None
    return history[last][1], history[last][2]


def allowed(person: str, approvers: Sequence[str]) -> bool:
    """Return whether the person may approve: anyone when no approver is named."""
    return not approvers or sheet.key(person) in {sheet.key(name) for name in approvers}


def standing(db: Any, approved_state: str, withdrawn: Sequence[str]) -> dict[int, tuple[str, str]]:
    """Return each work item whose approval stands, with who approved it and when."""
    histories: dict[int, list[tuple[str, str, str]]] = {}
    for item_id, state, by, at in db.execute(
        "SELECT work_item_id, state, changed_by, changed_at FROM work_item_state"
        " ORDER BY work_item_id, rev"
    ):
        histories.setdefault(int(item_id), []).append((state or "", by or "", at or ""))
    found = {}
    for item_id, history in histories.items():
        approval = stands(history, approved_state, withdrawn)
        if approval:
            found[item_id] = approval
    return found
