"""The CMDB's reads of its tables, for the other modules of the CM tool, over an open connection."""

from typing import Any

import pytest

from cmdbkit import access


class Cursor:
    """A cursor that answers each statement with the rows of the first key the statement holds."""

    def __init__(self, answers: dict[str, list[tuple[Any, ...]]], sent: list[str]) -> None:
        self.answers, self.sent, self.description = answers, sent, ("column",)
        self.found: list[tuple[Any, ...]] = []

    def execute(self, text: str, values: tuple[Any, ...] = ()) -> None:
        self.sent.append(text)
        self.found = next((rows for key, rows in self.answers.items() if key in text), [])

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self.found

    def nextset(self) -> bool:
        return False


class Connection:
    """A connection whose cursors answer from the same rows, and keep each statement sent."""

    def __init__(self, answers: dict[str, list[tuple[Any, ...]]]) -> None:
        self.answers: dict[str, list[tuple[Any, ...]]] = answers
        self.sent: list[str] = []

    def cursor(self) -> Cursor:
        return Cursor(self.answers, self.sent)


def test_tables_is_the_listing_of_the_cm_schema() -> None:
    connection = Connection(
        {
            "FROM sys.schemas ORDER BY": [("cm",)],
            "JOIN sys.types": [("version", "name", "nvarchar", 900, 0, 0, False)],
            "sys.foreign_key_columns": [("version", "of_system_id", "system")],
        }
    )
    listing = access.tables(connection)
    assert listing.tables["version"].columns["name"] == ("nvarchar(450)", False)
    assert listing.tables["version"].references == {"of_system_id": "system"}


def test_names_are_a_table_s_names_by_id() -> None:
    connection = Connection({"FROM [cm].[system]": [(1, "PLN"), (2, "EXPC")]})
    assert access.names(connection, "system") == {1: "PLN", 2: "EXPC"}
    assert connection.sent == ["SELECT [id], [name] FROM [cm].[system]"]


def test_rows_are_the_columns_asked_of_each_row_by_column() -> None:
    connection = Connection({"FROM [cm].[baseline__documents]": [(4, 1, 9), (4, 2, 8)]})
    found = access.rows(connection, "baseline__documents", ["source_id", "position", "target_id"])
    assert found == [
        {"source_id": 4, "position": 1, "target_id": 9},
        {"source_id": 4, "position": 2, "target_id": 8},
    ]
    assert connection.sent == [
        "SELECT [source_id], [position], [target_id] FROM [cm].[baseline__documents]"
    ]


def test_baselines_are_each_baseline_its_lists_in_order_and_each_version() -> None:
    connection = Connection(
        {
            "FROM [cm].[baseline] b": [
                ("PLN 5.0.4 FBL", "PLN", "Approved", "PLN 5.0.4", None, "CCB-12")
            ],
            "[baseline__component_instances]": [("PLN 5.0.4 FBL", "Route Builder 2.1")],
            "[baseline__documents]": [("PLN 5.0.4 FBL", "PLN 5.0.4 SVD")],
            "FROM [cm].[version] v": [("PLN 5.0.4", "PLN", "5.0.4")],
        }
    )
    found = access.baselines(connection)
    assert found.baselines == (
        access.BaselineRow("PLN 5.0.4 FBL", "PLN", "Approved", "PLN 5.0.4", None, "CCB-12"),
    )
    assert found.components == (access.Link("PLN 5.0.4 FBL", "Route Builder 2.1"),)
    assert found.documents == (access.Link("PLN 5.0.4 FBL", "PLN 5.0.4 SVD"),)
    assert found.versions == (access.VersionRow("PLN 5.0.4", "PLN", "5.0.4"),)


@pytest.mark.parametrize("table", ["system; DROP TABLE x", "System", "", "dbo.system"])
def test_a_table_name_not_of_the_cmdb_s_form_is_refused_before_any_sql(table: str) -> None:
    connection = Connection({})
    with pytest.raises(access.Refused, match="is not the name of a CMDB table"):
        access.names(connection, table)
    with pytest.raises(access.Refused, match="is not the name of a CMDB table"):
        access.rows(connection, table, ["id"])
    assert connection.sent == []


def test_a_column_name_not_of_the_cmdb_s_form_is_refused_before_any_sql() -> None:
    connection = Connection({})
    with pytest.raises(access.Refused, match=r"\[name\] is not the name of a CMDB column"):
        access.rows(connection, "system", ["id", "[name]"])
    assert connection.sent == []


def test_rows_with_no_column_asked_are_refused() -> None:
    with pytest.raises(access.Refused, match="rows of system asks for no column"):
        access.rows(Connection({}), "system", [])
