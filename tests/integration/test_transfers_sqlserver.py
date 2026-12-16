"""The transfers' and receipts' SQL Server adapters, held to the same contract as the fakes."""

import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from contracts import transfers as contract
from kitcore import schema_migrations, sqlserver
from kitcore.sqlserver import Place

from cmkit.database import schema
from cmkit.database.transfers import Receipts, SqlServerReceipts, SqlServerTransfers, Transfers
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
    unit: SqlServerUnitOfWork, check: Callable[[Transfers, Receipts], None]
) -> None:
    check(SqlServerTransfers(unit.connection), SqlServerReceipts(unit.connection))
