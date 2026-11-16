"""The store's format number, its migrations, the lock, the backup, and cm workspace upgrade."""

import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from cmkit import cli
from cmkit import workspace as workspace_module
from cmkit.record import store
from tests.unit.status_store import WORKSPACE

LATEST = store.MIGRATIONS.latest


def format_one(folder: Path) -> None:
    """Make a store as the kit before migrations left it: format 1 and no migration table."""
    store.create(folder)
    with closing(sqlite3.connect(folder / "record.db")) as db:
        db.execute("DROP TABLE kit_migration")
        db.execute("PRAGMA user_version = 1")
        db.execute("INSERT INTO work_item (id, rev, type, title) VALUES (7, 1, 'Bug', 'Kept')")
        db.commit()


def digest(folder: Path) -> str:
    return hashlib.sha256((folder / "record.db").read_bytes()).hexdigest()


def run(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    settings = folder / "settings.toml"
    if not settings.exists():
        settings.write_text(WORKSPACE, encoding="utf-8")
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *argv])
    seen = capsys.readouterr()
    return code, seen.out, seen.err


def backups(folder: Path) -> list[Path]:
    found = folder / "backups"
    return sorted(found.iterdir()) if found.is_dir() else []


def test_the_store_format_is_the_last_migration_and_the_workspace_formats_name_it() -> None:
    assert [m.number for m in store.MIGRATIONS.items] == list(range(1, LATEST + 1))
    assert LATEST >= 2
    assert store.FORMATS.latest("store") == LATEST
    assert not store.MIGRATIONS.items[1].adds_only


def test_a_new_store_is_made_at_the_latest_format_with_each_migration_recorded(
    tmp_path: Path,
) -> None:
    store.create(tmp_path)
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == LATEST
        numbers = [r[0] for r in db.execute("SELECT number FROM kit_migration ORDER BY number")]
    assert numbers == list(range(1, LATEST + 1))
    assert backups(tmp_path) == []


def test_a_store_of_an_earlier_format_opens_and_reads(tmp_path: Path) -> None:
    format_one(tmp_path)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT title FROM work_item").fetchall() == [("Kept",)]


def test_a_store_of_a_later_format_is_refused_naming_the_kit_and_left_as_it_was(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store.create(tmp_path)
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        db.execute(f"PRAGMA user_version = {LATEST + 1}")
    before = digest(tmp_path)
    with pytest.raises(store.LaterStore, match=f"is format {LATEST + 1}; cm-kit"):
        store.connect(tmp_path)
    code, _, err = run(tmp_path, capsys, "record", "status")
    assert code == 2 and "Install the cm-kit release that wrote it" in err
    assert digest(tmp_path) == before


def test_record_create_leaves_the_keys_a_pending_migration_would_change(tmp_path: Path) -> None:
    format_one(tmp_path)
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        db.execute("ALTER TABLE control_commit RENAME TO held")
        db.execute(
            "CREATE TABLE control_commit (branch TEXT, commit_id TEXT, decided_by TEXT,"
            " reason TEXT, recorded_at TEXT, kind TEXT, tag TEXT, audit TEXT, plan TEXT,"
            " repository TEXT, PRIMARY KEY (branch))"
        )
        db.execute("DROP TABLE held")
        db.commit()
    result = store.create(tmp_path)
    assert isinstance(result, store.Existed) and result.waiting
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
        keyed = [r[1] for r in db.execute("PRAGMA table_info(control_commit)") if r[5]]
    assert keyed == ["branch"]


def test_record_create_adds_a_missing_column_after_a_backup(tmp_path: Path) -> None:
    store.create(tmp_path)
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        db.execute("ALTER TABLE transfer DROP COLUMN received_by")
        db.commit()
    result = store.create(tmp_path)
    assert isinstance(result, store.Existed) and result.columns == 1
    assert result.backup is not None and result.backup in backups(tmp_path)
    with closing(sqlite3.connect(result.backup / "record.db")) as db:
        have = {r[1] for r in db.execute("PRAGMA table_info(transfer)")}
    assert "received_by" not in have


def test_record_create_with_nothing_to_change_makes_no_backup(tmp_path: Path) -> None:
    store.create(tmp_path)
    assert store.create(tmp_path) == store.Existed()
    assert backups(tmp_path) == []


def test_a_dry_run_lists_the_pending_migrations_and_leaves_the_workspace_as_it_was(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    format_one(tmp_path)
    before = digest(tmp_path)
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade", "--dry-run")
    assert code == 0
    assert f"record.db is format 1; cm-kit writes format {LATEST}" in out
    assert "Would run migration 2, later keys, which changes tables" in out
    assert "Dry run: nothing changed" in out
    assert digest(tmp_path) == before and backups(tmp_path) == []


def test_upgrade_backs_up_then_moves_the_store_to_the_latest_format(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    format_one(tmp_path)
    (tmp_path / "settings.toml").write_text(WORKSPACE, encoding="utf-8")
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        before = list(db.iterdump())
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 0
    [folder] = backups(tmp_path)
    assert f"Backed up to {folder}" in out
    assert "Ran migration 2, later keys" in out
    assert f"record.db is format {LATEST}" in out
    with closing(sqlite3.connect(folder / "record.db")) as db:
        assert list(db.iterdump()) == before
    assert (folder / "settings.toml").is_file()
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == LATEST
        rows = db.execute("SELECT number, kit FROM kit_migration ORDER BY number").fetchall()
        assert rows[0] == (1, None) and rows[1][1].startswith("cm-kit ")
        assert db.execute("SELECT title FROM work_item").fetchall() == [("Kept",)]
    code, out, _ = run(tmp_path, capsys, "record", "create")
    assert (code, out.strip()) == (0, "record.db exists; nothing changed")


def test_upgrade_with_nothing_pending_says_so_and_makes_no_backup(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store.create(tmp_path)
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert (code, out.strip()) == (
        0,
        f"record.db is format {LATEST}, the latest; nothing to upgrade",
    )
    assert backups(tmp_path) == []


def test_upgrade_with_no_store_names_the_command_that_makes_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 2 and "run cm record create" in err


def test_a_backup_restored_over_the_store_opens_and_reads(tmp_path: Path) -> None:
    format_one(tmp_path)
    result = store.upgrade(tmp_path, dry_run=False)
    assert result.backup is not None
    (result.backup / "record.db").replace(tmp_path / "record.db")
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT title FROM work_item").fetchall() == [("Kept",)]
    assert store.upgrade(tmp_path, dry_run=True).pending == ("2, later keys",)


def test_upgrade_waits_for_the_workspace_lock(tmp_path: Path) -> None:
    from kitcore.lock import LockTimeout, WorkspaceLock

    format_one(tmp_path)
    assert workspace_module.lock_file(tmp_path) == tmp_path / "cm.lock"
    held = WorkspaceLock(workspace_module.lock_file(tmp_path))
    import subprocess
    import sys

    holder = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import sys\nfrom pathlib import Path\nfrom kitcore.lock import WorkspaceLock\n"
            "with WorkspaceLock(Path(sys.argv[1])):\n    print('held', flush=True)\n"
            "    sys.stdin.read()\n",
            str(workspace_module.lock_file(tmp_path)),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    assert holder.stdout is not None and holder.stdout.readline().strip() == "held"
    try:
        with pytest.raises(LockTimeout):
            store.upgrade(tmp_path, dry_run=False, wait=0.3)
    finally:
        holder.communicate("")
    assert backups(tmp_path) == []
    with held:
        assert store.upgrade(tmp_path, dry_run=False).backup is not None
