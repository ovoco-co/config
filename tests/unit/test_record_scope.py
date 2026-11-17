"""The project scope of a report."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit import settings
from cmkit.record import store
from tests.unit.test_settings_join import _joined
from tests.unit.test_settings_projects import PROTO


@pytest.fixture(autouse=True)
def unscoped() -> Iterator[None]:
    yield
    store.scope(None)


def two_projects(folder: Path) -> None:
    """Make a store with records of the repository Proto and of Data-Viewer."""
    store.create(folder)
    with sqlite3.connect(folder / store.STORE_FILE) as db:
        db.executemany(
            'INSERT INTO "commit" (id, repository, branch) VALUES (?,?,?)',
            [("a1", "Proto", "DevMaster"), ("b2", "Data-Viewer", "Data-Viewer-Dev")],
        )
        db.executemany(
            "INSERT INTO pull_request (id, repository, status) VALUES (?,?,'completed')",
            [(1, "Proto"), (2, "Data-Viewer")],
        )
        db.executemany(
            "INSERT INTO pull_request_vote (pull_request_id, reviewer, vote) VALUES (?,?,10)",
            [(1, "Lead"), (2, "Lead")],
        )
        db.executemany(
            "INSERT INTO work_item (id, rev, area_path) VALUES (?,1,?)",
            [(10, "Proto"), (11, "Proto\\Team"), (20, "CM-System\\Data-Viewer"), (30, "Protocol")],
        )
        db.executemany(
            "INSERT INTO tag (name, repository, commit_id) VALUES (?,?,?)",
            [("Release-8", "Proto", "a1"), ("Release-3", "Data-Viewer", "b2")],
        )
        db.executemany(
            "INSERT INTO tag_commit (tag, commit_id) VALUES (?,?)",
            [("Release-8", "a1"), ("Release-3", "b2")],
        )
        db.executemany(
            "INSERT INTO control_change (repository, branch, controlled_from) VALUES (?,?,?)",
            [("Proto", "DevMaster", "2026-10-01"), ("CM-System", "DevMaster", "2026-10-02")],
        )
        db.executemany(
            "INSERT INTO iteration (path) VALUES (?)", [("Proto\\Sprint 1",), ("CM-System\\PI 1",)]
        )


def test_a_scoped_store_shows_only_the_projects_records(tmp_path: Path) -> None:
    two_projects(tmp_path)
    store.scope(store.Scope("Proto", ("Proto",)))
    with store.connect(tmp_path) as db:
        assert db.execute('SELECT id FROM "commit"').fetchall() == [("a1",)]
        assert db.execute("SELECT id FROM pull_request").fetchall() == [(1,)]
        assert db.execute("SELECT pull_request_id FROM pull_request_vote").fetchall() == [(1,)]
        assert db.execute("SELECT id FROM work_item ORDER BY id").fetchall() == [(10,), (11,)]
        assert db.execute("SELECT name FROM tag").fetchall() == [("Release-8",)]
        assert db.execute("SELECT tag FROM tag_commit").fetchall() == [("Release-8",)]
        assert db.execute("SELECT controlled_from FROM control_change").fetchall() == [
            ("2026-10-01",)
        ]
        assert db.execute("SELECT path FROM iteration").fetchall() == [("Proto\\Sprint 1",)]


def test_with_no_scope_the_store_shows_every_record(tmp_path: Path) -> None:
    two_projects(tmp_path)
    with store.connect(tmp_path) as db:
        assert db.execute('SELECT COUNT(*) FROM "commit"').fetchone() == (2,)


def test_a_write_to_a_scoped_store_is_refused_naming_the_option(tmp_path: Path) -> None:
    two_projects(tmp_path)
    store.scope(store.Scope("Proto", ("Proto",)))
    with pytest.raises(store.ScopedWrite, match=r"^--project is for reports"):
        with store.connect(tmp_path) as db:
            db.execute("DELETE FROM work_item")


def test_a_write_of_many_rows_to_a_scoped_store_is_refused_naming_the_option(
    tmp_path: Path,
) -> None:
    two_projects(tmp_path)
    store.scope(store.Scope("Proto", ("Proto",)))
    with pytest.raises(store.ScopedWrite, match=r"^--project is for reports"):
        with store.connect(tmp_path) as db:
            db.executemany("DELETE FROM work_item WHERE id = ?", [(1,), (2,)])


def test_the_settings_within_a_project_list_its_repositories_alone(tmp_path: Path) -> None:
    found = _joined(tmp_path, app=PROTO).within("Proto")
    assert [r for r, _ in found.repositories()] == ["Proto"]
    assert found.project == "Proto"


def test_a_project_no_repository_is_in_is_refused(tmp_path: Path) -> None:
    with pytest.raises(
        settings.SettingMissing,
        match=r"^No repository the settings list is in the project Elsewhere$",
    ):
        _joined(tmp_path, app=PROTO).within("Elsewhere")


def run(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    from cmkit import cli

    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_record_status_with_project_counts_that_projects_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import json

    from tests.unit.status_store import loaded, stray_commit

    loaded(tmp_path)
    stray_commit(tmp_path, "9" * 40, "elsewhere-dev", "Elsewhere")
    _, out, _ = run(tmp_path, capsys, "--json", "record", "status")
    every = json.loads(out)["commit"]
    code, out, _ = run(
        tmp_path, capsys, "--json", "--project", "Example-Project", "record", "status"
    )
    assert code == 0 and json.loads(out)["commit"] == every - 1


def test_a_project_the_settings_do_not_list_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit.status_store import loaded

    loaded(tmp_path)
    code, _, err = run(tmp_path, capsys, "--project", "Nowhere", "record", "status")
    assert (code, err.strip()) == (2, "No repository the settings list is in the project Nowhere")


def test_a_command_that_writes_the_store_refuses_project(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit.status_store import loaded

    loaded(tmp_path)
    code, _, err = run(
        tmp_path,
        capsys,
        "--project",
        "Example-Project",
        "governance",
        "control",
        "2026-10-01",
        "--by",
        "Chief",
        "--reason",
        "Start",
    )
    assert code == 2 and err.startswith("--project is for reports")


def test_change_list_runs_under_project_and_notes_its_flags(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit.status_store import loaded

    loaded(tmp_path)
    every, listed, _ = run(tmp_path, capsys, "change", "list")
    code, out, err = run(tmp_path, capsys, "--project", "Example-Project", "change", "list")
    assert (code, out, err) == (every, listed, "")
