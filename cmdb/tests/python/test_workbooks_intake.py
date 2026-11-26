from pathlib import Path
from typing import Any

from cmdbkit import model
from cmdbkit.workbooks import intake

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Part": {
        "status": {"type": 1, "referenceType": "Status"},
        "count": {"type": 0, "defaultTypeId": 1},
        "shared": {"type": 0, "defaultTypeId": 2},
        "fielded": {"type": 0, "defaultTypeId": 4},
        "build": {"type": 0},
        "places": {"type": 1, "referenceType": "Site", "max": -1},
    },
}
MODEL = model.Model(Path("."), [{"name": "Part"}], ATTRIBUTES)
HEAD = ["Name", "status", "count", "shared", "fielded", "build", "places", "Note to CM"]


def read(*rows: list[Any]) -> intake.Returned:
    return intake.rows_of(MODEL, "Part", [HEAD, ["descriptions"], *[list(r) for r in rows]])


def test_a_row_reads_back_as_its_record_each_value_of_its_kind() -> None:
    found = read(
        ["P1", "Active", 3, "TRUE", "2026-10-14", 1305, "North; South ;", None],
        ["P2", None, "7", False, 46309, "8.0", None, None],
    )
    assert found.records == [
        {
            "Name": "P1",
            "status": "Active",
            "count": 3,
            "shared": True,
            "fielded": "2026-10-14",
            "build": "1305",
            "places": ["North", "South"],
        },
        {"Name": "P2", "count": 7, "shared": False, "fielded": "2026-10-14", "build": "8.0"},
    ]
    assert found.unknown == []


def test_a_column_the_type_lacks_is_named() -> None:
    found = intake.rows_of(MODEL, "Part", [["Name", "colour"], [], ["P1", "red"]])
    assert found.unknown == ["colour"]


def test_a_filled_blank_is_taken_and_a_new_name_is_a_new_record() -> None:
    records = [{"Name": "P1", "status": "Active"}]
    merged = intake.merged(MODEL, "Part", records, read(["P1", "Active", 3], ["P9", "Retired"]))
    assert merged.records == [
        {"Name": "P1", "status": "Active", "count": 3},
        {"Name": "P9", "status": "Retired"},
    ]
    assert (merged.filled, merged.added, merged.marks) == (1, 1, [])
    assert records == [{"Name": "P1", "status": "Active"}]


def test_a_recorded_value_changed_or_cleared_is_a_mark_and_is_not_taken() -> None:
    records = [{"Name": "P1", "status": "Active", "count": 3}]
    merged = intake.merged(MODEL, "Part", records, read(["P1", "Retired", None]))
    assert merged.records == records
    assert merged.marks == [
        intake.Mark("Part", "P1", "status", "Active", "Retired"),
        intake.Mark("Part", "P1", "count", 3, None),
    ]


def test_a_note_is_listed_and_a_row_blank_in_every_cell_is_left_out() -> None:
    records = [{"Name": "P1"}]
    returned = read(
        ["P1", None, None, None, None, None, None, "Status looks wrong"], [None] * 8, []
    )
    merged = intake.merged(MODEL, "Part", records, returned)
    assert merged.records == records
    assert merged.marks == [intake.Mark("Part", "P1", "Note to CM", None, "Status looks wrong")]


SOURCED = ["Name", "status", "Source", "Note to CM"]


def sourced(*rows: list[Any]) -> intake.Returned:
    return intake.rows_of(MODEL, "Part", [SOURCED, ["descriptions"], *[list(r) for r in rows]])


def test_a_row_s_source_is_kept_by_its_name_and_is_not_a_value_of_the_record() -> None:
    found = sourced(["P1", "Active", "Parts.xlsx, Parts, row 4"], ["P2", None, None])
    assert found.records == [{"Name": "P1", "status": "Active"}, {"Name": "P2"}]
    assert found.sources == {"P1": "Parts.xlsx, Parts, row 4"}
    assert found.unknown == []


def test_each_row_s_place_on_the_sheet_is_kept_and_a_row_with_no_name_by_its_row() -> None:
    found = sourced(["P1"], [None, "Active"], [" p1 "])
    assert found.rows == {"p1": 3}
    assert found.unnamed == [4]
    assert found.repeats == [("P1", [3, 5])]


def test_a_name_matches_its_record_without_regard_to_capitals_or_outer_spaces() -> None:
    records = [{"Name": "Planner", "status": "Active"}]
    merged = intake.merged(MODEL, "Part", records, sourced([" PLANNER ", "Active"]))
    assert (merged.records, merged.added, merged.marks) == (records, 0, [])


