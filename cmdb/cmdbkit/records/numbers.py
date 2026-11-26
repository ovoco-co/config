"""Each configuration item's CI number, issued once and never again."""


import re

from cmdbkit.records.files import Finding, Found, Record
from cmdbkit.tables.plan import typed_of

PREFIX = "CI-"
DIGITS = 5
KIND = "CI Number"
SERIES = re.compile(rf"^{re.escape(PREFIX)}(\d+)$", re.IGNORECASE)
ITEM_TYPE = "Software"


def _folded(value: object) -> str:
    return value.casefold() if isinstance(value, str) else ""


def _item(value: object) -> str:
    """Return the item a reference names, folded: its Name, bare or typed `Software: <name>`."""
    if not isinstance(value, str):
        return ""
    _, name = typed_of(value, [ITEM_TYPE])
    return name.casefold()


def items(found: Found) -> list[str]:
    """Return the configuration items, the Software that fill a Component role, by name.

    Outcomes: a Software a Component role names, bare or as `Software: <name>`, matched ignoring
    capitals, is an item; one that fills no role, or another kind of role, is not; a retired one
    is not; a role that names another type's record is none.
    """
    filled = {
        _item(role.get("filledBy"))
        for role in found.records.get("Resource Role", [])
        if role.get("roleKind") == "Component"
    }
    return sorted(
        str(record["Name"])
        for record in found.records.get("Software", [])
        if _folded(record.get("Name")) in filled and not record.get("retiredDate")
    )


def item_of(alias: Record) -> str:
    """Return the name of the item a CI Number alias is issued to, without its type."""
    return typed_of(str(alias.get("of", "")), [ITEM_TYPE])[1]


def _numbers(found: Found) -> list[Record]:
    return [a for a in found.records.get("Alias", []) if a.get("aliasKind") == KIND]


def next_number(found: Found) -> int:
    """Return the next number of the series: one after the highest, a retired one counted."""
    taken = [int(m.group(1)) for a in _numbers(found) if (m := SERIES.match(str(a.get("Name"))))]
    return max(taken, default=0) + 1


def _numbered(found: Found) -> set[str]:
    """Return the items that hold a number now: a retired number numbers no item."""
    return {_item(a.get("of")) for a in _numbers(found) if not a.get("retiredDate")}


def issue(found: Found, day: str) -> list[Record]:
    """Return a new CI Number alias for each item with none, in the order of the items' names."""
    numbered = _numbered(found)
    issued: list[Record] = []
    following = next_number(found)
    for item in items(found):
        if item.casefold() in numbered:
            continue
        name = f"{PREFIX}{following:0{DIGITS}d}"
        issued.append(
            {
                "Name": name,
                "description": f"Issued to {item}.",
                "of": f"{ITEM_TYPE}: {item}",
                "issuedDate": day,
                "reissuable": False,
                "aliasKind": KIND,
                "recordName": name,
            }
        )
        following += 1
    return issued


def missing(found: Found) -> list[Finding]:
    """Return a finding for each configuration item with no CI number."""
    numbered = _numbered(found)
    return [
        Finding(
            "Software", item, "no CI number", "a component of the product has no CI Number alias"
        )
        for item in items(found)
        if item.casefold() not in numbered
    ]
