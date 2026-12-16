"""The tables and columns of what a release of the kit removed, dropped from the CM database.

The kit lists each release's removed types and attributes in `removed.json`, which the model
upgrade copies into the workspace's model. Before the cutover the data files are the record, and
the model upgrade keeps a removed type's records in the model's `removed` folder, so a removed
table goes with its rows. After the cutover the database is the record, so a removed table or
column that has rows stops the apply.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from cmdbkit.names import name_of, quote

FILE = "removed.json"


@dataclass(frozen=True)
class Removed:
    """The table names of the removed types and list attributes, and the removed columns."""

    tables: frozenset[str] = frozenset()
    columns: frozenset[tuple[str, str]] = frozenset()


@dataclass
class Drops:
    """The statements that drop what the kit removed, what it kept for its rows, and the stops."""

    statements: list[str] = field(default_factory=list)
    stopped: list[str] = field(default_factory=list)
    tables: set[str] = field(default_factory=set)
    columns: set[tuple[str, str]] = field(default_factory=set)
    kept_tables: set[str] = field(default_factory=set)
    kept_columns: set[tuple[str, str]] = field(default_factory=set)


def read(model_folder: Path) -> Removed:
    """Return what the model's list of removals names, as table and column names.

    An attribute gives two column names, its own and its own with `_id`, since an attribute that
    names another record keeps that record's id in the second, and the list does not say which.
    """
    path = model_folder / FILE
    releases = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    tables: set[str] = set()
    columns: set[tuple[str, str]] = set()
    for release in releases.values():
        tables |= {name_of(t) for t in release.get("types", [])}
        for attribute in release.get("attributes", []):
            type_name, name = attribute.split(".", 1)
            tables.add(f"{name_of(type_name)}__{name_of(name)}")
            columns.add((name_of(type_name), name_of(name)))
            columns.add((name_of(type_name), f"{name_of(name)}_id"))
    return Removed(frozenset(tables), frozenset(columns))


def _keys_into(schema: str, table: str) -> str:
    """Return a statement that drops each foreign key that points at a table."""
    target = f"{quote(schema)}.{quote(table)}"
    return (
        "DECLARE @drop nvarchar(max) = N''; "
        "SELECT @drop += N'ALTER TABLE ' + QUOTENAME(OBJECT_SCHEMA_NAME(parent_object_id)) + N'.' "
        "+ QUOTENAME(OBJECT_NAME(parent_object_id)) + N' DROP CONSTRAINT ' + QUOTENAME(name) "
        f"+ N';' FROM sys.foreign_keys WHERE referenced_object_id = OBJECT_ID(N'{target}'); "
        "EXEC sp_executesql @drop;"
    )


def _column_ties(schema: str, table: str, column: str) -> str:
    """Return a statement that drops the keys, checks, defaults, and indexes a column has."""
    target = f"{quote(schema)}.{quote(table)}"
    on = f"OBJECT_ID(N'{target}')"
    alter = f"N'ALTER TABLE {target} DROP CONSTRAINT ' + QUOTENAME(name) + N';'"
    return (
        "DECLARE @drop nvarchar(max) = N''; "
        f"SELECT @drop += {alter} FROM sys.foreign_keys k WHERE parent_object_id = {on} AND "
        "EXISTS (SELECT 1 FROM sys.foreign_key_columns c "
        "WHERE c.constraint_object_id = k.object_id "
        f"AND COL_NAME(c.parent_object_id, c.parent_column_id) = N'{column}'); "
        f"SELECT @drop += {alter} FROM sys.check_constraints WHERE parent_object_id = {on} AND "
        f"(COL_NAME(parent_object_id, parent_column_id) = N'{column}' "
        f"OR definition LIKE N'%[[]{column}]%'); "
        f"SELECT @drop += {alter} FROM sys.default_constraints WHERE parent_object_id = {on} AND "
        f"COL_NAME(parent_object_id, parent_column_id) = N'{column}'; "
        f"SELECT @drop += N'DROP INDEX ' + QUOTENAME(i.name) + N' ON {target};' "
        f"FROM sys.indexes i WHERE i.object_id = {on} AND i.is_primary_key = 0 AND EXISTS "
        "(SELECT 1 FROM sys.index_columns c WHERE c.object_id = i.object_id AND c.index_id = "
        f"i.index_id AND COL_NAME(c.object_id, c.column_id) = N'{column}'); "
        "EXEC sp_executesql @drop;"
    )


def drops(
    removed: Removed,
    schema: str,
    tables_held: dict[str, set[str]],
    rows: dict[str, int],
    valued: dict[tuple[str, str], int],
    cutover: bool,
    planned: dict[str, set[str]] | None = None,
) -> Drops:
    """Return the statements that drop what the kit removed and the database has.

    `tables_held` gives each table the database has with its columns, `rows` each removed
    table's count of rows, and `valued` each removed column's count of rows that give it a value.
    `planned` gives each table of the model's plan with its columns.
    Outcomes: an empty removed table or column is dropped; one with rows is dropped before the
    cutover, and stops the apply after it, naming the count; a table or column the plan has
    again, such as a type a later model adds back, is kept.
    """
    found = Drops()
    for table in sorted(t for t in removed.tables if t in tables_held):
        if table in (planned or {}):
            continue
        count = rows.get(table, 0)
        if count and cutover:
            noun, them = ("row", "it") if count == 1 else ("rows", "them")
            found.stopped.append(
                f"{schema}.{table} is a table the kit removed, and has {count} {noun} past the "
                f"cutover; copy {them} out, then drop it"
            )
            found.kept_tables.add(table)
            continue
        found.statements += [
            _keys_into(schema, table),
            f"DROP TABLE {quote(schema)}.{quote(table)};",
        ]
        found.tables.add(table)
    for table, column in sorted(removed.columns):
        if column not in tables_held.get(table, set()) or table in found.tables:
            continue
        if column in (planned or {}).get(table, set()):
            continue
        count = valued.get((table, column), 0)
        if count and cutover:
            noun, them = ("value", "it") if count == 1 else ("values", "them")
            found.stopped.append(
                f"{schema}.{table}.{column} is a column the kit removed, and has {count} {noun} "
                f"past the cutover; move {them}, then drop it"
            )
            found.kept_columns.add((table, column))
            continue
        found.statements += [
            _column_ties(schema, table, column),
            f"ALTER TABLE {quote(schema)}.{quote(table)} DROP COLUMN {quote(column)};",
        ]
        found.columns.add((table, column))
    return found


def without_removed(lines: list[str], found: Drops, schema: str) -> list[str]:
    """Return the staging's lines with those left out that name a thing the kit removed.

    The staging says a table or a column the plan lacks needs a specification of its own. The
    kit's list of removed names is that specification, so a removed thing gets one message: that
    it was dropped, or that it was kept for its rows.
    """
    named = tuple(
        [f"{schema}.{t} is in" for t in found.tables | found.kept_tables]
        + [f"{schema}.{t}.{c} is in" for t, c in found.columns | found.kept_columns]
    )
    return [line for line in lines if not line.startswith(named)]
