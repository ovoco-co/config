"""Joining an earlier workspace's store into the app's."""

import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

import pytest

from cmkit import cli
from cmkit.record import join
from cmkit.store import store
from tests.unit.status_store import loaded

EARLIER_SETTINGS = (
    '[workspace]\nname = "Proto"\nnetwork = "local"\n\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Other"\n\n'
    '[code]\nrepository = "Proto"\nintegration_branch = "DevMaster"\n'
)


def earlier(folder: Path) -> Path:
    """Make an earlier workspace whose store keys its control change by the branch alone."""
    folder.mkdir()
    (folder / "settings.toml").write_text(EARLIER_SETTINGS)
    store.create(folder)
    with sqlite3.connect(folder / store.STORE_FILE) as db:
        db.execute("DROP TABLE control_change")
        db.execute(
            "CREATE TABLE control_change (branch TEXT, controlled_from TEXT, decided_by TEXT,"
            " reason TEXT, recorded_at TEXT, plan TEXT, PRIMARY KEY (branch))"
        )
        db.execute(
            "INSERT INTO control_change (branch, controlled_from, decided_by)"
            " VALUES ('DevMaster', '2026-09-01', 'Proto Chief')"
        )
        db.execute(
            "INSERT INTO release_decision (tag, kind, decided_by)"
            " VALUES ('Release-8.1.0-ER-B1', 'baseline confirmed', 'Proto Chief')"
        )
        db.execute(
            "INSERT INTO load_run (id, loader, started, finished, counts, dry_run)"
            " VALUES (1, 'code', 'T0', 'T1', '{}', 0)"
        )
        db.execute(
            "INSERT INTO work_item_state_category (type, state, category)"
            " VALUES ('Bug', 'Active', 'Other')"
        )
    return folder


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def app(tmp_path: Path) -> Path:
    folder = tmp_path / "app"
    folder.mkdir()
    loaded(folder)
    with sqlite3.connect(folder / store.STORE_FILE) as db:
        db.execute(
            "INSERT OR REPLACE INTO work_item_state_category (type, state, category)"
            " VALUES ('Bug', 'Active', 'InProgress')"
        )
        db.execute(
            "INSERT INTO control_change (repository, branch, controlled_from, decided_by)"
            " VALUES ('Example-Project', 'DevMaster', '2026-10-01', 'Chief')"
        )
    return folder


def test_join_copies_the_records_and_gives_a_decision_its_repository(tmp_path: Path) -> None:
    folder = app(tmp_path)
    old = earlier(tmp_path / "old")
    before = digest(old / store.STORE_FILE)
    result = join.join(folder, old, "2026-11-15T10:00:00Z", dry_run=False)
    with store.connect(folder) as db:
        changes = db.execute(
            "SELECT repository, branch, controlled_from FROM control_change ORDER BY repository"
        ).fetchall()
        decision = db.execute("SELECT decided_by FROM release_decision").fetchall()
        runs = db.execute("SELECT loader, started FROM load_run WHERE started = 'T0'").fetchall()
        category = db.execute(
            "SELECT category FROM work_item_state_category WHERE type = 'Bug' AND state = 'Active'"
        ).fetchall()
    assert changes == [
        ("Example-Project", "DevMaster", "2026-10-01"),
        ("Proto", "DevMaster", "2026-09-01"),
    ]
    assert decision == [("Proto Chief",)]
    assert runs == [("code", "T0")]
    assert category == [("InProgress",)]
    assert result.copied["control_change"] == 1 and result.copied["load_run"] == 1
    assert result.left_out == [("work_item_state_category", "Bug, Active")]
    assert digest(old / store.STORE_FILE) == before
    assert result.evidence is not None
    body = json.loads(result.evidence.read_text())
    assert body["earlier"] == str(old) and body["left_out"] == [
        {"record_type": "work_item_state_category", "key": "Bug, Active"}
    ]


def test_a_store_assigned_number_takes_the_next_number_of_the_apps_store(tmp_path: Path) -> None:
    folder = app(tmp_path)
    with store.connect(folder) as db:
        highest = db.execute("SELECT MAX(id) FROM load_run").fetchone()[0]
    join.join(folder, earlier(tmp_path / "old"), "2026-11-15T10:00:00Z", dry_run=False)
    with store.connect(folder) as db:
        assert db.execute("SELECT id FROM load_run WHERE started = 'T0'").fetchone()[0] > highest


