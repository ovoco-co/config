from pathlib import Path

from cmdbkit.schema import check

ROOT = Path(__file__).resolve().parents[2]
STRUCTURE = (
    '[{"name": "Lists"}, {"name": "Site", "parent": "Lists"}, {"name": "Level", "parent": "Lists"}]'
)
GOOD = '{"Site": {"level": {"type": 1, "referenceType": "Level", "description": "Its level."}}}'


def faults(structure: str, attributes: str) -> list[check.Fault]:
    return check.faults_of(check.parsed(structure), check.parsed(attributes))


def test_a_schema_with_no_fault_gives_none() -> None:
    assert faults(STRUCTURE, GOOD) == []


def test_the_kit_s_own_schema_has_no_fault() -> None:
    assert check.faults_in(ROOT / "schema" / "uaf") == []


def test_a_reference_to_a_type_the_structure_does_not_declare_is_a_fault() -> None:
    attributes = GOOD.replace('"Level"', '"Grade"')
    assert faults(STRUCTURE, attributes) == [
        check.Fault("Site", "level", "names Grade, which the structure does not declare")
    ]


def test_an_attribute_with_no_description_is_a_fault() -> None:
    attributes = '{"Site": {"code": {"type": 0}}}'
    assert faults(STRUCTURE, attributes) == [check.Fault("Site", "code", "has no description")]


def test_an_attribute_of_a_kind_the_kit_does_not_know_is_a_fault() -> None:
    attributes = '{"Site": {"code": {"type": 0, "defaultTypeId": 9, "description": "x"}}}'
    assert faults(STRUCTURE, attributes) == [
        check.Fault("Site", "code", "is of a kind the kit does not know")
    ]


def test_a_type_whose_parent_is_not_declared_is_a_fault() -> None:
    structure = STRUCTURE.replace(
        '"parent": "Lists"}, {"name": "Level"', '"parent": "Lists"}, {"name": "Level", "x": 1'
    )
    structure = structure.replace(
        '{"name": "Site", "parent": "Lists"}', '{"name": "Site", "parent": "Places"}'
    )
    assert faults(structure, GOOD) == [
        check.Fault("Site", "", "has parent Places, which the structure does not declare")
    ]


def test_a_name_declared_twice_is_a_fault() -> None:
    structure = STRUCTURE[:-1] + ', {"name": "Site", "parent": "Lists"}]'
    attributes = (
        '{"Site": {"level": {"type": 1, "referenceType": "Level", "description": "a"},'
        ' "level": {"type": 0, "description": "b"}}}'
    )
    assert faults(structure, attributes) == [
        check.Fault("Site", "", "is declared twice in the structure"),
        check.Fault("Site", "level", "is declared twice"),
    ]


def test_attributes_for_a_type_the_structure_does_not_declare_is_a_fault() -> None:
    attributes = GOOD[:-1] + ', "Pier": {}}'
    assert faults(STRUCTURE, attributes) == [
        check.Fault("Pier", "", "has attributes, and the structure does not declare it")
    ]


AGREE_STRUCTURE = '[{"name": "Deal"}, {"name": "Order"}, {"name": "Item"}]'


def agree(order: str, item_order: str) -> list[check.Fault]:
    return faults(
        AGREE_STRUCTURE,
        '{"Deal": {"note": {"type": 0, "description": "A note."}},'
        f' "Order": {{{order}}},'
        ' "Item": {"deal": {"type": 1, "referenceType": "Deal", "description": "Its deal."},'
        ' "note": {"type": 0, "description": "A note."},'
        ' "order": {"type": 1, "referenceType": "Order",'
        f' "description": "Its order."{item_order}}}}}}}',
    )


ORDER_DEAL = '"deal": {"type": 1, "referenceType": "Deal", "description": "Its deal."}'


def test_an_agrees_on_naming_a_reference_both_types_have_to_one_type_is_no_fault() -> None:
    assert agree(ORDER_DEAL, ', "agreesOn": ["deal"]') == []


def test_an_agrees_on_that_is_not_a_list_of_names_is_a_fault() -> None:
    assert agree(ORDER_DEAL, ', "agreesOn": "deal"') == [
        check.Fault("Item", "order", "agreesOn is not a list of attribute names")
    ]


def test_an_agrees_on_naming_an_attribute_that_is_not_a_reference_on_both_is_a_fault() -> None:
    assert agree(ORDER_DEAL, ', "agreesOn": ["note", "missing"]') == [
        check.Fault("Item", "order", "agreesOn names note, which is not a single reference here"),
        check.Fault(
            "Item", "order", "agreesOn names missing, which is not a single reference here"
        ),
    ]
    assert agree('"deal": {"type": 0, "description": "Its deal."}', ', "agreesOn": ["deal"]') == [
        check.Fault("Item", "order", "agreesOn names deal, which Order does not name a Deal by")
    ]
