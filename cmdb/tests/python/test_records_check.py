from pathlib import Path
from typing import Any

from cmdbkit import model
from cmdbkit.records import check, files

ROOT = Path(__file__).resolve().parents[2]
KIT_MODEL = ROOT / "schema" / "uaf"

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Status": {},
    "Site": {},
    "Part": {
        "status": {"type": 1, "referenceType": "Status", "required": True},
        "serial": {"type": 0, "unique": True},
        "count": {"type": 0, "defaultTypeId": 1},
        "shared": {"type": 0, "defaultTypeId": 2},
        "fielded": {"type": 0, "defaultTypeId": 4},
        "note": {"type": 0},
        "parent": {"type": 1, "referenceType": "Part"},
        "places": {"type": 1, "referenceType": ["Status", "Site"], "max": -1},
    },
    "Build": {
        "part": {"type": 1, "referenceType": "Part", "identity": 1, "required": True},
        "number": {"type": 0, "identity": 2, "required": True},
        "needs": {"type": 1, "referenceType": "Part", "max": -1, "required": True},
    },
}


def checked(records: dict[str, list[dict[str, Any]]]) -> list[tuple[str, str, str]]:
    found_model = model.Model(Path("."), [{"name": n} for n in ATTRIBUTES], ATTRIBUTES)
    base: dict[str, list[dict[str, Any]]] = {
        "Status": [{"Name": "Active"}, {"Name": "Shared"}],
        "Site": [{"Name": "Shared"}],
        "Part": [{"Name": "P1", "status": "Active"}],
        "Build": [{"Name": "B1", "part": "P1", "number": "1", "needs": ["P1"]}],
    }
    found = files.Found({**base, **records})
    return [(f.type, f.name, f.rule) for f in check.findings(found_model, found)]


def test_a_record_with_no_name_is_no_name_and_two_with_one_name_are_same_name() -> None:
    assert checked({"Site": [{"Name": ""}, {}, {"Name": "A"}, {"Name": "A"}]}) == [
        ("Site", "", "no-name"),
        ("Site", "", "no-name"),
        ("Site", "A", "same-name"),
        ("Site", "A", "same-name"),
    ]


def test_an_attribute_the_type_lacks_is_unknown_attribute() -> None:
    assert checked({"Site": [{"Name": "A", "colour": "red"}]}) == [
        ("Site", "A", "unknown-attribute")
    ]


def test_a_required_attribute_left_out_or_an_empty_required_list_is_no_value() -> None:
    assert checked(
        {
            "Part": [{"Name": "P1"}],
            "Build": [{"Name": "B1", "part": "P1", "number": "1", "needs": []}],
        }
    ) == [("Part", "P1", "no-value"), ("Build", "B1", "no-value")]


def test_values_not_of_their_kind_are_wrong_kind() -> None:
    wrong = [
        {"count": "3"},
        {"count": 1.5},
        {"count": 2**31},
        {"shared": "yes"},
        {"fielded": "14 Oct 2026"},
        {"fielded": "2026-02-30"},
        {"note": 4},
        {"status": ["Active"]},
        {"places": "Active"},
    ]
    records = [{"Name": f"P{i}", "status": "Active", **w} for i, w in enumerate(wrong)]
    found = checked({"Part": records})
    assert [rule for _, _, rule in found] == ["wrong-kind"] * len(wrong)


def test_values_of_their_kind_have_no_finding() -> None:
    assert (
        checked(
            {
                "Part": [
                    {
                        "Name": "P1",
                        "status": "Active",
                        "count": -3,
                        "shared": False,
                        "fielded": "2026-10-14",
                        "note": "",
                        "parent": "P1",
                        "places": ["Active", "Site"],
                    }
                ],
                "Site": [{"Name": "Site"}],
            }
        )
        == []
    )


def test_a_name_or_an_indexed_text_value_over_255_characters_is_too_long() -> None:
    long = "x" * 256
    assert checked(
        {
            "Part": [
                {"Name": "P1", "status": "Active"},
                {"Name": long, "status": "Active"},
                {"Name": "P2", "status": "Active", "serial": long},
                {"Name": "P3", "status": "Active", "note": long},
            ]
        }
    ) == [("Part", long, "too-long"), ("Part", "P2", "too-long")]


def test_a_reference_to_no_record_or_to_records_of_two_types_is_named() -> None:
    assert checked(
        {
            "Part": [
                {"Name": "P1", "status": "Gone"},
                {"Name": "P2", "status": "Active", "places": ["Shared"]},
            ]
        }
    ) == [("Part", "P1", "no-such-record"), ("Part", "P2", "several-records")]


def test_a_list_that_names_one_record_twice_is_listed_twice() -> None:
    assert checked(
        {"Part": [{"Name": "P1", "status": "Active", "places": ["Active", "Active"]}]}
    ) == [("Part", "P1", "listed-twice")]


