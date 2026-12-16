"""The facts schema and the work item facts, made by migration 7, against a real SQL Server."""

import os
from typing import Any

import pytest
from kitcore import schema_migrations, sqlserver
from kitcore.sqlserver import Place

from cmkit.database import schema

FACTS = [
    "iteration",
    "load_run",
    "work_item",
    "work_item_field",
    "work_item_release",
    "work_item_state",
    "work_item_state_category",
]


@pytest.fixture
def facts(place: Place, database: str) -> Any:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as connection:
        schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)
        yield connection


def test_migration_7_makes_the_work_item_facts(facts: Any) -> None:
    rows = sqlserver.query(
        facts,
        "SELECT t.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id"
        " WHERE s.name = 'facts' ORDER BY t.name;",
    )
    assert [r[0] for r in rows] == FACTS


def test_two_collections_may_hold_the_same_work_item(facts: Any) -> None:
    for collection in ("https://ado/one", "https://ado/two"):
        sqlserver.execute(
            facts,
            "INSERT INTO [facts].[work_item] ([collection], [id], [rev], [changed])"
            " VALUES (%s, %s, %s, %s);",
            (collection, 42, 1, "2026-12-01T10:00:00.123"),
        )
    held = sqlserver.query(facts, "SELECT COUNT(*), MAX([changed]) FROM [facts].[work_item];")
    assert held[0][0] == 2
    assert held[0][1].microsecond == 123000
