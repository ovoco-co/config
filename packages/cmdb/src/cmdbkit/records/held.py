"""The rows a database has, references turned back into Names."""

from dataclasses import dataclass, field
from typing import Any

from cmdbkit import database
from cmdbkit.names import quote
from cmdbkit.records.rows import Rows
from cmdbkit.tables.plan import Plan, Table

STAMPS = ("id", "name", "created_at", "updated_at")


@dataclass
class Held:
    """The rows a database has by Name, each row's id, and each link table's target columns."""

    rows: Rows = field(default_factory=Rows)
    ids: dict[str, dict[str, int]] = field(default_factory=dict)
    columns: dict[str, dict[str, str]] = field(default_factory=dict)


def columns_of(table: Table) -> list[str]:
    """Return a type table's columns the records fill."""
    return [c.name for c in table.columns if c.name not in STAMPS]


def targets_of(table: Table) -> dict[str, str]:
    """Return each key column of a table with the table it names."""
    return {key.column: key.target for key in table.keys}


def read(connection: Any, found: Plan) -> Held:
    """Return the rows and the link rows a database has, with each row's id."""
    held = Held()
    raw: dict[str, list[tuple[Any, ...]]] = {}
    names: dict[str, dict[int, str]] = {}
    types = [t for t in found.tables if t.kind == "type"]
    for table in types:
        columns = columns_of(table)
        selected = ", ".join(quote(c) for c in ["id", "name", *columns])
        raw[table.name] = database.query(
            connection,
            f"SELECT {selected} FROM {quote(table.schema)}.{quote(table.name)} ORDER BY [id];",
        )
        held.ids[table.name] = {row[1]: row[0] for row in raw[table.name]}
        names[table.name] = {row[0]: row[1] for row in raw[table.name]}
    for table in types:
        columns = columns_of(table)
        targets = targets_of(table)
        held.rows.targets[table.name] = targets
        held.rows.rows[table.name] = {
            row[1]: {
                c: names[targets[c]].get(v) if c in targets and v is not None else v
                for c, v in zip(columns, row[2:], strict=True)
            }
            for row in raw[table.name]
        }
    for table in (t for t in found.tables if t.kind == "link"):
        targets = targets_of(table)
        source = targets.pop("source_id")
        held.rows.sources[table.name] = source
        chosen = list(targets)
        held.columns[table.name] = {target: column for column, target in targets.items()}
        selected = ", ".join(quote(c) for c in ["source_id", *chosen])
        links: dict[str, list[tuple[str, str]]] = {}
        for row in database.query(
            connection,
            f"SELECT {selected} FROM {quote(table.schema)}.{quote(table.name)} "
            "ORDER BY [source_id], [position];",
        ):
            column, target = next(
                (c, v) for c, v in zip(chosen, row[1:], strict=True) if v is not None
            )
            links.setdefault(names[source][row[0]], []).append(
                (targets[column], names[targets[column]][target])
            )
        held.rows.links[table.name] = links
    return held
