"""A returned workbook of the earlier model's sheets, read through the move's map."""

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from cmdbkit import settings
from cmdbkit.workbooks import commands, xlsx

LISTS = "Lookup Types"
EARLIER: dict[str, dict[str, Any]] = {
    "Deployment Site": {"region": {"type": 0}},
    "Site System": {
        "site": {"type": 1, "referenceType": "Deployment Site"},
        "status": {"type": 1, "referenceType": "Site Status"},
        "badge": {"type": 0},
    },
    "Site Status": {},
    "Service": {"owner": {"type": 0}},
    "Note": {"text": {"type": 0}},
    "Location": {"region": {"type": 0}},
    "Old Site": {"code": {"type": 0}},
    "Deployment Instance": {
        "site": {"type": 1, "referenceType": "Deployment Site"},
        "release": {"type": 0},
    },
}
UAF: dict[str, dict[str, Any]] = {
    "Actual Location": {"region": {"type": 0}, "description": {"type": 0}},
    "Fielded Capability": {
        "location": {"type": 1, "referenceType": "Actual Location"},
        "readiness": {"type": 1, "referenceType": "Readiness Kind"},
        "description": {"type": 0},
    },
    "Readiness Kind": {},
    "Service": {"serviceFamily": {"type": 0}, "description": {"type": 0}},
    "Note": {"text": {"type": 0}},
    "Setup": {
        "location": {"type": 1, "referenceType": "Actual Location", "identity": 1},
        "role": {"type": 0, "identity": 2},
        "version": {"type": 0, "identity": 3},
    },
}
MAP: dict[str, Any] = {
    "types": {
        "Deployment Site": {"to": "Actual Location", "set": {"description": None}},
        "Site System": {
            "to": "Fielded Capability",
            "attributes": {"site": "location", "status": "readiness"},
            "write": [
                {
                    "from": "site",
                    "type": "Note",
                    "values": {"Name": "Site of {NewName}", "text": "Placed at {value}."},
                }
            ],
        },
        "Site Status": {"to": "Readiness Kind"},
        "Service": {
            "to": "Service",
            "attributes": {"owner": None},
            "describe": {"owner": "Owned by {value}."},
        },
        "Note": {},
        "Location": {"to": "Actual Location"},
        "Old Site": {"to": "Actual Location", "attributes": {"code": None}, "set": {"region": ""}},
        "Deployment Instance": {
            "to": "Setup",
            "attributes": {"site": "location", "release": "version"},
        },
    },
    "lists": {"Readiness Kind": {"Operational": "InService"}},
    "records": {
        "Note": [{"Name": "Standard", "text": "From the map."}],
        "Actual Location": [{"Name": "Depot", "region": "From the map."}],
    },
}


def schema(folder: Path, attributes: dict[str, dict[str, Any]], lists: tuple[str, ...]) -> None:
    folder.mkdir(parents=True)
    structure = [{"name": "Things", "parent": None}, {"name": LISTS, "parent": None}]
    structure += [{"name": n, "parent": LISTS if n in lists else "Things"} for n in attributes]
    (folder / "schema-structure.json").write_text(json.dumps(structure))
    (folder / "schema-attributes.json").write_text(json.dumps(attributes))


def workspace(
    tmp_path: Path,
    familiar: bool = True,
    data: dict[str, Any] | None = None,
    uaf: dict[str, dict[str, Any]] | None = None,
    earlier: dict[str, dict[str, Any]] | None = None,
    the_map: dict[str, Any] | None = None,
) -> Path:
    schema(tmp_path / "earlier", earlier or EARLIER, ("Site Status",))
    schema(tmp_path / "model", uaf or UAF, ("Readiness Kind",))
    (tmp_path / "model" / "move-map.json").write_text(json.dumps(the_map or MAP))
    (tmp_path / "model" / "data").mkdir()
    held = {"readiness-kind": [{"Name": "InService"}], **(data or {})}
    for name, records in held.items():
        (tmp_path / "model" / "data" / f"{name}.json").write_text(json.dumps(records))
    line = 'familiar = "earlier"\n' if familiar else ""
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "local"\nnetwork = "unclassified"\n\n'
        '[database]\nserver = "sql-host"\nname = "CM"\n\n'
        f'[model]\nfolder = "model"\n{line}'
    )
    return tmp_path


