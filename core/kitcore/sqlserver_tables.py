"""The tables a kit plans in SQL Server: the plan's parts, the catalog, the SQL, and the comparison.

Each function takes the schema it works in from the plan's tables or as an argument, so the
warehouse's `wh` and the CMDB's `cm` share one copy.
"""

from dataclasses import dataclass, field
from typing import Any

from kitcore import sqlserver

HEADER = (
    "SET ANSI_NULLS, QUOTED_IDENTIFIER, ANSI_PADDING, ANSI_WARNINGS, ARITHABORT, "
    "CONCAT_NULL_YIELDS_NULL ON;\nSET NUMERIC_ROUNDABORT OFF;"
)
READY = (
    "-- The database is ready. "
    "It has every table, column, key, index, check, and description the plan states."
)
TABLES = """
FROM sys.tables t
JOIN sys.schemas s ON s.schema_id = t.schema_id
"""
WIDE = ("nvarchar", "nchar")
SIZED = ("nvarchar", "nchar", "varchar", "char", "varbinary", "binary")
EXACT = ("decimal", "numeric")
QUERIES = {
    "schemas": "SELECT name FROM sys.schemas ORDER BY name",
    "columns": "SELECT t.name, c.name, ty.name, c.max_length, c.precision, c.scale, c.is_nullable"
    + TABLES
    + """JOIN sys.columns c ON c.object_id = t.object_id
JOIN sys.types ty ON ty.user_type_id = c.user_type_id
WHERE s.name = %s ORDER BY t.name, c.column_id""",
    "references": "SELECT t.name, c.name, target.name"
    + TABLES
    + """JOIN sys.foreign_key_columns k ON k.parent_object_id = t.object_id
JOIN sys.columns c ON c.object_id = k.parent_object_id AND c.column_id = k.parent_column_id
JOIN sys.tables target ON target.object_id = k.referenced_object_id
WHERE s.name = %s ORDER BY t.name, c.name""",
    "indexes": "SELECT t.name, i.name"
    + TABLES
    + """JOIN sys.indexes i ON i.object_id = t.object_id
WHERE s.name = %s AND i.is_primary_key = 0 AND i.name IS NOT NULL ORDER BY t.name, i.name""",
    "keys": "SELECT t.name, k.name"
    + TABLES
    + """JOIN sys.foreign_keys k ON k.parent_object_id = t.object_id
WHERE s.name = %s ORDER BY t.name, k.name""",
    "checks": "SELECT t.name, k.name"
    + TABLES
    + """JOIN sys.check_constraints k ON k.parent_object_id = t.object_id
WHERE s.name = %s ORDER BY t.name, k.name""",
    "descriptions": "SELECT t.name, c.name, CAST(p.value AS nvarchar(4000))"
    + TABLES
    + """JOIN sys.extended_properties p ON p.major_id = t.object_id
LEFT JOIN sys.columns c ON c.object_id = p.major_id AND c.column_id = p.minor_id
WHERE s.name = %s AND p.class = 1 AND p.name = 'MS_Description' AND p.minor_id >= 0
ORDER BY t.name, c.name""",
}


@dataclass(frozen=True)
class Column:
    """A column of a table: its type, whether it allows NULL, what it holds, and its default."""

    name: str
    sql_type: str
    nullable: bool
    description: str = ""
    default: str | None = None


@dataclass(frozen=True)
class Index:
    """An index on a table, unique or not, filtered or not."""

    name: str
    columns: tuple[str, ...]
    unique: bool
    where: str | None = None


@dataclass(frozen=True)
class Key:
    """A foreign key to a column of a table in the schema, its own included, `id` by default."""

    name: str
    column: str
    target: str
    target_column: str = "id"


@dataclass(frozen=True)
class Table:
    """A table with its schema, kind, description, columns, keys, indexes, and checks.

    `replaces` names the indexes of an earlier plan that its own indexes take the place of.
    """

    schema: str
    name: str
    kind: str
    description: str
    columns: tuple[Column, ...]
    primary_key: tuple[str, tuple[str, ...]]
    indexes: tuple[Index, ...] = ()
    keys: tuple[Key, ...] = ()
    checks: tuple[tuple[str, str], ...] = ()
    replaces: tuple[str, ...] = ()


@dataclass
class Listed:
    """What a database has for one table."""

    columns: dict[str, tuple[str, bool]] = field(default_factory=dict)
    references: dict[str, str] = field(default_factory=dict)
    indexes: set[str] = field(default_factory=set)
    keys: set[str] = field(default_factory=set)
    checks: set[str] = field(default_factory=set)
    description: str | None = None
    column_descriptions: dict[str, str] = field(default_factory=dict)


