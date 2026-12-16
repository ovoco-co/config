"""Numbered migrations of a SQL Server schema whose shape a kit's code fixes.

A kit that keeps tables of its own in a SQL Server database lists the steps that make them,
numbered 1, 2, 3 and so on, each with the statements it runs. The database records each step
it has had in `<schema>.schema_migration`. `apply` runs the steps a database lacks, all in one
transaction, so a database is at one number or the next, never between. A database at a later
number than the kit knows is refused, since an earlier kit cannot read it.

This is the migration-based approach, for a schema the code fixes. A schema that a model
states, as the CMDB's does, is changed by comparing states instead (see
docs/architecture/cmdb-schema.md).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from kitcore import sqlserver
from kitcore.errors import Failure
from kitcore.sqlserver_tables import literal, quote

TABLE = "schema_migration"


@dataclass(frozen=True)
class SchemaMigration:
    """One numbered step: its number, its name, and the statements it runs, in order."""

    number: int
    name: str
    statements: tuple[str, ...] = ()


class LaterSchema(Failure):
    """The database's schema is at a later migration than this kit knows."""


class BadMigrations(ValueError):
    """A kit's migrations are not numbered 1, 2, 3 and so on, in order."""


def checked(migrations: Sequence[SchemaMigration]) -> tuple[SchemaMigration, ...]:
    """Return the migrations; BadMigrations where they are not numbered 1, 2, 3, in order."""
    if [m.number for m in migrations] != list(range(1, len(migrations) + 1)):
        raise BadMigrations("Migrations have to be numbered 1, 2, 3 and so on, in order")
    return tuple(migrations)


def setup_statements(schema: str) -> list[str]:
    """Return the statements that make the schema and its migration table where they're absent."""
    table = f"{quote(schema)}.{quote(TABLE)}"
    return [
        f"IF SCHEMA_ID({literal(schema)}) IS NULL EXEC(N'CREATE SCHEMA {quote(schema)}');",
        f"IF OBJECT_ID({literal(f'{schema}.{TABLE}')}, N'U') IS NULL "
        f"CREATE TABLE {table} ("
        f"[number] int NOT NULL CONSTRAINT {quote(f'pk_{schema}_{TABLE}')} PRIMARY KEY, "
        "[name] nvarchar(128) NOT NULL, "
        "[kit] nvarchar(64) NOT NULL, "
        f"[applied_at] datetime2 NOT NULL CONSTRAINT {quote(f'df_{schema}_{TABLE}__applied_at')}"
        " DEFAULT SYSUTCDATETIME());",
    ]


def applied(connection: Any, schema: str) -> int:
    """Return the number of the last migration the database had, or 0 for none."""
    found = sqlserver.query(
        connection,
        "SELECT CASE WHEN OBJECT_ID(%s, N'U') IS NULL THEN 0 ELSE 1 END;",
        (f"{schema}.{TABLE}",),
    )
    if not found[0][0]:
        return 0
    rows = sqlserver.query(connection, f"SELECT MAX([number]) FROM {quote(schema)}.{quote(TABLE)};")
    return int(rows[0][0] or 0)


def pending(
    at: int, migrations: Sequence[SchemaMigration], kit: str = "the kit"
) -> list[SchemaMigration]:
    """Return the migrations after the number the database is at.

    Outcomes: those after `at`; none where the database is at the latest; LaterSchema where it
    is at a number the migrations don't reach.
    """
    known = checked(migrations)
    if at > len(known):
        raise LaterSchema(
            f"The database's schema is at migration {at}, and {kit} knows {len(known)};"
            " use the kit that made it, or a later one"
        )
    return list(known[at:])


def apply(
    connection: Any, schema: str, migrations: Sequence[SchemaMigration], kit: str
) -> list[SchemaMigration]:
    """Run the migrations the database lacks, in one transaction, and return those run.

    The connection is one that waits for `sqlserver.transaction` to commit. Outcomes: each
    pending migration's statements run, and its number is recorded with the kit's name; on any
    failure, nothing stays, the schema and migration table included; LaterSchema where the
    database is ahead of the migrations.
    """
    with sqlserver.transaction(connection):
        sqlserver.run(connection, setup_statements(schema))
        todo = pending(applied(connection, schema), migrations, kit)
        for migration in todo:
            sqlserver.run(connection, list(migration.statements))
            sqlserver.execute(
                connection,
                f"INSERT INTO {quote(schema)}.{quote(TABLE)} ([number], [name], [kit])"
                " VALUES (%s, %s, %s);",
                (migration.number, migration.name, kit),
            )
    return todo
