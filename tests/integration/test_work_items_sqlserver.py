"""The work item facts' SQL Server adapter, held to the same contract as the fake."""

import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from contracts import work_items as contract
from kitcore import schema_migrations, sqlserver
from kitcore.sqlserver import Place

from cmkit.database import schema
from cmkit.database.unit import SqlServerUnitOfWork
from cmkit.database.work_items import WorkItems
from cmkit.database.work_items_sqlserver import SqlServerWorkItems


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
    unit: SqlServerUnitOfWork, check: Callable[[WorkItems], None]
) -> None:
    check(SqlServerWorkItems(unit.connection, "https://ado.example/defaultcollection"))


def test_one_collection_s_facts_never_answer_for_another(unit: SqlServerUnitOfWork) -> None:
    from cmkit.database.work_items import Revision

    one = SqlServerWorkItems(unit.connection, "https://ado.example/one")
    two = SqlServerWorkItems(unit.connection, "https://ado.example/two")
    one.add([Revision(7, 1, "Bug")], [])
    assert [r.id for r in one.latest()] == [7]
    assert two.latest() == []
