"""The Features that name no design document."""

import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.api import moment
from cmkit.status import design
from cmkit.store import store

FIELD = "Custom.DesignDocument"
WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
)


def workspace(folder: Path, line: bool = True) -> settings_module.Settings:
    tracking = f'design_document_field = "{FIELD}"\n' if line else ""
    (folder / "settings.toml").write_text(WORKSPACE + tracking)
    store.create(folder)
    return settings_module.load(folder)


def loaded(folder: Path, fields: list[str] | None = None) -> None:
    """Record a work item load that read the fields given, the design field by default."""
    counts = {"read": {}, "new": {}, "fields": [FIELD] if fields is None else fields}
    with store.connect(folder) as db:
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run)"
            " VALUES ('work-items', '2026-10-24T10:00:00Z', '2026-10-24T10:01:00Z', ?, 0)",
            (json.dumps(counts),),
        )
        db.commit()


def item(
    folder: Path, number: int, kind: str, state: str, document: str | None, rev: int = 1
) -> None:
    with store.connect(folder) as db:
        db.execute(
            "INSERT INTO work_item (id, rev, type, title, state) VALUES (?,?,?,?,?)",
            (number, rev, kind, f"Title {number}", state),
        )
        if document is not None:
            db.execute(
                "INSERT OR REPLACE INTO work_item_field VALUES (?,?,?,?)",
                (number, FIELD, document, rev),
            )
        db.commit()


def listed(s: settings_module.Settings, folder: Path) -> list[dict[str, object]]:
    return design.features(s, folder).rows


def test_a_feature_naming_a_design_document_has_no_row(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    loaded(tmp_path)
    item(tmp_path, 217, "Feature", "Active", "SDD-14 rev B")
    assert listed(s, tmp_path) == []


def test_a_feature_with_none_or_spaces_alone_is_listed_with_its_title_and_state_in_id_order(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    loaded(tmp_path)
    item(tmp_path, 230, "Feature", "New", "   ")
    item(tmp_path, 217, "Feature", "Old state", None)
    item(tmp_path, 217, "Feature", "Approved", None, rev=2)
    assert listed(s, tmp_path) == [
        {"Feature": 217, "Title": "Title 217", "State": "Approved"},
        {"Feature": 230, "Title": "Title 230", "State": "New"},
    ]


def test_a_feature_in_a_withdrawn_state_is_not_listed_ignoring_capitals(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    loaded(tmp_path)
    item(tmp_path, 217, "Feature", "removed", None)
    assert listed(s, tmp_path) == []


def test_a_work_item_of_another_type_is_not_listed(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    loaded(tmp_path)
    item(tmp_path, 221, "Bug", "New", None)
    item(tmp_path, 220, "User Story", "New", None)
    assert listed(s, tmp_path) == []


def test_no_design_document_line_refuses_naming_the_line(tmp_path: Path) -> None:
    s = workspace(tmp_path, line=False)
    loaded(tmp_path)
    with pytest.raises(settings_module.SettingMissing, match="work_tracking.design_document_field"):
        listed(s, tmp_path)


def test_a_latest_load_that_did_not_read_the_field_refuses_saying_to_run_the_load(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    loaded(tmp_path, fields=[])
    with pytest.raises(design.NotRead, match="did not read Custom.DesignDocument; run cm record"):
        listed(s, tmp_path)


def test_no_work_item_load_refuses(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    with pytest.raises(moment.NoLoad):
        listed(s, tmp_path)


def test_of_two_loads_in_one_second_the_one_written_last_is_the_latest(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    loaded(tmp_path, fields=[])
    loaded(tmp_path)
    item(tmp_path, 217, "Feature", "Approved", None)
    assert [r["Feature"] for r in listed(s, tmp_path)] == [217]
