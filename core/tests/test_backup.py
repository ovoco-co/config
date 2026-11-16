import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from kitcore.backup import backup

AT = datetime(2026, 11, 16, 9, 30, 5)


def _store(path: Path) -> None:
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE item (id INTEGER PRIMARY KEY, name TEXT)")
        db.execute("INSERT INTO item (name) VALUES ('one'), ('two')")
        db.execute("PRAGMA user_version = 2")
        db.commit()


def test_a_backup_copies_the_store_and_the_files_beside_it(tmp_path: Path) -> None:
    store = tmp_path / "record.db"
    _store(store)
    settings = tmp_path / "settings.toml"
    settings.write_text("format = 2\n", encoding="utf-8")
    folder = backup(store, [settings, tmp_path / "absent.toml"], tmp_path / "backups", AT)
    assert folder == tmp_path / "backups" / "20261116-093005"
    with closing(sqlite3.connect(folder / "record.db")) as db:
        assert db.execute("SELECT name FROM item ORDER BY id").fetchall() == [("one",), ("two",)]
        assert db.execute("PRAGMA user_version").fetchone()[0] == 2
    assert (folder / "settings.toml").read_text(encoding="utf-8") == "format = 2\n"
    assert not (folder / "absent.toml").exists()


def test_two_backups_in_one_second_go_to_two_folders(tmp_path: Path) -> None:
    store = tmp_path / "record.db"
    _store(store)
    first = backup(store, [], tmp_path / "backups", AT)
    second = backup(store, [], tmp_path / "backups", AT)
    assert first != second
    assert second.name == "20261116-093005-2"
    assert (first / "record.db").is_file() and (second / "record.db").is_file()


def test_a_backup_copied_over_the_store_restores_it(tmp_path: Path) -> None:
    store = tmp_path / "record.db"
    _store(store)
    folder = backup(store, [], tmp_path / "backups", AT)
    with closing(sqlite3.connect(store)) as db:
        db.execute("DROP TABLE item")
        db.commit()
    (folder / "record.db").replace(store)
    with closing(sqlite3.connect(store)) as db:
        assert db.execute("SELECT COUNT(*) FROM item").fetchone()[0] == 2
