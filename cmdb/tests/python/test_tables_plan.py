import json
from pathlib import Path

import pytest

from cmdbkit import model
from cmdbkit.tables import plan

ROOT = Path(__file__).resolve().parents[2]

ATTRIBUTES = {
    "Product Status": {"description": {"type": 0, "description": "What it says"}},
    "Product Component": {
        "ciNumber": {"type": 0, "unique": True, "required": True},
        "ciStatus": {"type": 1, "referenceType": "Product Status", "required": True},
        "parentComponent": {"type": 1, "referenceType": "Product Component", "required": True},
        "lineCount": {"type": 0, "defaultTypeId": 1},
        "isShared": {"type": 0, "defaultTypeId": 2},
        "retiredDate": {"type": 0, "defaultTypeId": 4},
        "dependsOn": {"type": 1, "referenceType": "Product Component", "max": -1},
    },
    "Component Instance": {
        "component": {"type": 1, "referenceType": "Product Component", "identity": 1},
        "buildNumber": {"type": 0, "identity": 2},
    },
    "SS Document": {
        "describes": {
            "type": 1,
            "referenceType": ["Product Component", "Product Status"],
            "max": -1,
        },
    },
}


def small(tmp_path: Path, extra: dict | None = None) -> model.Model:
    attributes = {**ATTRIBUTES, **(extra or {})}
    (tmp_path / "schema-structure.json").write_text(
        json.dumps([{"name": name, "description": f"{name} records"} for name in attributes])
    )
    (tmp_path / "schema-attributes.json").write_text(json.dumps(attributes))
    return model.load(tmp_path)


def columns(table: plan.Table) -> dict[str, tuple[str, bool]]:
    return {c.name: (c.sql_type, c.nullable) for c in table.columns}


def test_each_attribute_s_kind_is_read() -> None:
    assert plan.kind_of({"type": 0}) == "text"
    assert plan.kind_of({"type": 0, "defaultTypeId": 1}) == "number"
    assert plan.kind_of({"type": 0, "defaultTypeId": 2}) == "flag"
    assert plan.kind_of({"type": 0, "defaultTypeId": 4}) == "date"
    assert plan.kind_of({"type": 1, "referenceType": "X"}) == "reference"
    assert plan.kind_of({"type": 1, "referenceType": "X", "max": -1}) == "references"
    assert plan.kind_of({"type": 7}) is None


def test_a_type_s_table_has_its_key_name_values_references_and_times(tmp_path: Path) -> None:
    table = plan.table_of(small(tmp_path), "Product Component")
    assert (table.schema, table.name) == ("cm", "product_component")
    assert columns(table) == {
        "id": ("int IDENTITY(1,1)", False),
        "name": ("nvarchar(255)", False),
        "ci_number": ("nvarchar(255)", False),
        "ci_status_id": ("int", False),
        "parent_component_id": ("int", True),
        "line_count": ("int", True),
        "is_shared": ("bit", True),
        "retired_date": ("date", True),
        "created_at": ("datetime2", False),
        "updated_at": ("datetime2", False),
    }
    assert table.description == "Product Component records"


def test_a_text_column_an_index_covers_is_bounded_and_others_are_not(tmp_path: Path) -> None:
    table = plan.table_of(small(tmp_path), "Product Status")
    assert columns(table)["description"] == ("nvarchar(max)", True)
    assert columns(table)["name"] == ("nvarchar(255)", False)


def test_the_name_is_unique_and_a_wider_identity_has_its_own_index(tmp_path: Path) -> None:
    status = plan.table_of(small(tmp_path), "Product Status")
    assert [(i.name, i.columns) for i in status.indexes if i.unique] == [
        ("ux_product_status__name", ("name",))
    ]
    instance = plan.table_of(small(tmp_path), "Component Instance")
    unique = {i.name: i.columns for i in instance.indexes if i.unique}
    assert unique["ux_component_instance__identity"] == ("component_id", "build_number")
    assert unique["ux_component_instance__name"] == ("name",)
    assert columns(instance)["build_number"] == ("nvarchar(255)", True)


def test_a_unique_attribute_has_an_index_filtered_to_rows_where_it_is_stated(
    tmp_path: Path,
) -> None:
    found = small(tmp_path, {"Part": {"serial": {"type": 0, "unique": True}}})
    part = plan.table_of(found, "Part")
    index = next(i for i in part.indexes if i.name == "ux_part__serial")
    assert index.unique and index.where == "[serial] IS NOT NULL"
    component = plan.table_of(found, "Product Component")
    required = next(i for i in component.indexes if i.name == "ux_product_component__ci_number")
    assert required.unique and required.where is None


def test_a_reference_has_a_foreign_key_to_its_target_s_id_and_an_index(tmp_path: Path) -> None:
    table = plan.table_of(small(tmp_path), "Product Component")
    keys = {k.name: (k.column, k.target) for k in table.keys}
    assert keys["fk_product_component__ci_status"] == ("ci_status_id", "product_status")
    assert keys["fk_product_component__parent_component"] == (
        "parent_component_id",
        "product_component",
    )
    assert ("ix_product_component__ci_status", ("ci_status_id",)) in [
        (i.name, i.columns) for i in table.indexes if not i.unique
    ]


