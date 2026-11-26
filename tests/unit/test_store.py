import sqlite3
from pathlib import Path

import pytest

from cmkit.store import store, types


def test_create_makes_record_db_with_one_table_per_type(tmp_path: Path) -> None:
    result = store.create(tmp_path)
    assert result == store.Created(len(types.RECORD_TYPES))
    with sqlite3.connect(tmp_path / "record.db") as db:
        tables = {r[0] for r in db.execute("select name from sqlite_master where type='table'")}
    assert {"work_item", "work_item_state", "load_run"} <= tables


def test_create_on_an_existing_store_returns_existed_and_changes_nothing(tmp_path: Path) -> None:
    store.create(tmp_path)
    before = (tmp_path / "record.db").read_bytes()
    assert store.create(tmp_path) == store.Existed()
    assert (tmp_path / "record.db").read_bytes() == before


def test_status_returns_the_count_per_type(tmp_path: Path) -> None:
    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "insert into load_run (loader, started, finished, counts, dry_run)"
            " values ('x','a','b','{}',0)"
        )
    assert store.status(tmp_path) == {**{t.name: 0 for t in types.RECORD_TYPES}, "load_run": 1}


def test_connect_on_a_missing_store_raises_no_store_naming_the_path(tmp_path: Path) -> None:
    with pytest.raises(store.NoStore) as caught:
        store.connect(tmp_path)
    assert str(tmp_path / "record.db") in str(caught.value)


def test_connect_on_a_file_that_is_not_a_store_raises_not_a_store(tmp_path: Path) -> None:
    (tmp_path / "record.db").write_text("not a database")
    with pytest.raises(store.NotAStore):
        store.connect(tmp_path)


def test_a_store_in_use_by_another_writer_raises_store_busy(tmp_path: Path) -> None:
    store.create(tmp_path)
    other = sqlite3.connect(tmp_path / "record.db")
    other.execute("begin immediate")
    try:
        with pytest.raises(store.StoreBusy):
            with store.connect(tmp_path, timeout=0.2) as db:
                db.execute("begin immediate")
    finally:
        other.rollback()
        other.close()


def test_respell_writes_the_settings_files_spelling_on_rows_in_other_capitals_alone(
    tmp_path: Path,
) -> None:
    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        db.executemany(
            "INSERT INTO tag (name, repository, commit_id) VALUES (?,?,?)",
            [
                ("1.0", "example-project", "a"),
                ("2.0", "History", "b"),
                ("3.0", "EXAMPLE-project", "c"),
            ],
        )
        store.respell(db, "tag", "Example-Project")
        held = db.execute("SELECT name, repository FROM tag ORDER BY name").fetchall()
    assert held == [("1.0", "Example-Project"), ("2.0", "History"), ("3.0", "Example-Project")]


ADDED = {
    "work_item": {"iteration_path"},
    "pull_request": {"last_push_at", "dod_checked", "dod_open", "dod_unit_test"},
    "pull_request_vote": {"voted_at", "voted_for"},
    "commit_file": {"lines_added", "lines_removed"},
    "commit_scan": {"counted"},
    "change_request": {"category"},
}


def columns(folder: Path, table: str) -> set[str]:
    with sqlite3.connect(folder / "record.db") as db:
        return {r[1] for r in db.execute(f'PRAGMA table_info("{table}")')}


def test_a_new_store_has_the_fields_added_since_it_was_first_made(tmp_path: Path) -> None:
    store.create(tmp_path)
    for table, fields in ADDED.items():
        assert fields <= columns(tmp_path, table), table


def test_create_adds_the_fields_added_since_to_an_earlier_store_and_keeps_its_rows(
    tmp_path: Path,
) -> None:
    store.create(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        for table, fields in ADDED.items():
            for field in fields & columns(tmp_path, table):
                db.execute(f'ALTER TABLE "{table}" DROP COLUMN {field}')
        db.execute("INSERT INTO work_item (id, rev, type, title) VALUES (7, 1, 'Bug', 'Kept')")
    store.create(tmp_path)
    for table, fields in ADDED.items():
        assert fields <= columns(tmp_path, table), table
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("SELECT title, iteration_path FROM work_item").fetchall() == [
            ("Kept", None)
        ]


def test_a_command_waits_thirty_seconds_for_another_runs_write() -> None:
    import inspect

    assert inspect.signature(store.connect).parameters["timeout"].default == 30.0


def test_create_on_a_store_that_lacks_a_column_adds_it_and_counts_it(tmp_path: Path) -> None:
    import sqlite3

    store.create(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("ALTER TABLE transfer DROP COLUMN received_by")
    result = store.create(tmp_path)
    assert isinstance(result, store.Existed) and (result.added, result.columns) == (0, 1)


def test_a_connection_is_closed_when_its_block_ends(tmp_path: Path) -> None:
    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("SELECT 1")
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        db.execute("SELECT 1")
    (tmp_path / "record.db").unlink()
