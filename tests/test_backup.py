"""A workspace backup is whole, or it is not there."""

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

import pytest
from kitcore import backup


def _store(folder: Path) -> Path:
    path = folder / "record.db"
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE t (x INTEGER)")
        db.execute("INSERT INTO t VALUES (1)")
        db.commit()
    return path


def test_a_backup_copies_the_store_and_the_files_beside_it(isolated: Path) -> None:
    store = _store(isolated)
    (isolated / "settings.toml").write_text("format = 1\n", encoding="utf-8")
    made = backup.backup(store, [isolated / "settings.toml"], isolated / "backups", datetime.now())
    assert (made / "record.db").is_file()
    assert (made / "settings.toml").is_file()


def test_a_failed_backup_leaves_no_folder(isolated: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    store = _store(isolated)
    (isolated / "settings.toml").write_text("format = 1\n", encoding="utf-8")

    def full_disk(*_: object, **__: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(backup.shutil, "copy2", full_disk)
    with pytest.raises(OSError):
        backup.backup(store, [isolated / "settings.toml"], isolated / "backups", datetime.now())
    assert list((isolated / "backups").iterdir()) == []
