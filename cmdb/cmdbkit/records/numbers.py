"""Each configuration item's CI number, issued once and never again."""


import re

from cmdbkit.records.files import Finding, Found, Record
from cmdbkit.tables.plan import typed_of

PREFIX = "CI-"
DIGITS = 5
KIND = "CI Number"
SERIES = re.compile(rf"^{re.escape(PREFIX)}(\d+)$", re.IGNORECASE)
PRODUCT = "System"
PART = "Software"
ITEM_TYPES = [PRODUCT, PART]
RETIRED = "Retired"
MARK = "configurationItem"
SEPARATE = "CSCI"

Item = tuple[str, str]


def _folded(value: object) -> str:
    return value.casefold() if isinstance(value, str) else ""


def _item(value: object, products: set[str]) -> Item:
    """Return the type and folded Name a reference names, bare or typed.

    A bare Name is the product's where a System has it, as the Alias's `of` lists System first.
    """
    if not isinstance(value, str):
        return "", ""
    type_name, name = typed_of(value, ITEM_TYPES)
    folded = name.casefold()
    if type_name is None:
        type_name = PRODUCT if folded in products else PART
    return type_name, folded


def _products(found: Found) -> set[str]:
    return {_folded(r.get("Name")) for r in found.records.get(PRODUCT, [])}


def items(found: Found) -> list[Item]:
    """Return the configuration items, each as its type and Name.

    Outcomes: a System is an item, the product, where its `configurationItem` is true and its
    `status` is not Retired; a System of any other kind, such as a site type, is not; a Software is
    an item only where its `breakdownLevel` is CSCI, a part the program manages as a configuration
    item of its own, and its `retiredDate` is blank; a component, of any other kind, is not.
    """
    products = [
        (PRODUCT, str(r["Name"]))
        for r in found.records.get(PRODUCT, [])
        if r.get(MARK) is True and r.get("status") != RETIRED
    ]
    parts = [
        (PART, str(r["Name"]))
        for r in found.records.get(PART, [])
        if r.get("breakdownLevel") == SEPARATE and not r.get("retiredDate")
    ]
    return sorted(products) + sorted(parts)


def item_of(alias: Record) -> str:
    """Return the name of the item a CI Number alias is issued to, without its type."""
    return typed_of(str(alias.get("of", "")), ITEM_TYPES)[1]


def _numbers(found: Found) -> list[Record]:
    return [a for a in found.records.get("Alias", []) if a.get("aliasKind") == KIND]


def next_number(found: Found) -> int:
    """Return the next number of the series: one after the highest, a retired one counted."""
    taken = [int(m.group(1)) for a in _numbers(found) if (m := SERIES.match(str(a.get("Name"))))]
    return max(taken, default=0) + 1


def _numbered(found: Found) -> set[Item]:
    """Return the items that hold a number now: a retired number numbers no item."""
    products = _products(found)
    return {_item(a.get("of"), products) for a in _numbers(found) if not a.get("retiredDate")}


def _waiting(found: Found) -> list[Item]:
    numbered = _numbered(found)
    return [(t, n) for t, n in items(found) if (t, n.casefold()) not in numbered]


def issue(found: Found, day: str) -> list[Record]:
    """Return a new CI Number alias for each item with none: the products, then the parts."""
    issued: list[Record] = []
    following = next_number(found)
    for type_name, item in _waiting(found):
        name = f"{PREFIX}{following:0{DIGITS}d}"
        issued.append(
            {
                "Name": name,
                "description": f"Issued to {item}.",
                "of": f"{type_name}: {item}",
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
    return [
        Finding(type_name, item, "no CI number", "a configuration item has no CI Number alias")
        for type_name, item in _waiting(found)
    ]
