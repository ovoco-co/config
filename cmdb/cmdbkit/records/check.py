"""The rules each record keeps."""

import re
from collections import Counter
from collections.abc import Callable, Hashable
from datetime import date
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records import approvals, lifecycle, markings, numbers
from cmdbkit.records.files import Finding, Found, Record
from cmdbkit.tables.plan import (
    INDEXED_TEXT,
    column_of,
    identity_of,
    kind_of,
    table_of,
    targets_of,
    typed_of,
)

LIMIT = 255
SMALLEST, LARGEST = -(2**31), 2**31 - 1
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def with_article(type_name: str) -> str:
    """Return a type's name with `a`, or `an` before a vowel."""
    return f"{'an' if type_name[:1] in 'AEIOU' else 'a'} {type_name}"


def is_day(value: Any) -> bool:
    """Return whether a value is a date written `YYYY-MM-DD`."""
    if not isinstance(value, str) or not DAY.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


KEEPS: dict[str, Callable[[Any], bool]] = {
    "text": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, int) and not isinstance(v, bool) and SMALLEST <= v <= LARGEST,
    "flag": lambda v: isinstance(v, bool),
    "date": is_day,
    "reference": lambda v: isinstance(v, str),
    "references": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
}


def name_of(record: Record) -> str:
    """Return a record's Name as text, or empty where it states none."""
    stated = record.get("Name")
    return stated if isinstance(stated, str) else ""


def stated(value: Any) -> bool:
    """Return whether a value is there: not left out, not null, not an empty list."""
    return value is not None and value != []


def value_fault(kind: str | None, sql_type: str, value: Any) -> str | None:
    """Return the rule one value breaks, or None."""
    if kind is None or not KEEPS[kind](value):
        return "wrong-kind"
    if sql_type == INDEXED_TEXT and len(value) > LIMIT:
        return "too-long"
    return None


def shape_of(model: Model, type_name: str, record: Record) -> list[Finding]:
    """Return the faults in a record's Name and attribute values."""
    attributes = model.attributes[type_name]
    types = {c.name: c.sql_type for c in table_of(model, type_name).columns}
    name = name_of(record)
    found = []
    if not name.strip():
        found.append(Finding(type_name, name, "no-name"))
    elif len(name) > LIMIT:
        found.append(Finding(type_name, name, "too-long", "Name"))
    for attribute, value in record.items():
        if attribute == "Name":
            continue
        if attribute not in attributes:
            found.append(Finding(type_name, name, "unknown-attribute", attribute))
        elif stated(value):
            definition = attributes[attribute]
            column = column_of(attribute, definition)
            rule = value_fault(kind_of(definition), types.get(column, ""), value)
            if rule:
                found.append(Finding(type_name, name, rule, attribute))
    found += [
        Finding(type_name, name, "no-value", attribute)
        for attribute, definition in attributes.items()
        if definition.get("required") is True and not stated(record.get(attribute))
    ]
    return found


def names_in(found: Found) -> dict[str, set[str]]:
    """Return the Names each type's records have."""
    return {
        type_name: {name_of(r) for r in records} for type_name, records in found.records.items()
    }


def references_of(
    model: Model, type_name: str, record: Record, names: dict[str, set[str]]
) -> list[Finding]:
    """Return the faults in a record's references: itself, no record, several, or twice."""
    found = []
    name = name_of(record)
    for attribute, definition in model.attributes[type_name].items():
        kind = kind_of(definition)
        value = record.get(attribute)
        if kind not in ("reference", "references") or not stated(value):
            continue
        if not KEEPS[str(kind)](value):
            continue
        listed = value if isinstance(value, list) else [value]
        for target in listed:
            typed, bare = typed_of(str(target), targets_of(definition))
            holders = [
                t
                for t in ([typed] if typed else targets_of(definition))
                if bare in names.get(t, set())
            ]
            if bare == name and typed in (None, type_name) and type_name in holders:
                found.append(Finding(type_name, name, "names-itself", f"{attribute}: {target}"))
            if not holders:
                found.append(Finding(type_name, name, "no-such-record", f"{attribute}: {target}"))
            elif len(holders) > 1:
                found.append(
                    Finding(
                        type_name,
                        name,
                        "several-records",
                        f"{attribute}: {target} is {' and '.join(map(with_article, holders))}",
                    )
                )
        found += [
            Finding(type_name, name, "listed-twice", f"{attribute}: {target}")
            for target, count in Counter(listed).items()
            if count > 1
        ]
    return found


