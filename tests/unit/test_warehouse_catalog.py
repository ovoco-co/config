from typing import Any

from cmkit.warehouse import catalog
from tests.unit.warehouse_catalog import catalog_rows as rows


def test_a_tables_columns_come_in_their_order_with_their_nullability() -> None:
    system = catalog.listing_of(rows()).tables["system"]
    assert [(name, nullable) for name, (_, nullable) in system.columns.items()][:7] == [
        ("id", False),
        ("name", False),
        ("description", True),
        ("purpose", True),
        ("product_type", True),
        ("technology", True),
        ("status_id", True),
    ]


def test_a_columns_type_is_written_as_the_plan_writes_it() -> None:
    system = catalog.listing_of(rows()).tables["system"].columns
    assert system["name"][0] == "nvarchar(255)"
    assert system["description"][0] == "nvarchar(max)"
    assert system["developed_by_id"][0] == "int"
    assert system["support_ends_on"][0] == "date"
    assert system["created_at"][0] == "datetime2"


def test_a_bit_column_is_written_bit() -> None:
    flag = {**rows(), "columns": [["site", "is_active", "bit", 1, 1, 0, True]]}
    assert catalog.listing_of(flag).tables["site"].columns["is_active"] == ("bit", True)


def test_a_foreign_key_comes_with_its_column_and_the_table_it_names() -> None:
    tables = catalog.listing_of(rows()).tables
    assert tables["system"].references["developed_by_id"] == "actual_organization"
    assert tables["system__companion_products"].references == {
        "source_id": "system",
        "target_id": "system",
    }
    assert "description" not in tables["system"].references


def test_a_tables_index_key_and_check_names_are_listed() -> None:
    checked = {**rows(), "checks": [["dim_site", "ck_dim_site__row_status"]]}
    tables = catalog.listing_of(checked).tables
    assert tables["system"].indexes == {
        "ux_system__name",
        "ix_system__status",
        "ix_system__criticality",
        "ix_system__developed_by",
    }
    assert tables["system"].keys == {
        "fk_system__status",
        "fk_system__criticality",
        "fk_system__developed_by",
    }
    assert tables["dim_site"].checks == {"ck_dim_site__row_status"}


def test_a_tables_and_its_columns_descriptions_come_from_ms_description() -> None:
    system = catalog.listing_of(rows()).tables["system"]
    assert system.description == "The system table."
    assert system.column_descriptions["name"] == "The name column of system."


def test_a_table_with_no_description_has_none() -> None:
    bare = {**rows(), "descriptions": []}
    system = catalog.listing_of(bare).tables["system"]
    assert system.description is None
    assert system.column_descriptions == {}


def test_a_schema_with_no_tables_gives_an_empty_listing_that_names_the_schemas() -> None:
    empty: dict[str, list[list[Any]]] = {name: [] for name in catalog.QUERIES}
    empty["schemas"] = [["dbo"], ["cm"]]
    found = catalog.listing_of(empty)
    assert found.tables == {}
    assert found.schemas == {"dbo", "cm"}


def test_a_varchar_columns_length_is_its_bytes_and_only_a_wide_columns_length_is_halved() -> None:
    assert [catalog.type_of(n, 50) for n in ("varchar", "char", "nvarchar", "nchar")] == [
        "varchar(50)",
        "char(50)",
        "nvarchar(25)",
        "nchar(25)",
    ]


def test_a_decimal_is_written_with_its_precision_and_scale_as_the_plan_writes_it() -> None:
    assert catalog.type_of("decimal", 5, 9, 2) == "decimal(9,2)"
    assert catalog.type_of("numeric", 9, 18, 0) == "numeric(18,0)"
    assert catalog.type_of("int", 4, 10, 0) == "int"
