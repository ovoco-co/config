"""Numbered schema migrations against a real SQL Server."""

import os
from typing import Any

import pytest
from kitcore import schema_migrations, sqlserver
from kitcore.schema_migrations import SchemaMigration
from kitcore.sqlserver import Place

from cmkit.database import schema


def _open(place: Place, database: str) -> Any:
    return sqlserver.connect(place, database, os.environ, autocommit=False)


def _tables(connection: Any, owner: str) -> list[str]:
    rows = sqlserver.query(
        connection,
        "SELECT t.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id"
        " WHERE s.name = %s ORDER BY t.name;",
        (owner,),
    )
    return [str(r[0]) for r in rows]


def test_the_records_schema_is_made_once(place: Place, database: str) -> None:
    with _open(place, database) as connection:
        ran = schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)
        assert [m.number for m in ran] == [m.number for m in schema.MIGRATIONS]
        assert (
            schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT) == []
        )
        assert schema_migrations.applied(connection, schema.SCHEMA) == len(schema.MIGRATIONS)


def test_each_migration_runs_its_statements_and_is_recorded(place: Place, database: str) -> None:
    steps = [
        SchemaMigration(1, "a table", ("CREATE TABLE [trial].[a] ([x] int NOT NULL);",)),
        SchemaMigration(2, "b table", ("CREATE TABLE [trial].[b] ([y] int NOT NULL);",)),
    ]
    with _open(place, database) as connection:
        schema_migrations.apply(connection, "trial", steps[:1], "test")
        schema_migrations.apply(connection, "trial", steps, "test")
        assert _tables(connection, "trial") == ["a", "b", "schema_migration"]
        assert schema_migrations.applied(connection, "trial") == 2


def test_a_failing_migration_leaves_nothing_behind(place: Place, database: str) -> None:
    steps = [
        SchemaMigration(1, "a table", ("CREATE TABLE [trial].[a] ([x] int NOT NULL);",)),
        SchemaMigration(2, "broken", ("CREATE TABLE [trial].[a] ([x] int NOT NULL);",)),
    ]
    with _open(place, database) as connection:
        with pytest.raises(sqlserver.Refusal):
            schema_migrations.apply(connection, "trial", steps, "test")
        assert _tables(connection, "trial") == []
        assert schema_migrations.applied(connection, "trial") == 0


def test_a_database_ahead_of_the_kit_is_refused(place: Place, database: str) -> None:
    steps = [SchemaMigration(1, "one"), SchemaMigration(2, "two")]
    with _open(place, database) as connection:
        schema_migrations.apply(connection, "trial", steps, "later kit")
        with pytest.raises(schema_migrations.LaterSchema):
            schema_migrations.apply(connection, "trial", steps[:1], "earlier kit")
