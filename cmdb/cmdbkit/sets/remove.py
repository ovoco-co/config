"""The statements that remove the rows a working set does not state."""

from typing import Any

from cmdbkit.model import Model
from cmdbkit.names import name_of, quote
from cmdbkit.records.held import Held
from cmdbkit.records.rows import order
from cmdbkit.tables.plan import Plan, Table

BATCH = 1000
Statement = tuple[str, tuple[Any, ...]]


def qualified(table: Table) -> str:
    """Return a table's name with its schema, in brackets."""
    return f"{quote(table.schema)}.{quote(table.name)}"


def batched(text: str, ids: list[int]) -> list[Statement]:
    """Return a statement per batch of ids, its `{}` the batch's markers."""
    return [
        (text.format(", ".join(["%s"] * len(ids[i : i + BATCH]))), tuple(ids[i : i + BATCH]))
        for i in range(0, len(ids), BATCH)
    ]


def statements(
    model: Model, found: Plan, held: Held, unrecorded: dict[str, list[str]]
) -> list[Statement]:
    """Return the removal's statements: link rows, then references, then rows in reverse order.

    Outcomes: a removed row's reference is cleared only where the delete could not otherwise
    run: one to its own table, or to a table whose rows are deleted before its own. A reference
    to a table deleted after its own is left, since the row is gone first; clearing it would make
    removed rows alike in an identity of references, which the identity index refuses.
    """
    removed = {
        table: [held.ids[table][name] for name in names]
        for table, names in unrecorded.items()
        if names
    }
    tables = {t.name: t for t in found.tables}
    deleting = [name_of(type_name) for type_name in reversed(order(model))]
    place = {table_name: at for at, table_name in enumerate(deleting)}
    result: list[Statement] = []
    for link in (t for t in found.tables if t.kind == "link"):
        for key in link.keys:
            if removed.get(key.target):
                result += batched(
                    f"DELETE FROM {qualified(link)} WHERE {quote(key.column)} IN ({{}});",
                    removed[key.target],
                )
    for table_name, ids in removed.items():
        table = tables[table_name]
        nullable = {c.name for c in table.columns if c.nullable}
        cleared = [
            key.column
            for key in table.keys
            if key.column in nullable
            and removed.get(key.target)
            and place.get(key.target, -1) <= place.get(table_name, -1)
        ]
        if cleared:
            setting = ", ".join(f"{quote(c)} = NULL" for c in dict.fromkeys(cleared))
            result += batched(f"UPDATE {qualified(table)} SET {setting} WHERE [id] IN ({{}});", ids)
    for table_name in deleting:
        if removed.get(table_name):
            result += batched(
                f"DELETE FROM {qualified(tables[table_name])} WHERE [id] IN ({{}});",
                removed[table_name],
            )
    return result