@dataclass
class Listing:
    """What a database has: its schemas, and its tables in one schema."""

    schemas: set[str] = field(default_factory=set)
    tables: dict[str, Listed] = field(default_factory=dict)


def type_of(name: str, length: int, precision: int = 0, scale: int = 0) -> str:
    """Return a column's type as the plan writes it, from its name, length, precision, and scale."""
    if name in SIZED:
        if length == -1:
            return f"{name}(max)"
        return f"{name}({length // 2 if name in WIDE else length})"
    if name in EXACT:
        return f"{name}({precision},{scale})"
    return name


def listing_of(rows: dict[str, list[list[Any]]]) -> Listing:
    """Return the listing the catalog's rows state."""
    found = Listing({str(row[0]) for row in rows["schemas"]})
    for table, column, name, length, precision, scale, nullable in rows["columns"]:
        held = found.tables.setdefault(table, Listed())
        held.columns[column] = (type_of(name, length, precision, scale), bool(nullable))
    for table, column, target in rows["references"]:
        found.tables.setdefault(table, Listed()).references[column] = target
    for kind in ("indexes", "keys", "checks"):
        for table, name in rows[kind]:
            getattr(found.tables.setdefault(table, Listed()), kind).add(name)
    for table, column, text in rows["descriptions"]:
        held = found.tables.setdefault(table, Listed())
        if column is None:
            held.description = text
        else:
            held.column_descriptions[column] = text
    return found


def rows_of(connection: Any, schema: str) -> dict[str, list[list[Any]]]:
    """Return the catalog's rows for one schema, by query."""
    return {
        name: [
            list(row)
            for row in sqlserver.query(connection, text, (schema,) if "%s" in text else ())
        ]
        for name, text in QUERIES.items()
    }


def read(connection: Any, schema: str) -> Listing:
    """Return what a database has in one schema."""
    return listing_of(rows_of(connection, schema))


def quote(name: str) -> str:
    """Return a SQL Server name in brackets."""
    return "[" + name.replace("]", "]]") + "]"


def literal(text: str) -> str:
    """Return text as a SQL Server Unicode string."""
    return "N'" + text.replace("'", "''") + "'"


def qualified(table: Table) -> str:
    """Return a table's name with its schema, in brackets."""
    return f"{quote(table.schema)}.{quote(table.name)}"


def definition(table: Table, column: Column) -> str:
    """Return a column as a line of CREATE TABLE or ALTER TABLE ADD, with its default if any."""
    line = f"{quote(column.name)} {column.sql_type} {'NULL' if column.nullable else 'NOT NULL'}"
    if column.default:
        line += f" CONSTRAINT {quote(f'df_{table.name}__{column.name}')} DEFAULT {column.default}"
    return line


def create_schema(schema: str) -> str:
    """Return the statement that creates a schema."""
    return f"CREATE SCHEMA {quote(schema)};"


def create_table(table: Table) -> str:
    """Return a table's CREATE TABLE, with its key and its checks."""
    name, columns = table.primary_key
    lines = [definition(table, column) for column in table.columns]
    keyed = ", ".join(quote(c) for c in columns)
    lines.append(f"CONSTRAINT {quote(name)} PRIMARY KEY ({keyed})")
    lines += [f"CONSTRAINT {quote(check)} CHECK ({rule})" for check, rule in table.checks]
    return f"CREATE TABLE {qualified(table)} (\n  " + ",\n  ".join(lines) + "\n);"


def add_column(table: Table, column: Column) -> str:
    """Return the ALTER TABLE that adds a column."""
    return f"ALTER TABLE {qualified(table)} ADD {definition(table, column)};"


def create_index(table: Table, index: Index) -> str:
    """Return an index's CREATE INDEX."""
    unique = "UNIQUE " if index.unique else ""
    columns = ", ".join(quote(c) for c in index.columns)
    where = f" WHERE {index.where}" if index.where else ""
    return f"CREATE {unique}INDEX {quote(index.name)} ON {qualified(table)} ({columns}){where};"


def drop_table(table: Table) -> str:
    """Return the DROP TABLE of a table."""
    return f"DROP TABLE {qualified(table)};"


def drop_index(table: Table, name: str) -> str:
    """Return the DROP INDEX of an index of a table."""
    return f"DROP INDEX {quote(name)} ON {qualified(table)};"


def add_key(table: Table, key: Key) -> str:
    """Return the ALTER TABLE that adds a foreign key."""
    return (
        f"ALTER TABLE {qualified(table)} ADD CONSTRAINT {quote(key.name)} FOREIGN KEY "
        f"({quote(key.column)}) REFERENCES {quote(table.schema)}.{quote(key.target)} "
        f"({quote(key.target_column)});"
    )


