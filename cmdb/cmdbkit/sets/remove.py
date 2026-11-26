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
    """Return the removal's statements: link rows, then references, then rows in reverse order."""
    removed = {
        table: [held.ids[table][name] for name in names]
        for table, names in unrecorded.items()
        if names
    }
    tables = {t.name: t for t in found.tables}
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
        keyed = {key.column for key in table.keys}
        cleared = [c.name for c in table.columns if c.name in keyed and c.nullable]
        if cleared:
            setting = ", ".join(f"{quote(c)} = NULL" for c in cleared)
            result += batched(f"UPDATE {qualified(table)} SET {setting} WHERE [id] IN ({{}});", ids)
    for type_name in reversed(order(model)):
        table_name = name_of(type_name)
        if removed.get(table_name):
            result += batched(
                f"DELETE FROM {qualified(tables[table_name])} WHERE [id] IN ({{}});",
                removed[table_name],
            )
    return result
