import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from cmdbkit import model
from cmdbkit.records import files, rows
from cmdbkit.sets import export, manifest

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Part": {
        "status": {"type": 1, "referenceType": "Status"},
        "fielded": {"type": 0, "defaultTypeId": 4},
        "note": {"type": 0},
        "places": {"type": 1, "referenceType": ["Status", "Site"], "max": -1},
    },
    "Status": {},
    "Site": {},
}
MODEL = model.Model(Path("."), [{"name": n} for n in ATTRIBUTES], ATTRIBUTES)


def test_a_row_turns_back_into_the_record_the_data_file_states() -> None:
    held = rows.Rows(
        {
            "part": {
                "P1": {"note": None, "fielded": date(2026, 10, 14), "status_id": "Active"},
                "P2": {"note": "", "fielded": None, "status_id": None},
            },
            "status": {"Active": {}},
            "site": {},
        },
        {"part__places": {"P1": [("site", "Site A"), ("status", "Active")]}},
    )
    found = export.records_of(MODEL, held)
    assert found["Part"] == [
        {"Name": "P1", "status": "Active", "fielded": "2026-10-14", "places": ["Site A", "Active"]},
        {"Name": "P2", "note": ""},
    ]
    assert list(found["Part"][0]) == ["Name", "status", "fielded", "places"]
    assert found["Status"] == [{"Name": "Active"}] and found["Site"] == []


def test_a_folder_under_the_model_or_with_files_is_refused(tmp_path: Path) -> None:
    model_folder = tmp_path / "model"
    model_folder.mkdir()
    assert "model folder" in str(export.refusal(model_folder / "set", model_folder))
    full = tmp_path / "full"
    full.mkdir()
    (full / "part.json").write_text("[]")
    assert "has files" in str(export.refusal(full, model_folder))
    (tmp_path / "empty").mkdir()
    assert export.refusal(tmp_path / "empty", model_folder) is None
    assert export.refusal(tmp_path / "new", model_folder) is None


def test_the_working_set_has_a_file_per_type_with_records(tmp_path: Path) -> None:
    export.write(tmp_path, {"Part": [{"Name": "P1"}], "Site": []})
    assert sorted(p.name for p in tmp_path.iterdir()) == ["part.json"]
    assert files.read(MODEL, tmp_path).records["Part"] == [{"Name": "P1"}]


def test_the_manifest_is_written_and_read_back(tmp_path: Path) -> None:
    stated = manifest.Manifest(
        "local",
        "CM",
        "sql01",
        "SQL_Latin1_General_CP1_CI_AS",
        "2026-10-14T21:40:12",
        {"Part": 1, "Site": 0},
    )
    manifest.write(tmp_path, stated)
    assert manifest.read(tmp_path) == stated
    assert json.loads((tmp_path / "manifest.json").read_text())["taken_at"] == "2026-10-14T21:40:12"


def test_a_missing_or_unreadable_manifest_is_refused_naming_the_file(tmp_path: Path) -> None:
    with pytest.raises(files.Unreadable, match="manifest.json"):
        manifest.read(tmp_path)
    (tmp_path / "manifest.json").write_text("{not json")
    with pytest.raises(files.Unreadable, match="manifest.json"):
        manifest.read(tmp_path)
    (tmp_path / "manifest.json").write_text('{"database": "D"}')
    with pytest.raises(files.Unreadable, match="manifest.json"):
        manifest.read(tmp_path)


def test_a_reference_to_one_of_several_types_turns_back_into_the_name_and_its_type() -> None:
    attributes: dict[str, dict[str, Any]] = {
        "Copy": {"of": {"type": 1, "referenceType": ["Status", "Site"]}},
        "Status": {},
        "Site": {},
    }
    either = model.Model(Path("."), [{"name": n} for n in attributes], attributes)
    held = rows.Rows(
        {
            "copy": {
                "C1": {"of_status_id": None, "of_site_id": "Site A"},
                "C2": {"of_status_id": None, "of_site_id": None},
                "C3": {"of_status_id": "Shared", "of_site_id": None},
            },
            "status": {"Shared": {}},
            "site": {"Site A": {}, "Shared": {}},
        }
    )
    assert export.records_of(either, held)["Copy"] == [
        {"Name": "C1", "of": "Site A"},
        {"Name": "C2"},
        {"Name": "C3", "of": "Status: Shared"},
    ]
