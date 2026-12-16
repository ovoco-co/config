"""The acceptances' SQL Server adapter, held to the same contract as the fake."""

import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from contracts import acceptances as contract
from kitcore import schema_migrations, sqlserver
from kitcore.sqlserver import Place

from cmkit.database import schema
from cmkit.database.acceptances import Acceptances, SqlServerAcceptances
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
    unit: SqlServerUnitOfWork, check: Callable[[Acceptances], None]
) -> None:
    check(SqlServerAcceptances(unit.connection))


def test_an_acceptance_left_uncommitted_is_gone(place: Place, database: str) -> None:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as connection:
        schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)

    def opener() -> Any:
        return sqlserver.connect(place, database, os.environ, autocommit=False)

    with SqlServerUnitOfWork(opener) as first:
        SqlServerAcceptances(first.connection).add(contract._proposed())
    with SqlServerUnitOfWork(opener) as second:
        assert SqlServerAcceptances(second.connection).get("app", "develop", "A-1") is None
    with SqlServerUnitOfWork(opener) as third:
        SqlServerAcceptances(third.connection).add(contract._proposed())
        third.commit()
    with SqlServerUnitOfWork(opener) as fourth:
        assert SqlServerAcceptances(fourth.connection).get("app", "develop", "A-1") is not None