def test_merged_with_stated_leaves_an_attribute_the_row_lacks_as_recorded() -> None:
    records = [{"Name": "P1", "status": "Active", "count": 3}]
    returned = intake.Returned(records=[{"Name": "P1", "build": "8.0"}])
    merged = intake.merged(MODEL, "Part", records, returned, stated=True)
    assert merged.records == [{"Name": "P1", "status": "Active", "count": 3, "build": "8.0"}]
    assert (merged.filled, merged.marks) == (1, [])
    changed = intake.Returned(records=[{"Name": "P1", "status": "Retired"}])
    marked = intake.merged(MODEL, "Part", records, changed, stated=True)
    assert marked.marks == [intake.Mark("Part", "P1", "status", "Active", "Retired")]


def test_merged_with_stated_adds_a_list_s_new_values_and_marks_none_it_leaves_out() -> None:
    records = [{"Name": "P1", "places": ["North", "South"]}]
    part = intake.merged(
        MODEL, "Part", records, intake.Returned(records=[{"Name": "P1", "places": ["South"]}]), True
    )
    assert (part.records, part.filled, part.marks) == (records, 0, [])
    more = intake.merged(
        MODEL, "Part", records, intake.Returned(records=[{"Name": "P1", "places": ["East"]}]), True
    )
    assert more.records == [{"Name": "P1", "places": ["North", "South", "East"]}]
    assert (more.filled, more.marks) == (1, [])


def test_merged_adding_only_adds_a_new_name_and_leaves_a_recorded_one_as_it_is() -> None:
    records = [{"Name": "P1", "status": "Active"}]
    returned = intake.Returned(records=[{"Name": "P1", "status": "Retired"}, {"Name": "P2"}])
    merged = intake.merged(MODEL, "Part", records, returned, True, adding_only=True)
    assert merged.records == [{"Name": "P1", "status": "Active"}, {"Name": "P2"}]
    assert (merged.added, merged.filled, merged.marks) == (1, 0, [])


def test_merged_with_stated_takes_other_capitals_and_a_contained_description_as_said() -> None:
    model_ = model.Model(
        Path("."),
        [{"name": "Part"}],
        {"Part": {**ATTRIBUTES["Part"], "description": {"type": 0}}},
    )
    records = [
        {"Name": "P1", "status": "ACTIVE", "places": ["NORTH"], "description": "Kept. Ours."}
    ]
    row = {"Name": "P1", "status": "Active", "places": ["North"], "description": "Ours."}
    merged = intake.merged(model_, "Part", records, intake.Returned(records=[row]), True)
    assert (merged.records, merged.filled, merged.marks) == (records, 0, [])


IDENTIFIED = model.Model(
    Path("."),
    [{"name": "Setup"}],
    {
        "Setup": {
            "site": {"type": 0, "identity": 1},
            "role": {"type": 0, "identity": 2},
            "version": {"type": 0, "identity": 3},
            "media": {"type": 0},
        }
    },
)


def test_merged_with_stated_takes_a_new_name_as_the_one_record_its_stated_identity_names() -> None:
    records = [{"Name": "North 7.0", "site": "North", "role": "Lab", "version": "7.0"}]
    row = {"Name": "North, 7.0", "site": "North", "version": "7.0", "media": "Disc"}
    merged = intake.merged(IDENTIFIED, "Setup", records, intake.Returned(records=[row]), True)
    assert merged.records == [
        {"Name": "North 7.0", "site": "North", "role": "Lab", "version": "7.0", "media": "Disc"}
    ]
    assert (merged.added, merged.filled, merged.marks) == (0, 1, [])


def test_merged_with_stated_marks_a_new_name_whose_identity_names_two_records() -> None:
    records = [
        {"Name": "North Lab 7.0", "site": "North", "role": "Lab", "version": "7.0"},
        {"Name": "North Ops 7.0", "site": "North", "role": "Ops", "version": "7.0"},
    ]
    row = {"Name": "North, 7.0", "site": "North", "version": "7.0"}
    merged = intake.merged(IDENTIFIED, "Setup", records, intake.Returned(records=[row]), True)
    assert merged.records == records
    assert merged.marks == [
        intake.Mark("Setup", "North, 7.0", "identity", None, "North Lab 7.0; North Ops 7.0")
    ]
