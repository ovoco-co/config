"""The rows the records make, references by Name."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from cmdbkit.model import Model
from cmdbkit.names import name_of
from cmdbkit.records.files import Found, Record
from cmdbkit.tables.plan import column_of, either_of, identity_of, kind_of, targets_of, typed_of

Row = dict[str, Any]
Target = tuple[str, str]


class Cycle(Exception):
    """The references rows need when added form a cycle, so no type can load first."""


@dataclass
class Rows:
    """Each table's rows by Name, each link table's targets by source Name, and where each points.

    A reference holds the Name of the record it names. `targets` gives each reference column's
    table, and `sources` each link table's source table.
    """

    rows: dict[str, dict[str, Row]] = field(default_factory=dict)
    links: dict[str, dict[str, list[Target]]] = field(default_factory=dict)
    targets: dict[str, dict[str, str]] = field(default_factory=dict)
    sources: dict[str, str] = field(default_factory=dict)


def first_of(model: Model, type_name: str) -> dict[str, list[str]]:
    """Return the references a row needs when it is added, by attribute, with the types each names.

    A reference is needed when the model marks it required, or when it is part of the identity,
    whose unique index holds from the first statement. A reference to the type itself waits.
    """
    identity = identity_of(model.attributes[type_name])
    return {
        attribute: targets_of(definition)
        for attribute, definition in model.attributes[type_name].items()
        if kind_of(definition) == "reference"
        and type_name not in targets_of(definition)
        and (definition.get("required") is True or attribute in identity)
    }


def order(model: Model) -> list[str]:
    """Return the types, each after the types its first references name, else in model order."""
    waiting = model.types()
    placed: list[str] = []
    while waiting:
        ready = next(
            (
                t
                for t in waiting
                if {n for named in first_of(model, t).values() for n in named} <= set(placed)
            ),
            None,
        )
        if ready is None:
            raise Cycle(f"These types need each other's records first: {', '.join(waiting)}")
        placed.append(ready)
        waiting.remove(ready)
    return placed


def early_of(model: Model, type_name: str) -> set[str]:
    """Return the reference columns the first pass sets."""
    attributes = model.attributes[type_name]
    return {
        column
        for attribute in first_of(model, type_name)
        for column in either_of(attribute, attributes[attribute])
        or [column_of(attribute, attributes[attribute])]
    }


def value_of(kind: str | None, value: Any) -> Any:
    """Return a value as its column keeps it."""
    if value is None or value == []:
        return None
    return date.fromisoformat(value) if kind == "date" else value


def holding(targets: list[str], value: str, names: dict[str, set[str]]) -> tuple[str | None, str]:
    """Return the type whose records hold a value's Name, the one it names first, and the Name."""
    typed, bare = typed_of(value, targets)
    if typed:
        return typed, bare
    return next((t for t in targets if bare in names.get(t, set())), None), bare


def row_of(
    model: Model, type_name: str, record: Record, names: dict[str, set[str]] | None = None
) -> Row:
    """Return a record's row: a value per column, None where the record states none.

    A reference to one of several types fills the column of the type whose records hold the Name.
    """
    row: Row = {}
    for attribute, definition in model.attributes[type_name].items():
        if kind_of(definition) == "references":
            continue
        value = value_of(kind_of(definition), record.get(attribute))
        either = either_of(attribute, definition)
        if not either:
            row[column_of(attribute, definition)] = value
            continue
        holder, bare = holding(list(either.values()), value, names or {}) if value else (None, "")
        row.update({column: bare if t == holder else None for column, t in either.items()})
    return row


def holder_of(definition: dict[str, Any], target: str, names: dict[str, set[str]]) -> Target:
    """Return the table of the record a Name in a many-valued reference names, and the Name."""
    holder, bare = holding(targets_of(definition), target, names)
    return name_of(holder or targets_of(definition)[0]), bare


def wanted(model: Model, found: Found) -> Rows:
    """Return the rows and the link rows the records make."""
    names = {t: {str(r.get("Name")) for r in records} for t, records in found.records.items()}
    result = Rows()
    for type_name in model.types():
        table = name_of(type_name)
        records = found.records.get(type_name, [])
        attributes = model.attributes[type_name]
        result.rows[table] = {str(r["Name"]): row_of(model, type_name, r, names) for r in records}
        result.targets[table] = {}
        for a, d in attributes.items():
            if kind_of(d) != "reference":
                continue
            either = either_of(a, d)
            if either:
                result.targets[table].update({c: name_of(t) for c, t in either.items()})
            else:
                result.targets[table][column_of(a, d)] = name_of(targets_of(d)[0])
        for attribute, definition in attributes.items():
            if kind_of(definition) != "references":
                continue
            link = f"{table}__{name_of(attribute)}"
            result.sources[link] = table
            result.links[link] = {
                str(r["Name"]): [holder_of(definition, t, names) for t in r.get(attribute) or []]
                for r in records
            }
    return result
