"""The text of each statement the warehouse's tables are made with, and of the script."""

from cmkit.warehouse.plan import Column, Index, Key, Table

HEADER = (
    "SET ANSI_NULLS, QUOTED_IDENTIFIER, ANSI_PADDING, ANSI_WARNINGS, ARITHABORT, "
    "CONCAT_NULL_YIELDS_NULL ON;\nSET NUMERIC_ROUNDABORT OFF;"
)
READY = (
    "-- The database is ready. "
    "It has every table, column, key, index, check, and description the plan states."
)


def quote(name: str) -> str:
    """Return a SQL Server name in brackets."""
    return "[" + name.replace("]", "]]") + "]"


def literal(text: str) -> str:
    """Return text as a SQL Server Unicode string."""
    return "N'" + text.replace("'", "''") + "'"


def qualified(table: Table) -> str:
    """Return a table's name with its schema, in brackets."""
    return f"{quote(table.schema)}.{quote(table.name)}"


def definition(column: Column) -> str:
    """Return a column as a line of CREATE TABLE or ALTER TABLE ADD."""
    return f"{quote(column.name)} {column.sql_type} {'NULL' if column.nullable else 'NOT NULL'}"


def create_schema(schema: str) -> str:
    """Return the statement that creates a schema."""
    return f"CREATE SCHEMA {quote(schema)};"


def create_table(table: Table) -> str:
    """Return a table's CREATE TABLE, with its key and its checks."""
    name, columns = table.primary_key
    lines = [definition(column) for column in table.columns]
    keyed = ", ".join(quote(c) for c in columns)
    lines.append(f"CONSTRAINT {quote(name)} PRIMARY KEY ({keyed})")
    lines += [f"CONSTRAINT {quote(check)} CHECK ({rule})" for check, rule in table.checks]
    return f"CREATE TABLE {qualified(table)} (\n  " + ",\n  ".join(lines) + "\n);"


def add_column(table: Table, column: Column) -> str:
    """Return the ALTER TABLE that adds a column."""
    return f"ALTER TABLE {qualified(table)} ADD {definition(column)};"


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


def script(statements: list[str]) -> str:
    """Return the statements as a script, each batch ended with GO."""
    if not statements:
        return READY + "\n"
    return "".join(f"{batch}\nGO\n" for batch in [HEADER, *statements])