def value_at(attribute: str) -> Callable[[Record], Hashable | None]:
    """Return the key of one attribute's value, empty where the record states none."""

    def key(record: Record) -> Hashable | None:
        value = record.get(attribute)
        return value if stated(value) and isinstance(value, Hashable) else None

    return key


def repeated(
    type_name: str,
    records: list[Record],
    rule: str,
    detail: str,
    key: Callable[[Record], Hashable | None],
) -> list[Finding]:
    """Return a finding for each record whose key another record has, skipping empty keys."""
    keys = [key(record) for record in records]
    counts = Counter(k for k in keys if k is not None)
    return [
        Finding(type_name, name_of(record), rule, detail)
        for record, k in zip(records, keys, strict=True)
        if k is not None and counts[k] > 1
    ]


def repeats_of(model: Model, type_name: str, records: list[Record]) -> list[Finding]:
    """Return the records that repeat a Name, a unique value, or an identity."""
    attributes = model.attributes[type_name]
    identity = identity_of(attributes)
    found = repeated(type_name, records, "same-name", "Name", lambda r: name_of(r) or None)
    for attribute, definition in attributes.items():
        if definition.get("unique") is True and attribute not in identity:
            found += repeated(type_name, records, "same-value", attribute, value_at(attribute))
    if identity != ["Name"]:
        found += repeated(
            type_name,
            records,
            "same-identity",
            ", ".join(identity),
            lambda r: tuple(str(r.get(a)) for a in identity),
        )
    return found


def by_name(found: Found) -> dict[str, dict[str, Record]]:
    """Return each type's records by Name, case folded."""
    return {
        type_name: {name_of(r).casefold(): r for r in records}
        for type_name, records in found.records.items()
    }


def folded(value: Any) -> str | None:
    """Return a single reference's value case folded, or None where it states none."""
    return value.casefold() if isinstance(value, str) and value else None


def disagreements(
    model: Model, type_name: str, record: Record, records: dict[str, dict[str, Record]]
) -> list[Finding]:
    """Return a finding where a referenced record names another record on an agreed attribute."""
    found = []
    for attribute, definition in model.attributes[type_name].items():
        agreed = definition.get("agreesOn")
        target = folded(record.get(attribute))
        if not isinstance(agreed, list) or target is None or kind_of(definition) != "reference":
            continue
        other = records.get(targets_of(definition)[0], {}).get(target)
        if other is None:
            continue
        for shared in agreed:
            ours, theirs = record.get(shared), other.get(shared)
            if folded(ours) and folded(theirs) and folded(ours) != folded(theirs):
                found.append(
                    Finding(
                        type_name,
                        name_of(record),
                        "disagrees",
                        f"{attribute}: {record[attribute]} names {shared} {theirs}, "
                        f"and this record names {ours}",
                    )
                )
    return found


def findings(model: Model, found: Found) -> list[Finding]:
    """Return every finding: the files' first, then each type's in the model's order."""
    names = names_in(found)
    records_by_name = by_name(found)
    result = list(found.findings)
    for type_name in model.types():
        records = found.records.get(type_name, [])
        for record in records:
            result += shape_of(model, type_name, record)
            result += references_of(model, type_name, record, names)
            result += disagreements(model, type_name, record, records_by_name)
        result += repeats_of(model, type_name, records)
    return (
        result
        + numbers.missing(found)
        + approvals.findings(found)
        + markings.findings(found)
        + lifecycle.findings(model, found)
    )
