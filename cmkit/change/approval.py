"""Whether a change's approval stands, read from its state history."""

from collections.abc import Sequence
from typing import Any, NamedTuple

from cmkit import sheet

History = Sequence[tuple[str, str, str]]


class Standing(NamedTuple):
    """A standing approval: the name the server gave the approver then, when, and the account."""

    by: str
    at: str
    account: str = ""


def stands(
    history: History, approved_state: str, withdrawn: Sequence[str]
) -> tuple[str, str] | None:
    """Return who approved the change and when, or None when no approval stands.

    The history is each state the change entered, oldest first, with who moved it and when.
    Outcomes: None for a change never moved into the approved state; None for one moved,
    after its latest approval, to the state it started in or to a withdrawn state; otherwise
    the person and the time of its latest move into the approved state.
    """
    last = _latest(history, approved_state, withdrawn)
    return None if last is None else (history[last][1], history[last][2])


def _latest(history: History, approved_state: str, withdrawn: Sequence[str]) -> int | None:
    """Return the place in the history of the approval that stands, or None, as `stands` says."""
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
    return last


def allowed(person: str, approvers: Sequence[str], account: str = "") -> bool:
    """Return whether the person may approve: anyone when no approver is named.

    Outcomes: allowed where an approver named is the person's name or the person's account,
    ignoring capital letters; a blank account, as on a row an earlier kit loaded, matches no
    approver, so the name alone is judged.
    """
    if not approvers:
        return True
    named = {sheet.key(name) for name in approvers}
    return sheet.key(person) in named or bool(account) and sheet.key(account) in named


def standing(db: Any, approved_state: str, withdrawn: Sequence[str]) -> dict[int, Standing]:
    """Return each work item whose approval stands, with who approved it, when, and the account."""
    histories: dict[int, list[tuple[str, str, str]]] = {}
    accounts: dict[int, list[str]] = {}
    for item_id, state, by, at, account in db.execute(
        "SELECT work_item_id, state, changed_by, changed_at, changed_account"
        " FROM work_item_state ORDER BY work_item_id, rev"
    ):
        histories.setdefault(int(item_id), []).append((state or "", by or "", at or ""))
        accounts.setdefault(int(item_id), []).append(account or "")
    found = {}
    for item_id, history in histories.items():
        last = _latest(history, approved_state, withdrawn)
        if last is not None:
            _, by, at = history[last]
            found[item_id] = Standing(by, at, accounts[item_id][last])
    return found
