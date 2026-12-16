"""The statements that make the changes, in three passes."""

from typing import Any

from cmdbkit import database
from cmdbkit.model import Model
from cmdbkit.names import name_of, quote
from cmdbkit.records.changes import Changes
from cmdbkit.records.held import Held
from cmdbkit.records.rows import Row, Rows, early_of, order
from cmdbkit.tables.plan import SCHEMA


def qualified(table: str) -> str:
    """Return a table of the `cm` schema in brackets."""
    return f"{quote(SCHEMA)}.{quote(table)}"


def resolved(
    row: Row, columns: list[str], targets: dict[str, str], ids: dict[str, dict[str, int]]
) -> tuple[Any, ...]:
    """Return the values of columns, each reference the id of the record it names."""
    return tuple(
        ids[targets[c]][row[c]] if c in targets and row[c] is not None else row[c] for c in columns
    )


def insert(
    connection: Any, table: str, name: str, columns: list[str], values: tuple[Any, ...]
) -> int:
    """Add a row and return its id.

    Both stamps take one reading of the clock: two defaults are read apart, and can fall either
    side of a tick of it, so a row only added would read as changed.
    """
    named = ", ".join(quote(c) for c in ["name", *columns, "created_at", "updated_at"])
    marks = ", ".join(["%s"] * (len(columns) + 1))
    found = database.execute(
        connection,
        f"INSERT INTO {qualified(table)} ({named}) OUTPUT INSERTED.[id] "
        f"SELECT {marks}, [clock].[now], [clock].[now] "
        "FROM (SELECT SYSUTCDATETIME() AS [now]) AS [clock];",
        (name, *values),
    )
    assert found is not None
    return int(found[0])


def update(
    connection: Any,
    table: str,
    row_id: int,
    columns: list[str],
    values: tuple[Any, ...],
    stamp: bool = True,
) -> None:
    """Set columns of one row, and with `stamp` move its `updated_at`."""
    named = ", ".join(f"{quote(c)} = %s" for c in columns)
    moved = ", [updated_at] = SYSUTCDATETIME()" if stamp else ""
    database.execute(
        connection,
        f"UPDATE {qualified(table)} SET {named}{moved} WHERE [id] = %s;",
        (*values, row_id),
    )


def replace_links(
    connection: Any,
    link: str,
    source: str,
    source_id: int,
    targets: list[tuple[str, str]],
    columns: dict[str, str],
    ids: dict[str, dict[str, int]],
    stamp: bool,
) -> int:
    """Make one source's link rows the targets in order, and return the count of statements.

    With `stamp`, the source row's `updated_at` moves, since its list is part of the record.
    """
    database.execute(
        connection, f"DELETE FROM {qualified(link)} WHERE [source_id] = %s;", (source_id,)
    )
    for position, (table, name) in enumerate(targets, start=1):
        database.execute(
            connection,
            f"INSERT INTO {qualified(link)} ([source_id], "
            f"{quote(columns[table])}, [position]) "
            "VALUES (%s, %s, %s);",
            (source_id, ids[table][name], position),
        )
    if stamp:
        database.execute(
            connection,
            f"UPDATE {qualified(source)} SET [updated_at] = SYSUTCDATETIME() WHERE [id] = %s;",
            (source_id,),
        )
    return 1 + len(targets) + stamp


def values_pass(
    connection: Any,
    table: str,
    early: set[str],
    wanted: Rows,
    found: Changes,
    ids: dict[str, dict[str, int]],
) -> int:
    """Add and change a table's rows with their values and the references they need first."""
    rows, targets = wanted.rows[table], wanted.targets[table]
    first = [c for c in next(iter(rows.values()), {}) if c not in targets or c in early]
    ran = 0
    for name, old in found.renamed.get(table, {}).items():
        ids[table][name] = ids[table].pop(old)
        update(connection, table, ids[table][name], ["name"], (name,))
        ran += 1
    for name in found.added.get(table, []):
        ids[table][name] = insert(
            connection, table, name, first, resolved(rows[name], first, targets, ids)
        )
        ran += 1
    for name, differ in found.changed.get(table, {}).items():
        now = [c for c in differ if c in first]
        if now:
            update(
                connection, table, ids[table][name], now, resolved(rows[name], now, targets, ids)
            )
            ran += 1
    return ran


def references_pass(
    connection: Any,
    table: str,
    early: set[str],
    wanted: Rows,
    found: Changes,
    ids: dict[str, dict[str, int]],
) -> int:
    """Set a table's other references, once every row they name is there.

    Setting them on a row this load added is part of adding it, so its `updated_at` stays.
    """
    rows, targets = wanted.rows[table], wanted.targets[table]
    late = [c for c in targets if c not in early]
    added = found.added.get(table, [])
    pending = {name: [c for c in late if rows[name][c] is not None] for name in added}
    pending.update(
        {
            name: [c for c in differ if c in late]
            for name, differ in found.changed.get(table, {}).items()
        }
    )
    ran = 0
    for name, columns in pending.items():
        if columns:
            update(
                connection,
                table,
                ids[table][name],
                columns,
                resolved(rows[name], columns, targets, ids),
                stamp=name not in added,
            )
            ran += 1
    return ran


def apply(connection: Any, model: Model, wanted: Rows, held: Held, found: Changes) -> int:
    """Run the changes in three passes, values, then references, then links, and count them."""
    ids = {table: dict(by_name) for table, by_name in held.ids.items()}
    tables = [(name_of(t), early_of(model, t)) for t in order(model)]
    ran = sum(values_pass(connection, t, early, wanted, found, ids) for t, early in tables)
    ran += sum(references_pass(connection, t, early, wanted, found, ids) for t, early in tables)
    for link, sources in found.links.items():
        source = wanted.sources[link]
        added = set(found.added.get(source, []))
        for name in sources:
            ran += replace_links(
                connection,
                link,
                source,
                ids[source][name],
                wanted.links[link][name],
                held.columns[link],
                ids,
                stamp=name not in added,
            )
    return ran