def test_a_many_valued_reference_is_a_link_table(tmp_path: Path) -> None:
    [link] = plan.links_of(small(tmp_path), "Product Component")
    assert (link.schema, link.name) == ("cm", "product_component__depends_on")
    assert columns(link) == {
        "source_id": ("int", False),
        "target_id": ("int", False),
        "position": ("int", False),
    }
    assert link.primary_key == ("pk_product_component__depends_on", ("source_id", "target_id"))
    assert {(k.column, k.target) for k in link.keys} == {
        ("source_id", "product_component"),
        ("target_id", "product_component"),
    }


def test_a_reference_to_several_types_has_a_column_per_type_and_a_check(tmp_path: Path) -> None:
    [link] = plan.links_of(small(tmp_path), "SS Document")
    assert columns(link) == {
        "id": ("int IDENTITY(1,1)", False),
        "source_id": ("int", False),
        "product_component_id": ("int", True),
        "product_status_id": ("int", True),
        "position": ("int", False),
    }
    assert link.primary_key == ("pk_ss_document__describes", ("id",))
    assert link.checks[0][0] == "ck_ss_document__describes__one_target"
    unique = next(i for i in link.indexes if i.unique)
    assert unique.columns == ("source_id", "product_component_id", "product_status_id")


@pytest.mark.parametrize(
    ("extra", "named"),
    [
        ({"Odd": {"size": {"type": 0, "defaultTypeId": 9}}}, "Odd.size"),
        ({"Odd": {"owner": {"type": 1, "referenceType": "Person"}}}, "Odd.owner"),
    ],
)
def test_an_attribute_that_does_not_map_is_named_and_the_plan_is_not_ready(
    tmp_path: Path, extra: dict, named: str
) -> None:
    found = plan.plan(small(tmp_path, extra))
    assert found.ready is False
    assert any(line.startswith(named) for line in found.unmapped)


def test_the_plan_of_the_build_s_model_maps_every_attribute() -> None:
    found = plan.plan(model.load(ROOT / "schema" / "uaf"))
    assert found.unmapped == []
    assert len([t for t in found.tables if t.kind == "type"]) == 263
    assert len([t for t in found.tables if t.kind == "link"]) == 40


def test_no_two_names_the_schema_keeps_repeat_in_the_build_s_plan() -> None:
    found = plan.plan(model.load(ROOT / "schema" / "uaf"))
    scoped = [t.primary_key[0] for t in found.tables]
    scoped += [k.name for t in found.tables for k in t.keys]
    scoped += [c[0] for t in found.tables for c in t.checks]
    scoped += [f"df_{t.name}__{c.name}" for t in found.tables for c in t.columns if c.default]
    scoped += [t.name for t in found.tables]
    assert len(scoped) == len(set(scoped))


EITHER = {
    "Installed": {
        "kind": {
            "type": 1,
            "referenceType": ["Product Status", "Product Component"],
            "description": "What it is a copy of",
        }
    }
}


def test_a_reference_to_one_of_several_types_has_a_key_column_per_type(tmp_path: Path) -> None:
    found = small(tmp_path, EITHER)
    table = plan.table_of(found, "Installed")
    assert plan.either_of("kind", EITHER["Installed"]["kind"]) == {
        "kind_product_status_id": "Product Status",
        "kind_product_component_id": "Product Component",
    }
    assert columns(table)["kind_product_status_id"] == ("int", True)
    assert columns(table)["kind_product_component_id"] == ("int", True)
    assert [(k.column, k.target) for k in table.keys] == [
        ("kind_product_status_id", "product_status"),
        ("kind_product_component_id", "product_component"),
    ]
    assert table.checks == (
        (
            "ck_installed__kind",
            "IIF([kind_product_status_id] IS NULL, 0, 1)"
            " + IIF([kind_product_component_id] IS NULL, 0, 1) <= 1",
        ),
    )
    assert plan.unmapped_in(found, "Installed") == []


def test_an_identity_with_a_reference_to_several_types_indexes_each_of_its_columns(
    tmp_path: Path,
) -> None:
    either = {
        "Installed": {
            "kind": {
                "type": 1,
                "referenceType": ["Product Status", "Product Component"],
                "identity": 1,
            },
            "copy": {"type": 0, "identity": 2},
        }
    }
    table = plan.table_of(small(tmp_path, either), "Installed")
    identity = next(i for i in table.indexes if i.name == "ux_installed__identity")
    assert identity.columns == ("kind_product_status_id", "kind_product_component_id", "copy")


def test_a_value_names_its_type_before_a_colon_only_where_the_type_is_listed() -> None:
    listed = ["Actual Location", "Actual Organization"]
    assert plan.typed_of("Actual Location: Field Support East", listed) == (
        "Actual Location",
        "Field Support East",
    )
    assert plan.typed_of("Field Support East", listed) == (None, "Field Support East")
    assert plan.typed_of("Note: a name with a colon", listed) == (None, "Note: a name with a colon")
