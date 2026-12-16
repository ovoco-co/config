"""A CMDB amend against a real database: the load, then the removals, in one transaction."""

import os
from typing import Any

import pytest
from kitcore import sqlserver
from kitcore.sqlserver import Place

pytest.importorskip("cmdbkit")
from cmdbkit import model, start  # noqa: E402
from cmdbkit.records import changes, held, load  # noqa: E402
from cmdbkit.records.rows import Rows  # noqa: E402
from cmdbkit.sets import remove  # noqa: E402
from cmdbkit.tables import compare, listing, plan  # noqa: E402

# the model the installed package ships, as a user's install finds it
UAF = start.kit_places()[0] / "schema" / "uaf"
TABLE = "data_item_description"


@pytest.fixture
def made(place: Place, database: str) -> tuple[model.Model, plan.Plan]:
    """Make the UAF model's tables in the test's database."""
    found_model = model.load(UAF)
    found_plan = plan.plan(found_model)
    with sqlserver.connect(place, database, os.environ) as connection:
        sqlserver.run(
            connection, compare.lacking(found_plan, listing.read(connection, plan.SCHEMA))
        )
    return found_model, found_plan


def _amend(
    connection: Any,
    found_model: model.Model,
    found_plan: plan.Plan,
    named: dict[str, dict[str, Any]],
) -> changes.Changes:
    """Bring the table to the named rows as cm cmdb sets amend does, and return the changes."""
    have = held.read(connection, found_plan)
    columns = held.columns_of(next(t for t in found_plan.tables if t.name == TABLE))
    wanted = Rows(
        rows={t: {} for t in have.rows.rows},
        targets=have.rows.targets,
        sources=have.rows.sources,
    )
    wanted.rows[TABLE] = {n: {c: row.get(c) for c in columns} for n, row in named.items()}
    found = changes.changes(wanted, have.rows, plan.identities(found_plan))
    removal = remove.statements(found_model, found_plan, have, found.unrecorded)
    with sqlserver.transaction(connection):
        load.apply(connection, found_model, wanted, have, found)
        for text, values in removal:
            sqlserver.execute(connection, text, values)
    return found


def _held(connection: Any) -> list[tuple[Any, ...]]:
    return sqlserver.query(
        connection,
        f"SELECT [id], [name], [did_number], [revision] FROM [cm].[{TABLE}] ORDER BY [id];",
    )


def test_a_rename_that_keeps_the_identity_keeps_the_row(
    place: Place, database: str, made: tuple[model.Model, plan.Plan]
) -> None:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as connection:
        _amend(connection, *made, {"DI-1 B": {"did_number": "DI-1", "revision": "B"}})
        [(first_id, _, _, _)] = _held(connection)
        found = _amend(connection, *made, {"DID-1 rev B": {"did_number": "DI-1", "revision": "B"}})
        assert found.renamed == {TABLE: {"DID-1 rev B": "DI-1 B"}}
        assert _held(connection) == [(first_id, "DID-1 rev B", "DI-1", "B")]


def test_a_rename_in_other_capitals_keeps_the_row(
    place: Place, database: str, made: tuple[model.Model, plan.Plan]
) -> None:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as connection:
        _amend(connection, *made, {"web1": {"did_number": "DI-1", "revision": "A"}})
        _amend(connection, *made, {"Web1": {"did_number": "DI-1", "revision": "A"}})
        assert [row[1] for row in _held(connection)] == ["Web1"]


def test_a_new_identity_adds_one_row_and_removes_the_other(
    place: Place, database: str, made: tuple[model.Model, plan.Plan]
) -> None:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as connection:
        _amend(connection, *made, {"Old": {"did_number": "DI-1", "revision": "A"}})
        _amend(connection, *made, {"New": {"did_number": "DI-2", "revision": "A"}})
        assert [row[1:] for row in _held(connection)] == [("New", "DI-2", "A")]
