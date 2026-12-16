"""The facts schema and the work item facts, made by migration 7, against a real SQL Server."""

import os
from typing import Any

import pytest
from kitcore import schema_migrations, sqlserver
from kitcore.sqlserver import Place

from cmkit.database import schema
from cmkit.database.types import RECORD_TYPES

FACTS = [
    "closed_commit",
    "commit",
    "commit_file",
    "commit_scan",
    "iteration",
    "load_run",
    "managed_repository",
    "pull_request",
    "pull_request_commit",
    "pull_request_vote",
    "pull_request_work_item",
    "tag",
    "tag_commit",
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


def test_the_migrations_make_the_facts(facts: Any) -> None:
    rows = sqlserver.query(
        facts,
        "SELECT t.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id"
        " WHERE s.name = 'facts' ORDER BY t.name;",
    )
    made = [r[0] for r in rows]
    assert set(FACTS) <= set(made)
    remaining = {
        t.name
        for t in RECORD_TYPES
        if t.kind == "fact" and t.loader not in {"work-items", "code", "files", "tags"}
    }
    assert remaining <= set(made)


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
