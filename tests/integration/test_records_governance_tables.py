"""Governance's tables in the records schema, made by migration 2, against a real SQL Server."""

import os
from typing import Any

import pytest
from kitcore import schema_migrations, sqlserver
from kitcore.sqlserver import Place

from cmkit.database import schema

TABLES = [
    "acceptance",
    "closed_release",
    "commit_acceptance",
    "commit_flag",
    "control_change",
    "finding",
]
DECISIONS = {"acceptance", "closed_release", "commit_acceptance", "control_change", "finding"}


@pytest.fixture
def records(place: Place, database: str) -> Any:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as connection:
        schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)
        yield connection


def test_migration_2_makes_governance_s_tables(records: Any) -> None:
    rows = sqlserver.query(
        records,
        "SELECT t.name, t.temporal_type FROM sys.tables t JOIN sys.schemas s"
        " ON s.schema_id = t.schema_id WHERE s.name = 'records' AND t.name <> 'schema_migration'"
        " ORDER BY t.name;",
    )
    assert [r[0] for r in rows] == TABLES
    # 2 is a system-versioned temporal table; 0 is an ordinary one
    assert {r[0] for r in rows if r[1] == 2} == DECISIONS


def test_a_changed_decision_keeps_its_earlier_version(records: Any) -> None:
    with sqlserver.transaction(records):
        sqlserver.execute(
            records,
            "INSERT INTO [records].[control_change] ([repository], [branch], [controlled_from],"
            " [decided_by], [reason]) VALUES (%s, %s, %s, %s, %s);",
            ("app", "develop", "2026-12-01", "Lead", "first"),
        )
    with sqlserver.transaction(records):
        sqlserver.execute(
            records,
            "UPDATE [records].[control_change] SET [controlled_from] = %s, [reason] = %s"
            " WHERE [repository] = %s AND [branch] = %s;",
            ("2026-12-15", "moved", "app", "develop"),
        )
    held = sqlserver.query(records, "SELECT [reason] FROM [records].[control_change];")
    earlier = sqlserver.query(records, "SELECT [reason] FROM [records_history].[control_change];")
    assert held == [("moved",)]
    assert earlier == [("first",)]


def test_a_day_that_is_not_a_date_is_refused(records: Any) -> None:
    with pytest.raises(sqlserver.Refusal), sqlserver.transaction(records):
        sqlserver.run(
            records,
            [
                "INSERT INTO [records].[control_change] ([repository], [branch],"
                " [controlled_from]) VALUES (N'app', N'main', N'not a day');"
            ],
        )


def test_a_decision_s_key_is_unique(records: Any) -> None:
    insert = (
        "INSERT INTO [records].[closed_release] ([repository], [branch], [tag], [commit_id])"
        " VALUES (N'app', N'main', N'v1', N'abc');"
    )
    with sqlserver.transaction(records):
        sqlserver.run(records, [insert])
    with pytest.raises(sqlserver.Refusal), sqlserver.transaction(records):
        sqlserver.run(records, [insert])
