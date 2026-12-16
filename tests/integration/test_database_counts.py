"""cm database status --counts: each table's rows, the workspace's where the table has one."""

import os
from collections.abc import Iterator
from typing import Any

import pytest
from kitcore import schema_migrations, sqlserver
from kitcore.sqlserver import Place

from cmkit.database import counts, schema
from cmkit.database.fact_rows import SqlServerFactRows


@pytest.fixture
def connection(place: Place, database: str) -> Iterator[Any]:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as opened:
        schema_migrations.apply(opened, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)
    with sqlserver.connect(place, database, os.environ, autocommit=False) as opened:
        yield opened
        opened.rollback()


def test_a_workspace_counts_its_own_rows(connection: Any) -> None:
    SqlServerFactRows(connection, "app").add("account", [{"unique_name": "corp/a"}])
    SqlServerFactRows(connection, "other").add("account", [{"unique_name": "corp/b"}])
    found = counts.counts(connection, "app")
    assert found["facts.account"] == 1
    assert found["facts.install"] == 0
    assert "records.schema_migration" not in found
    assert not any(name.startswith("records_history.") for name in found)