def test_repeated_identities_and_unique_values_are_named_and_empty_values_do_not_repeat() -> None:
    assert checked(
        {
            "Part": [
                {"Name": "P1", "status": "Active", "serial": "S1"},
                {"Name": "P2", "status": "Active", "serial": "S1"},
                {"Name": "P3", "status": "Active"},
                {"Name": "P4", "status": "Active"},
            ],
            "Build": [
                {"Name": "B1", "part": "P1", "number": "1", "needs": ["P1"]},
                {"Name": "B2", "part": "P1", "number": "1", "needs": ["P1"]},
                {"Name": "B3", "part": "P1", "number": "2", "needs": ["P1"]},
            ],
        }
    ) == [
        ("Part", "P1", "same-value"),
        ("Part", "P2", "same-value"),
        ("Build", "B1", "same-identity"),
        ("Build", "B2", "same-identity"),
    ]


def test_the_records_of_schema_uaf_have_no_finding() -> None:
    found_model = model.load(KIT_MODEL)
    assert check.findings(found_model, files.read(found_model, KIT_MODEL / "data")) == []


AGREEING: dict[str, dict[str, Any]] = {
    "Deal": {},
    "Order": {"deal": {"type": 1, "referenceType": "Deal"}},
    "Item": {
        "deal": {"type": 1, "referenceType": "Deal"},
        "order": {"type": 1, "referenceType": "Order", "agreesOn": ["deal"]},
    },
}


def agreeing(items: list[dict[str, Any]]) -> list[tuple[str, str, str, str]]:
    found_model = model.Model(Path("."), [{"name": n} for n in AGREEING], AGREEING)
    found = files.Found(
        {
            "Deal": [{"Name": "D1"}, {"Name": "D2"}],
            "Order": [{"Name": "O1", "deal": "D1"}, {"Name": "O0"}],
            "Item": items,
        }
    )
    return [(f.type, f.name, f.rule, f.detail) for f in check.findings(found_model, found)]


def test_a_reference_whose_record_names_another_record_on_an_agreed_attribute_disagrees() -> None:
    assert agreeing([{"Name": "I1", "deal": "D2", "order": "O1"}]) == [
        ("Item", "I1", "disagrees", "order: O1 names deal D1, and this record names D2")
    ]


def test_records_that_agree_or_leave_a_side_empty_have_no_finding() -> None:
    assert (
        agreeing(
            [
                {"Name": "I1", "deal": "D1", "order": "O1"},
                {"Name": "I3", "order": "O1"},
                {"Name": "I4", "deal": "D2", "order": "O0"},
                {"Name": "I5", "deal": "D2"},
            ]
        )
        == []
    )


def test_a_reference_to_no_record_is_left_to_no_such_record() -> None:
    assert [r for _, _, r, _ in agreeing([{"Name": "I1", "deal": "D2", "order": "O9"}])] == [
        "no-such-record"
    ]


def test_a_typed_value_names_the_record_of_that_type_alone() -> None:
    assert checked(
        {
            "Part": [
                {"Name": "P1", "status": "Active", "places": ["Site: Shared"]},
                {"Name": "P2", "status": "Active", "places": ["Status: Shared", "Site: Gone"]},
            ]
        }
    ) == [("Part", "P2", "no-such-record")]


def test_a_reference_in_other_capitals_names_no_record() -> None:
    assert checked(
        {
            "Part": [
                {"Name": "P1", "status": "Active", "places": ["Site: Shared"]},
                {"Name": "P2", "status": "Active", "places": ["Site: shared"]},
            ]
        }
    ) == [("Part", "P2", "no-such-record")]


def test_a_shared_name_s_detail_names_each_type_with_its_article() -> None:
    attributes = {
        "Actual Organization": {},
        "Site": {},
        "Part": {"at": {"type": 1, "referenceType": ["Actual Organization", "Site"]}},
    }
    found_model = model.Model(Path("."), [{"name": n} for n in attributes], attributes)
    found = files.Found(
        {
            "Actual Organization": [{"Name": "Riverside"}],
            "Site": [{"Name": "Riverside"}],
            "Part": [{"Name": "P1", "at": "Riverside"}],
        }
    )
    (finding,) = check.findings(found_model, found)
    assert finding.detail == "at: Riverside is an Actual Organization and a Site"


def test_a_component_with_no_ci_number_is_a_finding() -> None:
    found_model = model.load(KIT_MODEL)
    found = files.read(found_model, KIT_MODEL / "data")
    gone = next(a for a in found.records["Alias"] if a.get("of") == "Workflow Control")
    found.records["Alias"].remove(gone)
    assert [f for f in check.findings(found_model, found) if f.rule == "no CI number"] == [
        files.Finding(
            "Software",
            "Workflow Control",
            "no CI number",
            "a component of the product has no CI Number alias",
        )
    ]