def workbook(tmp_path: Path, *sheets: tuple[str, list[str], list[list[Any]]]) -> Path:
    path = tmp_path / "returned.xlsx"
    xlsx.write(path, [xlsx.Sheet(n, [head, ["descriptions"], *rows]) for n, head, rows in sheets])
    return path


def read(
    folder: Path, path: Path, capsys: pytest.CaptureFixture[str], dry_run: bool = False
) -> tuple[int, str]:
    code = commands.read_workbook(settings.load(folder), path, None, dry_run, False)
    return code, capsys.readouterr().out


def data(folder: Path, name: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = json.loads(
        (folder / "model" / "data" / f"{name}.json").read_text()
    )
    return found


SITES = ("Deployment Site", ["Name", "region"], [["North Field", "East"]])
SYSTEMS = (
    "Site System",
    ["Name", "site", "status"],
    [["North Planner", "North Field", "Operational"]],
)


def test_an_earlier_sheet_s_rows_are_moved_by_the_map_and_added_as_their_uaf_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    code, out = read(folder, workbook(tmp_path, SITES, SYSTEMS), capsys)
    assert code == 0, out
    assert data(folder, "actual-location") == [{"Name": "North Field", "region": "East"}]
    assert data(folder, "fielded-capability") == [
        {"Name": "North Planner", "location": "North Field", "readiness": "InService"}
    ]
    assert "Deployment Site sheet -> Actual Location: added 1, filled 0 blanks" in out
    assert "Site System sheet -> Fielded Capability: added 1, filled 0 blanks" in out


def test_a_blank_in_an_earlier_row_leaves_the_recorded_value_and_a_change_is_marked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    held = {
        "actual-location": [{"Name": "North Field"}],
        "fielded-capability": [
            {"Name": "North Planner", "location": "North Field", "description": "Kept."}
        ],
    }
    folder = workspace(tmp_path, data=held)
    rows = (
        "Site System",
        ["Name", "site", "status"],
        [["North Planner", "South Field", "Operational"]],
    )
    code, out = read(folder, workbook(tmp_path, rows), capsys, dry_run=True)
    assert "Site System sheet -> Fielded Capability: added 0, filled 1 blank" in out
    assert (
        "Fielded Capability North Planner: location: recorded 'North Field', "
        "returned 'South Field'" in out
    )
    assert code == 1


def test_a_row_the_map_cannot_place_is_named_and_no_file_is_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    rows = ("Site System", ["Name", "badge"], [["North Planner", "B-7"]])
    with pytest.raises(settings.Refused, match="No file written"):
        read(folder, workbook(tmp_path, rows), capsys)
    out = capsys.readouterr().out
    assert (
        "Site System sheet: Site System North Planner: badge has no place in Fielded Capability"
        in out
    )
    assert not (folder / "model" / "data" / "fielded-capability.json").exists()


def test_a_sheet_of_a_type_both_models_have_is_earlier_where_a_column_is_only_the_earlier_s(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    earlier = ("Service", ["Name", "owner"], [["Mail", "Pat"]])
    code, out = read(folder, workbook(tmp_path, earlier), capsys)
    assert code == 0, out
    assert data(folder, "service") == [{"Name": "Mail", "description": "Owned by Pat."}]
    assert "Service sheet -> Service: added 1, filled 0 blanks" in out.splitlines()
    uaf = ("Service", ["Name", "serviceFamily"], [["Print", "Office"]])
    code, out = read(folder, workbook(tmp_path, uaf), capsys)
    assert code == 0, out
    assert {"Name": "Print", "serviceFamily": "Office"} in data(folder, "service")
    assert "Service: added 1, filled 0 blanks" in out.splitlines()
    assert not any(line.startswith("Service sheet") for line in out.splitlines())


def test_with_no_familiar_line_an_earlier_sheet_is_refused_naming_the_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, familiar=False)
    with pytest.raises(settings.Refused, match="no type has this sheet; .*model.familiar"):
        read(folder, workbook(tmp_path, SITES), capsys)


def test_only_what_a_row_states_for_its_own_type_changes_a_recorded_record(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    held = {
        "actual-location": [{"Name": "North Field", "description": "Ours."}],
        "fielded-capability": [{"Name": "North Planner", "location": "North Field"}],
        "note": [
            {"Name": "Site of North Planner", "text": "Written by the team."},
            {"Name": "Standard", "text": "Ours."},
        ],
    }
    folder = workspace(tmp_path, data=held)
    rows = [["North Planner", "North Field", None], ["South Planner", "North Field", None]]
    sites = ("Deployment Site", ["Name", "region"], [["North Field", None]])
    code, out = read(
        folder, workbook(tmp_path, sites, ("Site System", ["Name", "site", "status"], rows)), capsys
    )
    assert code == 0, out
    assert data(folder, "actual-location") == [{"Name": "North Field", "description": "Ours."}]
    assert data(folder, "note") == [
        {"Name": "Site of North Planner", "text": "Written by the team."},
        {"Name": "Standard", "text": "Ours."},
        {"Name": "Site of South Planner", "text": "Placed at North Field."},
    ]
    assert "Site System sheet -> Note: added 1, filled 0 blanks" in out
    assert "Deployment Site sheet: nothing new" in out


def test_a_name_two_types_share_is_written_with_the_type_its_earlier_column_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    shared = copy.deepcopy(UAF)
    shared["Fielded Capability"]["location"]["referenceType"] = ["Actual Location", "Service"]
    held = {"actual-location": [{"Name": "Mail"}], "service": [{"Name": "Mail"}]}
    folder = workspace(tmp_path, data=held, uaf=shared)
    rows = ("Site System", ["Name", "site"], [["North Planner", "Mail"]])
    code, out = read(folder, workbook(tmp_path, rows), capsys)
    assert code == 0, out
    assert data(folder, "fielded-capability") == [
        {"Name": "North Planner", "location": "Actual Location: Mail"}
    ]


def test_a_name_whose_identity_names_two_records_is_a_mark_that_names_them() -> None:
    from cmdbkit.workbooks import intake

    mark = intake.Mark("Setup", "North, 7.0", "identity", None, "North Lab 7.0; North Ops 7.0")
    assert commands.mark_line(mark) == (
        "Setup North, 7.0: the same as North Lab 7.0; North Ops 7.0. "
        "Give the row the Name of the one it is"
    )


def test_one_workbook_holds_an_earlier_sheet_and_a_uaf_sheet_each_read_its_own_way(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    uaf = ("Service", ["Name", "serviceFamily"], [["Print", "Office"]])
    code, out = read(folder, workbook(tmp_path, SITES, uaf), capsys)
    assert code == 0, out
    assert out.splitlines()[:2] == [
        "Deployment Site sheet -> Actual Location: added 1, filled 0 blanks",
        "Service: added 1, filled 0 blanks",
    ]
    assert data(folder, "service") == [{"Name": "Print", "serviceFamily": "Office"}]


def test_the_map_s_own_type_records_stay_as_recorded(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, data={"actual-location": [{"Name": "Depot", "region": "Ours."}]})
    places = ("Location", ["Name", "region"], [["East Field", "East"]])
    code, out = read(folder, workbook(tmp_path, places), capsys)
    assert code == 0, out
    assert data(folder, "actual-location") == [
        {"Name": "Depot", "region": "Ours."},
        {"Name": "East Field", "region": "East"},
    ]
    assert "Location sheet -> Actual Location: added 1, filled 0 blanks" in out.splitlines()


def test_two_earlier_sheets_into_one_type_keep_both_marks_and_print_no_plain_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    held = {
        "actual-location": [
            {"Name": "North Field", "region": "West"},
            {"Name": "South Field", "region": "West"},
        ]
    }
    folder = workspace(tmp_path, data=held)
    sites = ("Deployment Site", ["Name", "region"], [["North Field", "East"]])
    places = ("Location", ["Name", "region"], [["South Field", "North"], ["East Field", "East"]])
    code, out = read(folder, workbook(tmp_path, sites, places), capsys, dry_run=True)
    lines = out.splitlines()
    assert "Actual Location North Field: region: recorded 'West', returned 'East'" in lines
    assert "Actual Location South Field: region: recorded 'West', returned 'North'" in lines
    assert "Location sheet -> Actual Location: added 1, filled 0 blanks" in lines
    assert not any(line.startswith("Actual Location: added") for line in lines)
    assert code == 1


def test_a_row_whose_identity_names_two_records_is_marked_and_adds_none(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    held = {
        "actual-location": [{"Name": "North"}],
        "setup": [
            {"Name": "North Lab 7.0", "location": "North", "role": "Lab", "version": "7.0"},
            {"Name": "North Ops 7.0", "location": "North", "role": "Ops", "version": "7.0"},
        ],
    }
    folder = workspace(tmp_path, data=held)
    rows = ("Deployment Instance", ["Name", "site", "release"], [["North, 7.0", "North", "7.0"]])
    code, out = read(folder, workbook(tmp_path, rows), capsys)
    assert (
        "Setup North, 7.0: the same as North Lab 7.0; North Ops 7.0. "
        "Give the row the Name of the one it is"
    ) in out.splitlines()
    assert data(folder, "setup") == held["setup"]
    assert code == 1


def test_an_empty_value_the_map_sets_leaves_the_recorded_value(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, data={"actual-location": [{"Name": "North", "region": "West"}]})
    rows = ("Old Site", ["Name", "code"], [["North", "N-1"]])
    code, out = read(folder, workbook(tmp_path, rows), capsys)
    assert (code, data(folder, "actual-location")) == (0, [{"Name": "North", "region": "West"}])
    assert "Old Site sheet: nothing new" in out.splitlines()


def test_an_earlier_list_sheet_leaves_the_seeded_list_values_as_recorded(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier = copy.deepcopy(EARLIER)
    earlier["Site Status"] = {"description": {"type": 0}}
    uaf = copy.deepcopy(UAF)
    uaf["Readiness Kind"] = {"description": {"type": 0}}
    folder = workspace(tmp_path, uaf=uaf, earlier=earlier)
    rows = ("Site Status", ["Name", "description"], [["Operational", "Ready to go"]])
    code, out = read(folder, workbook(tmp_path, rows), capsys)
    assert code == 0, out
    assert data(folder, "readiness-kind") == [{"Name": "InService"}]
    assert "Site Status sheet: nothing new" in out.splitlines()


def test_a_fill_that_finds_a_held_record_writes_no_record_of_its_own(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier = copy.deepcopy(EARLIER)
    earlier["Deployment Site"]["product"] = {"type": 0}
    the_map = copy.deepcopy(MAP)
    the_map["types"]["Deployment Site"]["attributes"] = {"product": None}
    the_map["types"]["Deployment Site"]["fill"] = [
        {
            "from": "product",
            "type": "Fielded Capability",
            "where": {"location": "{NewName}"},
            "set": {},
            "otherwise": {"Name": "{NewName} {value}", "location": "{NewName}"},
        }
    ]
    held = {
        "actual-location": [{"Name": "North Field"}],
        "fielded-capability": [{"Name": "North Planner", "location": "North Field"}],
    }
    folder = workspace(tmp_path, data=held, earlier=earlier, the_map=the_map)
    sites = (
        "Deployment Site",
        ["Name", "product"],
        [["North Field", "Harrier"], ["East Field", "Harrier"]],
    )
    code, out = read(folder, workbook(tmp_path, sites), capsys)
    assert code == 0, out
    assert data(folder, "fielded-capability") == [
        {"Name": "North Planner", "location": "North Field"},
        {"Name": "East Field Harrier", "location": "East Field"},
    ]


def test_a_fill_finds_a_held_record_whose_reference_is_written_with_its_type(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier = copy.deepcopy(EARLIER)
    earlier["Deployment Site"]["product"] = {"type": 0}
    the_map = copy.deepcopy(MAP)
    the_map["types"]["Deployment Site"]["attributes"] = {"product": None}
    the_map["types"]["Deployment Site"]["fill"] = [
        {
            "from": "product",
            "type": "Fielded Capability",
            "where": {"location": "{NewName}"},
            "set": {},
            "otherwise": {"Name": "{NewName} {value}", "location": "{NewName}"},
        }
    ]
    typed = [{"Name": "North Planner", "location": "Actual Location: North Field"}]
    held = {"actual-location": [{"Name": "North Field"}], "fielded-capability": typed}
    folder = workspace(tmp_path, data=held, earlier=earlier, the_map=the_map)
    sites = ("Deployment Site", ["Name", "product"], [["North Field", "Harrier"]])
    code, out = read(folder, workbook(tmp_path, sites), capsys)
    assert data(folder, "fielded-capability") == typed
    assert "Deployment Site sheet: nothing new" in out.splitlines()