def test_a_record_present_with_the_same_values_is_kept_once(tmp_path: Path) -> None:
    folder = app(tmp_path)
    old = earlier(tmp_path / "old")
    join.join(folder, old, "2026-11-15T10:00:00Z", dry_run=False)
    again = join.join(folder, old, "2026-11-15T11:00:00Z", dry_run=False)
    assert again.copied.get("control_change", 0) == 0
    assert again.same["control_change"] == 1


def test_a_dry_run_writes_nothing(tmp_path: Path) -> None:
    folder = app(tmp_path)
    before = digest(folder / store.STORE_FILE)
    result = join.join(folder, earlier(tmp_path / "old"), "2026-11-15T10:00:00Z", dry_run=True)
    assert digest(folder / store.STORE_FILE) == before
    assert result.evidence is None and result.copied["control_change"] == 1
    assert not list(folder.glob("output/**/record-join-*"))


def test_a_project_workspace_with_no_store_is_refused(tmp_path: Path) -> None:
    folder = app(tmp_path)
    (tmp_path / "empty").mkdir()
    with pytest.raises(join.Refused, match=r"^No record store in .*empty; give the project"):
        join.join(folder, tmp_path / "empty", "T", dry_run=True)


def test_record_join_reports_the_counts(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = app(tmp_path)
    old = earlier(tmp_path / "old")
    code = cli.main(["--workspace", str(folder), "record", "join", str(old), "--dry-run"])
    out = capsys.readouterr().out
    assert code == 0
    assert "control_change: 1 copied" in out
    assert "Left out: work_item_state_category Bug, Active" in out
    assert out.rstrip().endswith("Dry run: nothing written")


def test_an_earlier_sheets_lines_follow_the_apps_and_fit_the_earlier_default_repository(
    tmp_path: Path,
) -> None:
    folder = app(tmp_path)
    old = earlier(tmp_path / "old")
    with sqlite3.connect(folder / store.STORE_FILE) as db:
        db.execute("INSERT INTO component_map VALUES (1, 'app/*', 'App', NULL)")
    with sqlite3.connect(old / store.STORE_FILE) as db:
        db.execute("INSERT INTO component_map VALUES (1, 'source_code/*', 'Proto View', NULL)")
    result = join.join(folder, old, "2026-11-15T10:00:00Z", dry_run=False)
    with store.connect(folder) as db:
        rows = db.execute("SELECT * FROM component_map ORDER BY position").fetchall()
    assert rows == [(1, "app/*", "App", None), (2, "source_code/*", "Proto View", "Proto")]
    assert result.copied["component_map"] == 1 and result.left_out == [
        ("work_item_state_category", "Bug, Active")
    ]


def test_a_sheets_line_present_with_the_same_values_is_kept_once(tmp_path: Path) -> None:
    folder = app(tmp_path)
    old = earlier(tmp_path / "old")
    with sqlite3.connect(old / store.STORE_FILE) as db:
        db.execute("INSERT INTO component_map VALUES (1, 'source_code/*', 'Proto View', NULL)")
    join.join(folder, old, "2026-11-15T10:00:00Z", dry_run=False)
    again = join.join(folder, old, "2026-11-15T11:00:00Z", dry_run=False)
    with store.connect(folder) as db:
        lines = db.execute("SELECT COUNT(*) FROM component_map").fetchone()[0]
    assert lines == 1
    assert again.copied.get("component_map", 0) == 0 and again.same["component_map"] == 1


def test_the_join_closes_each_store_it_opened_and_removes_its_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = app(tmp_path)
    old = earlier(tmp_path / "old")
    opened: list[sqlite3.Connection] = []
    real = store.connect

    def counted(where: Path, timeout: float = 30.0) -> sqlite3.Connection:
        db = real(where, timeout)
        opened.append(db)
        return db

    monkeypatch.setattr(store, "connect", counted)
    join.join(folder, old, "2026-11-15T10:00:00Z", dry_run=True)
    assert opened
    for db in opened:
        with pytest.raises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")
    assert not list((folder / "output").glob("join-*"))


def test_a_copy_the_join_cannot_remove_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = app(tmp_path)
    old = earlier(tmp_path / "old")

    def refused(path: Path, ignore_errors: bool = False) -> None:
        raise PermissionError(32, "in use", str(path))

    monkeypatch.setattr(shutil, "rmtree", refused)
    result = join.join(folder, old, "2026-11-15T10:00:00Z", dry_run=True)
    assert result.left_behind is not None and result.left_behind.name == "join-20261115T100000Z"
    assert f"Remove {result.left_behind}; the join could not" in join.text(result, True, folder)
