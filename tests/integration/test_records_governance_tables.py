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
    "declared_problem",
    "document_checksum",
    "excerpt_mark",
    "finding",
    "problem_declaration",
    "receipt",
    "receipt_item",
    "release_decision",
    "transfer",
    "transfer_item",
]
DECISIONS = {
    "acceptance",
    "closed_release",
    "commit_acceptance",
    "control_change",
    "document_checksum",
    "excerpt_mark",
    "finding",
    "problem_declaration",
    "receipt",
    "receipt_item",
    "release_decision",
    "transfer",
    "transfer_item",
}


@pytest.fixture
def records(place: Place, database: str) -> Any:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as connection:
        schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)
        yield connection


def test_the_migrations_make_the_decision_tables(records: Any) -> None:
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


def test_a_release_decision_of_an_unknown_kind_is_refused(records: Any) -> None:
    with pytest.raises(sqlserver.Refusal), sqlserver.transaction(records):
        sqlserver.execute(
            records,
            "INSERT INTO [records].[release_decision] ([repository], [tag], [kind])"
            " VALUES (%s, %s, %s);",
            ("app", "v1.0", "a guess"),
        )


def test_two_repositories_may_decide_the_same_tag(records: Any) -> None:
    for repository in ("app", "other"):
        sqlserver.execute(
            records,
            "INSERT INTO [records].[release_decision] ([repository], [tag], [kind])"
            " VALUES (%s, %s, %s);",
            (repository, "v1.0", "promotion"),
        )
    held = sqlserver.query(records, "SELECT COUNT(*) FROM [records].[release_decision];")
    assert held[0][0] == 2


def test_a_transfer_in_an_unknown_state_is_refused(records: Any) -> None:
    with pytest.raises(sqlserver.Refusal), sqlserver.transaction(records):
        sqlserver.execute(
            records,
            "INSERT INTO [records].[transfer] ([reference], [state]) VALUES (%s, %s);",
            ("unclass-1", "lost"),
        )


def test_an_item_not_listed_keeps_an_empty_hash_empty(records: Any) -> None:
    sqlserver.execute(
        records,
        "INSERT INTO [records].[transfer_item] ([reference], [path], [sha256], [result])"
        " VALUES (%s, %s, %s, %s);",
        ("unclass-1", "extra.bin", "", "not listed"),
    )
    held = sqlserver.query(records, "SELECT [sha256] FROM [records].[transfer_item];")
    assert held == [("",)]
