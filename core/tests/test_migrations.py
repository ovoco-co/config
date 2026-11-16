import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from kitcore.migrations import TABLE, Migration, Migrations


def _first(db: sqlite3.Connection, _: object) -> None:
    db.execute("CREATE TABLE IF NOT EXISTS item (id INTEGER PRIMARY KEY, name TEXT)")


def _second(db: sqlite3.Connection, _: object) -> None:
    have = {r[1] for r in db.execute("PRAGMA table_info(item)")}
    if "size" not in have:
        db.execute("ALTER TABLE item ADD COLUMN size INTEGER")


def _third(db: sqlite3.Connection, _: object) -> None:
    db.execute("UPDATE item SET size = 0 WHERE size IS NULL")


LIST: Migrations[object] = Migrations(
    [
        Migration(1, "item table", True, _first),
        Migration(2, "item size", True, _second),
        Migration(3, "sizes filled", False, _third),
    ],
    "a-kit",
    "1.2.0",
)


def _store(path: Path, version: int = 0) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    if version:
        _first(db, None)
        db.execute("INSERT INTO item (name) VALUES ('one')")
        db.execute(f"PRAGMA user_version = {version}")
        db.commit()
    return db


def test_the_latest_format_is_the_last_migrations_number() -> None:
    assert LIST.latest == 3


def test_a_list_with_a_gap_in_its_numbers_is_refused() -> None:
    with pytest.raises(ValueError, match="numbered 1, 2, 3"):
        Migrations([Migration(1, "a", True, _first), Migration(3, "c", True, _third)], "k", "1")


def test_a_store_of_format_one_has_the_later_migrations_pending(tmp_path: Path) -> None:
    with closing(_store(tmp_path / "s.db", 1)) as db:
        assert LIST.format_of(db) == 1
        assert [m.number for m in LIST.pending(db)] == [2, 3]


def test_apply_runs_the_pending_migrations_in_order_and_records_each(tmp_path: Path) -> None:
    with closing(_store(tmp_path / "s.db", 1)) as db:
        ran = LIST.apply(db, None, at="2026-11-16 09:00")
        assert [m.number for m in ran] == [2, 3]
        assert db.execute("PRAGMA user_version").fetchone()[0] == 3
        rows = db.execute(
            f"SELECT number, name, kit, applied FROM {TABLE} ORDER BY number"
        ).fetchall()
        assert rows == [
            (1, "item table", None, None),
            (2, "item size", "a-kit 1.2.0", "2026-11-16 09:00"),
            (3, "sizes filled", "a-kit 1.2.0", "2026-11-16 09:00"),
        ]
        assert db.execute("SELECT name, size FROM item").fetchall() == [("one", 0)]
        assert LIST.pending(db) == []
        assert LIST.apply(db, None, at="later") == []


def test_a_migration_that_fails_leaves_the_store_as_that_migration_found_it(
    tmp_path: Path,
) -> None:
    def broken(db: sqlite3.Connection, _: object) -> None:
        db.execute("UPDATE item SET size = 5")
        db.execute("CREATE TABLE other (id INTEGER)")
        raise RuntimeError("stopped")

    failing: Migrations[object] = Migrations(
        [
            Migration(1, "item table", True, _first),
            Migration(2, "item size", True, _second),
            Migration(3, "broken", False, broken),
        ],
        "a-kit",
        "1.2.0",
    )
    with closing(_store(tmp_path / "s.db", 1)) as db:
        with pytest.raises(RuntimeError, match="stopped"):
            failing.apply(db, None, at="now")
        assert db.execute("PRAGMA user_version").fetchone()[0] == 2
        assert db.execute("SELECT size FROM item").fetchall() == [(None,)]
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "other" not in tables
        assert [m.number for m in failing.pending(db)] == [3]


def test_each_migration_run_twice_leaves_the_store_as_one_run_left_it(tmp_path: Path) -> None:
    with closing(_store(tmp_path / "s.db", 1)) as db:
        LIST.apply(db, None, at="now")
        before = list(db.iterdump())
        for migration in LIST.items:
            migration.run(db, None)
        db.commit()
        assert list(db.iterdump()) == before


def test_record_all_marks_a_new_store_at_the_latest_format(tmp_path: Path) -> None:
    with closing(_store(tmp_path / "s.db")) as db:
        _first(db, None)
        LIST.record_all(db, at="now")
        assert db.execute("PRAGMA user_version").fetchone()[0] == 3
        assert db.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0] == 3
        assert LIST.pending(db) == []


def test_a_migration_that_would_change_nothing_does_not_wait(tmp_path: Path) -> None:
    def never(db: sqlite3.Connection) -> bool:
        return False

    quiet: Migrations[object] = Migrations(
        [
            Migration(1, "item table", True, _first),
            Migration(2, "sizes filled", False, _third, needed=never),
        ],
        "a-kit",
        "1.2.0",
    )
    with closing(_store(tmp_path / "s.db", 1)) as db:
        assert [m.number for m in quiet.pending(db)] == [2]
        assert quiet.waiting(db) == []
        assert [m.number for m in LIST.waiting(db)] == [3]


def test_apply_inside_the_callers_transaction_leaves_the_commit_to_the_caller(
    tmp_path: Path,
) -> None:
    with closing(_store(tmp_path / "s.db", 1)) as db:
        db.execute("BEGIN IMMEDIATE")
        LIST.apply(db, None, at="now", own_transactions=False)
        assert db.execute("PRAGMA user_version").fetchone()[0] == 3
        db.rollback()
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1


def test_a_migration_counts_what_it_changed_under_its_own_number(tmp_path: Path) -> None:
    def counting(db: sqlite3.Connection, counts: dict[int, int]) -> None:
        counts[2] = counts.get(2, 0) + 4

    counted: Migrations[dict[int, int]] = Migrations(
        [
            Migration(1, "item table", True, lambda db, _: _first(db, None)),
            Migration(2, "counted", False, counting, counted="rows changed"),
        ],
        "a-kit",
        "1.2.0",
    )
    counts: dict[int, int] = {}
    with closing(_store(tmp_path / "s.db", 1)) as db:
        counted.apply(db, counts, at="now")
    assert counts == {2: 4}
    assert counted.items[1].counted == "rows changed"
