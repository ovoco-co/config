"""The walk names tags that fit no release type, and each repository may name its approvers."""

import sqlite3
from pathlib import Path

import pytest

from cmkit import settings
from cmkit.change import listing
from cmkit.record import walk
from cmkit.store import store
from tests.unit.status_store import FR, TYPES, WORKSPACE, loaded

TOKEN = {"CM_TOKEN": "a-token"}
TABLES = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "P"\n'
    'approvers = ["Pat Lee"]\n'
    '[code]\ndefault = "Planner"\n'
    '[code.repositories."Planner"]\nintegration_branch = "dev"\napprovers = ["Kim Roe"]\n'
    '[code.repositories."Tools"]\nintegration_branch = "tools-dev"\n'
)


def tagged(folder: Path, types: str = TYPES) -> None:
    loaded(folder, tags=True, workspace=WORKSPACE + types)
    (folder / "output" / "manual").mkdir(parents=True, exist_ok=True)
    (folder / "output" / "manual" / "Manual.md").write_text("# Manual\n")


def add_tag(folder: Path, name: str) -> None:
    with sqlite3.connect(folder / "record.db") as db:
        row = db.execute("SELECT * FROM tag WHERE name = ?", (FR,)).fetchone()
        columns = [c[1] for c in db.execute("PRAGMA table_info(tag)")]
        values = dict(zip(columns, row, strict=True))
        values["name"] = name
        marks = ", ".join("?" for _ in columns)
        db.execute(
            f"INSERT INTO tag ({', '.join(columns)}) VALUES ({marks})", list(values.values())
        )


def tag_step(folder: Path) -> walk.State:
    return next(found for step, found in walk.walk(folder, TOKEN).steps if step.key == "S21")


def test_a_tag_that_fits_no_type_is_a_finding(tmp_path: Path) -> None:
    tagged(tmp_path)
    add_tag(tmp_path, "PI-71")
    found = tag_step(tmp_path)
    assert found.state == walk.FINDINGS
    assert found.findings == "2 tags fit no release type: PI-71, scratch"


def test_tags_that_fit_a_type_leave_the_step_done(tmp_path: Path) -> None:
    tagged(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("DELETE FROM tag WHERE name = 'scratch'")
    assert tag_step(tmp_path).state == walk.DONE


def test_without_release_types_the_step_is_as_before(tmp_path: Path) -> None:
    tagged(tmp_path, types="")
    add_tag(tmp_path, "PI-71")
    assert tag_step(tmp_path).state == walk.DONE


def load(tmp_path: Path, body: str = TABLES) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(body)
    return settings.load(tmp_path)


def test_a_repositorys_approvers_line_is_read(tmp_path: Path) -> None:
    found = load(tmp_path)
    assert found.approvers == ["Kim Roe"]
    assert found.as_code("Planner").approvers == ["Kim Roe"]


def test_a_table_without_approvers_uses_the_work_tracking_line(tmp_path: Path) -> None:
    assert load(tmp_path).as_code("Tools").approvers == ["Pat Lee"]


def test_an_approval_counts_on_the_branch_of_the_approvers_repository(tmp_path: Path) -> None:
    found = load(tmp_path)
    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO work_item_state (work_item_id, rev, state, changed_by, changed_at)"
            " VALUES (7, 1, 'Approved', 'Kim Roe', '2026-10-01')"
        )
        on_planner = listing.approved(db, found.as_code("Planner"))
        on_tools = listing.approved(db, found.as_code("Tools"))
    assert 7 in on_planner
    assert 7 not in on_tools


def test_approver_group_in_a_repository_table_is_refused(tmp_path: Path) -> None:
    body = TABLES.replace('approvers = ["Kim Roe"]', 'approver_group = "Planner Owners"')
    with pytest.raises(settings.BadSettingsFile) as caught:
        load(tmp_path, body)
    assert str(caught.value) == (
        "Settings file code.repositories.Planner.approver_group: the approval group is one for"
        " the project; give it on work_tracking.approver_group"
    )
