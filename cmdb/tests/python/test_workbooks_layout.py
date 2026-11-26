from pathlib import Path
from typing import Any

from cmdbkit import model
from cmdbkit.workbooks import layout, xlsx

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Part": {
        "status": {
            "type": 1,
            "referenceType": "Status",
            "required": True,
            "description": "Where the part stands",
        },
        "count": {"type": 0, "defaultTypeId": 1},
        "shared": {"type": 0, "defaultTypeId": 2},
        "places": {"type": 1, "referenceType": "Site", "max": -1},
    },
    "Status": {},
    "Site": {},
}
MODEL = model.Model(Path("."), [{"name": n} for n in ATTRIBUTES], ATTRIBUTES)
RECORDS = {
    "Part": [
        {"Name": "P1", "status": "Active", "count": 3, "shared": True, "places": ["North", "South"]}
    ],
    "Status": [{"Name": "Active"}, {"Name": "Retired"}],
    "Site": [{"Name": "North"}],
}


def test_a_sheet_s_name_is_its_type_s_cut_to_31_and_a_cut_name_finds_its_type() -> None:
    long = "Configuration Identification Document"
    assert layout.sheet_name(long) == long[:31]
    assert layout.sheet_name("SS Document/Part-List") == "SS Document-Part-List"
    assert layout.type_of_sheet(long[:31], ["Part", long]) == long
    assert layout.type_of_sheet("Parts", ["Part", long]) is None


def test_a_sheet_has_names_descriptions_a_row_per_record_and_the_note_column_last() -> None:
    found = layout.sheet_of(MODEL, "Part", RECORDS["Part"], {})
    assert found.name == "Part"
    assert found.rows[0] == [
        "Name",
        "status",
        "count",
        "shared",
        "places",
        "Source",
        "Grade",
        "Note to CM",
    ]
    assert found.rows[1][:2] == ["The record's name. Required.", "Where the part stands. Required."]
    assert found.rows[2] == ["P1", "Active", 3, True, "North; South", None, None, None]
    assert (found.frozen_rows, found.frozen_columns) == (2, 1)


def test_a_column_naming_one_lookup_offers_its_range_and_the_lookup_sheet_is_hidden() -> None:
    sheet, ranges = layout.lookup_sheet(RECORDS, ["Status"])
    assert sheet.hidden and sheet.name == "_Lookups"
    assert sheet.rows == [["Status"], ["Active"], ["Retired"]]
    assert ranges == {"Status": "'_Lookups'!$A$2:$A$3"}
    found = layout.sheet_of(MODEL, "Part", RECORDS["Part"], ranges)
    assert found.lists == ((2, 3, layout.LIST_ROWS, "'_Lookups'!$A$2:$A$3"),)
    assert isinstance(found, xlsx.Sheet)


def test_the_source_column_says_what_to_write_in_it() -> None:
    found = layout.sheet_of(MODEL, "Part", [], {})
    assert found.rows[1][-3].startswith("The file this row came from")
    assert found.rows[1][-2].startswith("How far the Source can be trusted")


def test_a_type_comes_after_the_types_its_records_name() -> None:
    assert layout.fill_order(MODEL, ["Part", "Site", "Status"]) == ["Status", "Site", "Part"]


LOOPED: dict[str, dict[str, Any]] = {
    "Product": {"owner": {"type": 1, "referenceType": "Team"}},
    "Team": {"lead": {"type": 1, "referenceType": "Person"}},
    "Person": {"team": {"type": 1, "referenceType": "Team"}},
}
LOOP = model.Model(Path("."), [{"name": n} for n in LOOPED], LOOPED)


def test_types_that_name_each_other_come_together_before_the_types_that_name_them() -> None:
    assert layout.fill_order(LOOP, ["Product", "Team", "Person"]) == ["Team", "Person", "Product"]


def test_the_order_sheet_names_the_sheets_to_fill_together() -> None:
    sheet = layout.order_sheet(LOOP, ["Product", "Team", "Person"])
    assert sheet.rows[0][4] == "Fill together with"
    assert sheet.rows[1] == [1, "Team", None, None, "Person"]
    assert sheet.rows[3] == [3, "Product", "Team", None, None]


def test_the_order_sheet_lists_each_sheet_with_the_sheets_and_other_types_it_names() -> None:
    sheet = layout.order_sheet(MODEL, ["Site", "Part"])
    assert sheet.name == layout.ORDER
    assert sheet.rows[0][:4] == [
        "Step",
        "Sheet",
        "Fill after these sheets",
        "Names these other types",
    ]
    assert sheet.rows[1] == [1, "Site", None, None, None]
    assert sheet.rows[2] == [2, "Part", "Site", "Status", None]


def test_a_column_naming_a_type_in_the_workbook_offers_that_sheet_s_names() -> None:
    ranges = layout.sheet_ranges(["Site", "Status"])
    assert ranges["Status"] == f"'Status'!$A$3:$A${layout.LIST_ROWS}"
    found = layout.sheet_of(MODEL, "Part", [], ranges)
    assert found.lists == ((2, 3, layout.LIST_ROWS, ranges["Status"]),)


def test_each_column_but_a_number_a_yes_or_no_or_a_date_is_formatted_as_text() -> None:
    found = layout.sheet_of(MODEL, "Part", RECORDS["Part"], {})
    assert found.texts == (1, 2, 5, 6, 7, 8)


def test_a_column_naming_one_of_several_types_offers_no_list_of_names() -> None:
    attributes: dict[str, dict[str, Any]] = {
        "Copy": {"of": {"type": 1, "referenceType": ["Status", "Site"]}},
        "Status": {},
        "Site": {},
    }
    either = model.Model(Path("."), [{"name": n} for n in attributes], attributes)
    ranges = layout.sheet_ranges(["Status", "Site"])
    assert layout.sheet_of(either, "Copy", [], ranges).lists == ()
