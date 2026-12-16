"""The warehouse's export dimensions in a real database: each workspace keeps its own rows."""

from datetime import UTC, datetime
from typing import Any

from kitcore import sqlserver, sqlserver_tables

from cmkit.warehouse import history, load, plan

SCHEMA = "wh"


def _made(connection: Any) -> plan.Dimension:
    dimension, description, attributes = next(
        d for d in plan.FROM_EXPORT if d[0].table == "dim_area_path"
    )
    table = plan.export_dimension_table(dimension, description, attributes, SCHEMA)
    listing = sqlserver_tables.read(connection, SCHEMA)
    sqlserver.run(connection, sqlserver_tables.statements([table], listing))
    return dimension


def _load(connection: Any, dimension: plan.Dimension, workspace: str, paths: list[str]) -> None:
    records = [{"Name": path} for path in paths]
    current = history.of_projects(
        load.current_rows(connection, SCHEMA, dimension, "local", workspace), records
    )
    changes = history.changes(dimension, records, current)
    load.change_dimension(
        connection,
        SCHEMA,
        dimension,
        changes,
        datetime.now(UTC).replace(tzinfo=None),
        "local",
        workspace,
    )


def _current(connection: Any) -> list[tuple[Any, ...]]:
    return sqlserver.query(
        connection,
        f"SELECT [workspace], [name] FROM [{SCHEMA}].[dim_area_path] "
        "WHERE [is_current] = 1 ORDER BY [workspace], [name];",
    )


def test_two_workspaces_with_one_project_name_keep_their_own_area_paths(connection: Any) -> None:
    dimension = _made(connection)
    _load(connection, dimension, "alpha", ["Proj\\Red", "Proj\\Blue"])
    _load(connection, dimension, "bravo", ["Proj\\Green"])
    _load(connection, dimension, "alpha", ["Proj\\Red", "Proj\\Blue"])
    assert _current(connection) == [
        ("alpha", "Proj\\Blue"),
        ("alpha", "Proj\\Red"),
        ("bravo", "Proj\\Green"),
    ]


def test_a_workspace_retires_only_its_own_area_path(connection: Any) -> None:
    dimension = _made(connection)
    _load(connection, dimension, "alpha", ["Proj\\Red"])
    _load(connection, dimension, "bravo", ["Proj\\Red"])
    _load(connection, dimension, "alpha", ["Proj\\Blue"])
    assert _current(connection) == [("alpha", "Proj\\Blue"), ("bravo", "Proj\\Red")]
