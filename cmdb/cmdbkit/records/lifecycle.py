"""Each move from one state to another, against the moves its list allows."""


from cmdbkit.model import Model
from cmdbkit.records.files import Finding, Found, Record

STATE_CHANGE = "State Change"
NOT_ALLOWED = "move not allowed"
FROM_LAST = "move from a last state"
DISAGREE = "state and date disagree"
# A date kept beside a state: the type, its state, the values that mean it has left, its date.
DATED = [("Software", "readiness", frozenset({"nolongerused"}), "retiredDate")]


def _fold(value: object) -> str:
    return value.casefold() if isinstance(value, str) else ""


def _list_of(model: Model, type_name: str, attribute: str) -> str:
    definition = model.attributes.get(type_name, {}).get(attribute, {})
    target = definition.get("referenceType")
    return target if isinstance(target, str) else ""


def _moves(found: Found, list_name: str) -> dict[str, Record]:
    return {_fold(v.get("Name")): v for v in found.records.get(list_name, [])}


def _moved(model: Model, found: Found, change: Record) -> list[Finding]:
    name = str(change.get("Name", ""))
    list_name = _list_of(model, str(change.get("recordType", "")), str(change.get("attribute", "")))
    values = _moves(found, list_name)
    before = values.get(_fold(change.get("fromState")))
    if before is None:
        return []
    if before.get("terminal"):
        return [Finding(STATE_CHANGE, name, FROM_LAST, f"{before['Name']} is a last state")]
    allowed = {_fold(n) for n in before.get("next") or []}
    after = _fold(change.get("toState"))
    if before.get("next") and after not in allowed:
        return [
            Finding(
                STATE_CHANGE,
                name,
                NOT_ALLOWED,
                f"{list_name} allows {before['Name']} to move to "
                f"{', '.join(str(n) for n in before['next'])}, not {change.get('toState')}",
            )
        ]
    return []


def findings(model: Model, found: Found) -> list[Finding]:
    """Return a finding for each move its list does not allow, and each date and state apart.

    Outcomes: a State Change from a value marked `terminal` gives `move from a last state`; one
    to a value outside its from-value's `next` gives `move not allowed`; a from-value the list
    lacks, or one with no `next` stated, gives none. A record whose date says it has left and
    whose state does not, or the reverse, gives `state and date disagree`.
    """
    result = []
    for change in found.records.get(STATE_CHANGE, []):
        result += _moved(model, found, change)
    for type_name, state, left, dated in DATED:
        for record in found.records.get(type_name, []):
            value = _fold(record.get(state))
            if not value or bool(record.get(dated)) == (value in left):
                continue
            result.append(
                Finding(
                    type_name,
                    str(record.get("Name", "")),
                    DISAGREE,
                    f"{state} is {record.get(state)}, and {dated} is "
                    f"{record.get(dated) or 'blank'}",
                )
            )
    return result
