import json
from pathlib import Path

from cmdbkit import model, names


def test_the_types_with_attributes_are_read_in_the_structure_s_order(tmp_path: Path) -> None:
    (tmp_path / "schema-structure.json").write_text(
        json.dumps(
            [
                {"name": "Product CMDB", "description": "A branch"},
                {"name": "Product Status", "parent": "Product CMDB", "description": "A status"},
                {
                    "name": "Product Component",
                    "parent": "Product CMDB",
                    "description": "A component",
                },
            ]
        )
    )
    (tmp_path / "schema-attributes.json").write_text(
        json.dumps(
            {
                "Product Component": {"ciNumber": {"type": 0}},
                "Product Status": {"description": {"type": 0}},
            }
        )
    )
    found = model.load(tmp_path)
    assert found.types() == ["Product Status", "Product Component"]
    assert found.description_of("Product Component") == "A component"
    assert found.known() == {"Product CMDB", "Product Status", "Product Component"}


def test_a_model_name_becomes_a_table_or_column_name() -> None:
    assert names.name_of("supportEndsOn") == "support_ends_on"
    assert names.name_of("Product Component") == "product_component"
    assert names.name_of("SS Document/Part-List") == "ss_document_part_list"
    assert names.name_of("CI  Number") == "ci_number"
    assert names.name_of("sitePOC") == "site_poc"
    assert names.quote("a]b") == "[a]]b]"
