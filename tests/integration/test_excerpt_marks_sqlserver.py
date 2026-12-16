"""The excerpt marks' SQL Server adapter, held to the same contract as the fake."""

import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from contracts import excerpt_marks as contract
from kitcore import schema_migrations, sqlserver
from kitcore.sqlserver import Place

from cmkit.database import schema
from cmkit.database.excerpt_marks import ExcerptMarks, SqlServerExcerptMarks
from cmkit.database.unit import SqlServerUnitOfWork


@pytest.fixture
def unit(place: Place, database: str) -> Iterator[SqlServerUnitOfWork]:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as connection:
        schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)

    def opener() -> Any:
        return sqlserver.connect(place, database, os.environ, autocommit=False)

    with SqlServerUnitOfWork(opener) as opened:
        yield opened


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_sql_server_keeps_the_contract(
    unit: SqlServerUnitOfWork, check: Callable[[ExcerptMarks], None]
) -> None:
    check(SqlServerExcerptMarks(unit.connection))
