from cmkit.warehouse import plan, records

OWNER = plan.Attribute("owner", "reference", "owner_id", (("owner_id", "team"),))
SITE = plan.Dimension("dim_site", "deployment_site", (OWNER,))
TEAMS = {"team": {7: "Planning Team"}}


def test_a_reference_is_the_name_of_the_row_its_key_names_and_a_null_key_is_none() -> None:
    rows = [
        {"id": 1, "name": "Site A", "owner_id": 7},
        {"id": 2, "name": "Site B", "owner_id": None},
    ]
    found = records.records_of(SITE, rows, TEAMS, {})
    assert found == [
        {"Name": "Site A", "owner": "Planning Team"},
        {"Name": "Site B", "owner": None},
    ]


COMPANIONS = plan.Attribute(
    "companion_products",
    "references",
    "product__companion_products",
    (("target_id", "product"),),
)
PRODUCT = plan.Dimension("dim_product", "product", (COMPANIONS,))
PRODUCTS = {"product": {1: "Planner", 2: "Router", 3: "Mail"}}


def test_a_list_is_the_names_it_names_in_the_order_of_their_position() -> None:
    links = {
        "product__companion_products": [
            {"source_id": 1, "target_id": 3, "position": 2},
            {"source_id": 1, "target_id": 2, "position": 1},
        ]
    }
    found = records.records_of(PRODUCT, [{"id": 1, "name": "Planner"}], PRODUCTS, links)
    assert found == [{"Name": "Planner", "companion_products": ["Router", "Mail"]}]


def test_a_list_with_a_column_per_type_takes_each_name_from_the_filled_columns_table() -> None:
    related = plan.Attribute(
        "related",
        "references",
        "product__related",
        (("product_id", "product"), ("document_id", "document")),
    )
    names = PRODUCTS | {"document": {3: "Planning Guide"}}
    links = {
        "product__related": [
            {"source_id": 1, "product_id": 2, "document_id": None, "position": 1},
            {"source_id": 1, "product_id": None, "document_id": 3, "position": 2},
        ]
    }
    dimension = plan.Dimension("dim_product", "product", (related,))
    found = records.records_of(dimension, [{"id": 1, "name": "Planner"}], names, links)
    assert found[0]["related"] == ["Router", "Planning Guide"]


def test_a_record_with_no_link_rows_has_no_list_value() -> None:
    found = records.records_of(PRODUCT, [{"id": 1, "name": "Planner"}], PRODUCTS, {})
    assert found == [{"Name": "Planner", "companion_products": None}]


def test_a_plain_attributes_value_is_its_cm_columns_value_as_held() -> None:
    from datetime import date

    kinds = (
        plan.Attribute("product_type", "text", "product_type"),
        plan.Attribute("in_production_since", "date", "in_production_since"),
    )
    dimension = plan.Dimension("dim_product", "product", kinds)
    since = date(2026, 1, 5)
    rows = [
        {"id": 1, "name": "Planner", "product_type": "Application", "in_production_since": since}
    ]
    found = records.records_of(dimension, rows, {}, {})
    assert found == [
        {"Name": "Planner", "product_type": "Application", "in_production_since": since}
    ]


OF = plan.Attribute(
    "of", "reference", "of", (("of_software_id", "software"), ("of_system_id", "system"))
)
VERSION = plan.Dimension("dim_product_version", "version", (OF,))
MADE = {"software": {4: "Planner Core"}, "system": {9: "Planner"}}


def test_a_reference_of_several_targets_is_the_name_its_filled_key_names_or_none() -> None:
    rows = [
        {"id": 1, "name": "Planner 1.0", "of_software_id": None, "of_system_id": 9},
        {"id": 2, "name": "Planner Core 1.0", "of_software_id": 4, "of_system_id": None},
        {"id": 3, "name": "Loose 1.0", "of_software_id": None, "of_system_id": None},
    ]
    assert records.records_of(VERSION, rows, MADE, {}) == [
        {"Name": "Planner 1.0", "of": "Planner"},
        {"Name": "Planner Core 1.0", "of": "Planner Core"},
        {"Name": "Loose 1.0", "of": None},
    ]
