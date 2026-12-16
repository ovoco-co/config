"""cm workspace upgrade moves the store forward whole, or leaves it as it was."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from kitcore.migrations import Migration, Migrations

from cmkit import cli
from cmkit.store import store


def _later(fail: bool) -> Migrations[dict[int, int]]:
    """Return the kit's migrations with two more: one that adds a table, and one that may fail."""

    def add(db: sqlite3.Connection, _: dict[int, int]) -> None:
        db.execute("CREATE TABLE later_table (x INTEGER)")

    def last(db: sqlite3.Connection, _: dict[int, int]) -> None:
        db.execute("CREATE TABLE last_table (x INTEGER)")
        if fail:
            raise sqlite3.OperationalError("disk I/O error")

    items = [
        *store.MIGRATIONS.items,
        Migration(2, "later table", False, add),
        Migration(3, "last table", False, last),
    ]
    return Migrations(items, "cm-kit", "test")


def _state(folder: Path) -> tuple[int, set[str]]:
    with closing(sqlite3.connect(folder / "record.db")) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return version, tables


def test_a_failed_migration_leaves_the_store_at_its_format(
    isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cli.main(["record", "start"])
    monkeypatch.setattr(store, "MIGRATIONS", _later(fail=True))
    with pytest.raises(sqlite3.OperationalError):
        store.upgrade(isolated, dry_run=False)
    version, tables = _state(isolated)
    assert version == 1
    assert "later_table" not in tables and "last_table" not in tables


def test_an_upgrade_runs_every_migration(isolated: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cli.main(["record", "start"])
    monkeypatch.setattr(store, "MIGRATIONS", _later(fail=False))
    store.upgrade(isolated, dry_run=False)
    version, tables = _state(isolated)
    assert version == 3
    assert {"later_table", "last_table"} <= tables
