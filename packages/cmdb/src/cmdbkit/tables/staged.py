"""A required column added to a table that has rows, in two steps.

SQL Server adds a NOT NULL column to a table with rows only with a default, and the kit gives
no default, since a default is a value no source gave. So the first apply adds the column as
nullable, and holds back its keys, checks, and indexes, since `ALTER COLUMN` refuses a column
a key or a check uses. Once no row leaves the column empty, a later apply makes it NOT NULL,
then adds what it held back.
"""

from dataclasses import dataclass, field, replace

from kitcore.sqlserver_tables import Column, Listing, Table, base, phrase, quote


@dataclass
class Staged:
    """The tables to apply now, the columns made NOT NULL first, and what waits."""

    tables: list[Table]
    alters: list[str] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)
    stopped: list[str] = field(default_factory=list)


def uses(table: Table, column: str) -> tuple[Table, bool]:
    """Return the table without the keys, checks, and indexes that use a column, and if any did."""
    named = quote(column)
    keys = tuple(k for k in table.keys if k.column != column)
    checks = tuple((n, r) for n, r in table.checks if named not in r)
    indexes = tuple(
        i for i in table.indexes if column not in i.columns and named not in (i.where or "")
    )
    trimmed = replace(table, keys=keys, checks=checks, indexes=indexes)
    return trimmed, trimmed != table


def alter(table: Table, column: Column) -> str:
    """Return the statement that makes a column NOT NULL, with its type restated."""
    named = f"{quote(table.schema)}.{quote(table.name)}"
    return f"ALTER TABLE {named} ALTER COLUMN {quote(column.name)} {column.sql_type} NOT NULL;"


def stage(
    tables: list[Table],
    listing: Listing,
    rows: dict[str, int],
    empty: dict[tuple[str, str], int],
) -> Staged:
    """Return what an apply runs, from the plan, the listing, and the counts read.

    `rows` gives each table's count of rows, and `empty` each column's count of rows that leave
    it empty, for the columns the database allows NULL in and the plan does not. Outcomes: a new
    required column on a table with rows is added nullable and waits; a nullable column the plan
    requires is altered once no row leaves it empty, and waits otherwise; a column of another
    type, a column the plan lacks, and a table the plan lacks each stop the apply after the
    additions.
    """
    found = Staged([])
    for table in tables:
        held = listing.tables.get(table.name)
        if held is None:
            found.tables.append(table)
            continue
        columns = list(table.columns)
        for place, column in enumerate(columns):
            stated = held.columns.get(column.name)
            where = f"{table.schema}.{table.name}.{column.name}"
            if stated is None:
                if not column.nullable and rows.get(table.name, 0) > 0:
                    columns[place] = replace(column, nullable=True)
                    table, _ = uses(table, column.name)
                    found.waiting.append(f"{where}: required, not yet enforced")
                continue
            if base(stated[0]) != base(column.sql_type):
                found.stopped.append(
                    f"{where} is {phrase(*stated)}, and the plan states "
                    f"{phrase(column.sql_type, column.nullable)}; "
                    "it needs a specification of its own"
                )
                continue
            if stated[1] and not column.nullable:
                left = empty.get((table.name, column.name), 0)
                if left == 0:
                    found.alters.append(alter(table, column))
                else:
                    table, _ = uses(table, column.name)
                    found.waiting.append(
                        f"{where}: required, not yet enforced; {left} rows leave it empty"
                    )
        planned = {c.name for c in table.columns}
        found.stopped += [
            f"{table.schema}.{table.name}.{name} is in the database and not in the plan, as for a "
            "removed attribute; it needs a specification of its own"
            for name in sorted(held.columns)
            if name not in planned
        ]
        found.tables.append(replace(table, columns=tuple(columns)))
    named = {t.name for t in tables}
    schema = next(iter({t.schema for t in tables}), "cm")
    found.stopped += [
        f"{schema}.{name} is in the database and not in the plan, as for a renamed or removed "
        "type; it needs a specification of its own"
        for name in sorted(listing.tables)
        if name not in named
    ]
    return found


def nullable_required(tables: list[Table], listing: Listing) -> list[tuple[str, str]]:
    """Return each column the database allows NULL in and the plan requires, as table and column."""
    found = []
    for table in tables:
        held = listing.tables.get(table.name)
        for column in table.columns if held else ():
            stated = held.columns.get(column.name) if held else None
            if stated and stated[1] and not column.nullable:
                found.append((table.name, column.name))
    return found


def growing(tables: list[Table], listing: Listing) -> list[str]:
    """Return each table the database has that the plan gives a required column it lacks."""
    return [
        t.name
        for t in tables
        if t.name in listing.tables
        and any(not c.nullable and c.name not in listing.tables[t.name].columns for c in t.columns)
    ]