def add_check(table: Table, name: str, rule: str) -> str:
    """Return the ALTER TABLE that adds a check constraint."""
    return f"ALTER TABLE {qualified(table)} ADD CONSTRAINT {quote(name)} CHECK ({rule});"


def describe(schema: str, table: str, column: str | None, text: str, exists: bool) -> str:
    """Return the statement that sets a table's or a column's description."""
    procedure = "sp_updateextendedproperty" if exists else "sp_addextendedproperty"
    target = (
        f"@level0type = N'SCHEMA', @level0name = {literal(schema)}, "
        f"@level1type = N'TABLE', @level1name = {literal(table)}"
    )
    if column is not None:
        target += f", @level2type = N'COLUMN', @level2name = {literal(column)}"
    return f"EXEC {procedure} @name = N'MS_Description', @value = {literal(text)}, {target};"


def script(statements: list[str], ready: str = READY) -> str:
    """Return the statements as a script, each batch ended with GO, or the ready line for none."""
    if not statements:
        return ready + "\n"
    return "".join(f"{batch}\nGO\n" for batch in [HEADER, *statements])


def base(sql_type: str) -> str:
    """Return a column type without its identity clause, in lower case."""
    return " ".join(sql_type.lower().split()).replace(" identity(1,1)", "")


def phrase(sql_type: str, nullable: bool) -> str:
    """Return a column's type and nullability as one phrase."""
    return f"{base(sql_type)} {'NULL' if nullable else 'NOT NULL'}"


def described(tables: list[Table], listing: Listing) -> list[str]:
    """Return the statements that set the descriptions a database lacks or states otherwise."""
    found = []
    for table in tables:
        held = listing.tables.get(table.name)
        stated = held.description if held else None
        if table.description and stated != table.description:
            found.append(
                describe(table.schema, table.name, None, table.description, stated is not None)
            )
        for column in table.columns:
            stated = held.column_descriptions.get(column.name) if held else None
            if column.description and stated != column.description:
                found.append(
                    describe(
                        table.schema,
                        table.name,
                        column.name,
                        column.description,
                        stated is not None,
                    )
                )
    return found


def lacking(tables: list[Table], listing: Listing) -> list[str]:
    """Return the statements of the schema, tables, indexes, keys, and checks a database lacks."""
    schemas = sorted({t.schema for t in tables} - listing.schemas)
    created, added, indexed, keyed, checked = [], [], [], [], []
    for table in tables:
        held = listing.tables.get(table.name)
        if held is None:
            created.append(create_table(table))
        else:
            added += [add_column(table, c) for c in table.columns if c.name not in held.columns]
        indexed += [
            create_index(table, i)
            for i in table.indexes
            if held is None or i.name not in held.indexes
        ]
        keyed += [add_key(table, k) for k in table.keys if held is None or k.name not in held.keys]
        if held is not None:
            checked += [
                add_check(table, name, rule)
                for name, rule in table.checks
                if name not in held.checks
            ]
    return [*map(create_schema, schemas), *created, *added, *indexed, *keyed, *checked]


def replaced(tables: list[Table], listing: Listing) -> list[str]:
    """Return the DROP INDEX of each held index a planned table replaces."""
    found = []
    for table in tables:
        held = listing.tables.get(table.name)
        if held is not None:
            found += [drop_index(table, n) for n in table.replaces if n in held.indexes]
    return found


def statements(tables: list[Table], listing: Listing) -> list[str]:
    """Return the statements a database lacks, in the order they can run.

    The indexes the plan replaces are dropped first, so none stands beside the index that takes
    its place. The descriptions come last, once their tables and columns are there.
    """
    return [*replaced(tables, listing), *lacking(tables, listing), *described(tables, listing)]


def differences(
    tables: list[Table], listing: Listing, schema: str, source: str = "plan"
) -> list[str]:
    """Return the columns a database types otherwise, and the tables the source does not state.

    `schema` names the schema where the plan has no table, and `source` names what states the
    tables, such as the plan or the model.
    """
    found = []
    for table in tables:
        held = listing.tables.get(table.name)
        if held is None:
            continue
        for column in table.columns:
            stated = held.columns.get(column.name)
            if stated is not None and (base(stated[0]), stated[1]) != (
                base(column.sql_type),
                column.nullable,
            ):
                found.append(
                    f"{table.schema}.{table.name}.{column.name} is {phrase(*stated)}, "
                    f"and the plan states {phrase(column.sql_type, column.nullable)}"
                )
    planned = {t.name for t in tables}
    named = next(iter({t.schema for t in tables}), schema)
    found += [
        f"{named}.{name} is not a table the {source} states"
        for name in sorted(listing.tables)
        if name not in planned
    ]
    return found
