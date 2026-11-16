"""The store's upgrade on stores of earlier kits: the faults the code review found."""

import csv
import hashlib
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
from kitcore.lock import LockTimeout

from cmkit import cli
from cmkit import workspace as workspace_module
from cmkit.record import store, types
from tests.unit.status_store import ER, WORKSPACE
from tests.unit.test_store_brought_up_to_date import ER_COMMIT, earlier

HOLDER = (
    "import sys\nfrom pathlib import Path\nfrom kitcore.lock import WorkspaceLock\n"
    "with WorkspaceLock(Path(sys.argv[1]), shared=sys.argv[2] == 'shared'):\n"
    "    print('held', flush=True)\n    sys.stdin.read()\n"
)


def holder(folder: Path, mode: str) -> subprocess.Popen[str]:
    """Start a run that takes the workspace lock, shared or alone, until its input closes."""
    run = subprocess.Popen(
        [sys.executable, "-c", HOLDER, str(workspace_module.lock_file(folder)), mode],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    assert run.stdout is not None and run.stdout.readline().strip() == "held"
    return run


def run(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    """Run cm in the folder and return its exit code, what it showed, and its errors."""
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *argv])
    seen = capsys.readouterr()
    return code, seen.out, seen.err


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def before_declarations(folder: Path) -> None:
    """Make a format 1 store with a control commit keyed by the branch and no declarations."""
    store.create(folder)
    with closing(sqlite3.connect(folder / "record.db")) as db:
        for name in ("problem_declaration", "declared_problem", "control_commit"):
            db.execute(f'DROP TABLE "{name}"')
        db.execute(
            "CREATE TABLE control_commit (branch TEXT, commit_id TEXT, decided_by TEXT,"
            " reason TEXT, recorded_at TEXT, kind TEXT, tag TEXT, audit TEXT, plan TEXT,"
            " PRIMARY KEY (branch))"
        )
        db.execute("INSERT INTO control_commit (branch, commit_id) VALUES ('DevMaster', 'abc')")
        db.execute("DROP TABLE kit_migration")
        db.execute("PRAGMA user_version = 1")
        db.commit()


def later_keys_format_one(folder: Path) -> None:
    """Make a store with the later keys that still says format 1, as 0.10.0 left it."""
    store.create(folder)
    with closing(sqlite3.connect(folder / "record.db")) as db:
        db.execute("DROP TABLE kit_migration")
        db.execute("PRAGMA user_version = 1")
        db.commit()


def test_upgrade_of_a_store_that_lacks_the_declaration_tables_gives_the_later_keys(
    tmp_path: Path,
) -> None:
    before_declarations(tmp_path)
    result = store.upgrade(tmp_path, dry_run=False)
    assert result.after == store.MIGRATIONS.latest
    assert result.counts == {2: 1}
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT branch, commit_id FROM control_commit").fetchall() == [
            ("DevMaster", "abc")
        ]
        assert db.execute("SELECT COUNT(*) FROM problem_declaration").fetchone()[0] == 0


def test_a_command_that_reads_reads_a_store_whose_keys_wait_for_the_upgrade(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier(tmp_path)
    code, _, err = run(tmp_path, capsys, "release", "status", ER)
    assert code in (0, 1) and "cm workspace upgrade" not in err
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1


def test_an_export_of_an_earlier_store_writes_the_columns_it_lacked_empty(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier(tmp_path)
    code, _, _ = run(tmp_path, capsys, "record", "export", "--type", "problem_declaration")
    assert code == 0
    [written] = (tmp_path / "output" / "records").glob("problem_declaration*.csv")
    with written.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows and all(row["number"] in ("", None) for row in rows)
    assert all(row["area"] != "area" for row in rows)


def test_record_create_on_a_store_whose_keys_wait_names_the_upgrade_and_keeps_the_keys(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier(tmp_path)
    code, out, _ = run(tmp_path, capsys, "record", "create")
    assert code == 0 and "cm workspace upgrade" in out
    with store.connect(tmp_path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
        keyed = [r[1] for r in db.execute("PRAGMA table_info(control_commit)") if r[5]]
    assert keyed == ["branch"]


def test_a_command_that_writes_a_key_the_upgrade_changes_stops_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import settings as settings_module
    from cmkit.governance import control

    earlier(tmp_path)
    settings = settings_module.load(tmp_path)
    with pytest.raises(store.UpgradeNeeded, match="cm workspace upgrade"):
        control.record_commit(settings, tmp_path, ER_COMMIT, "Chief", "Again", "T2", False)


def test_resume_names_the_upgrade_on_a_store_whose_keys_wait(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier(tmp_path)
    run(tmp_path, capsys, "record", "create")
    code, out, _ = run(tmp_path, capsys, "record", "resume")
    assert "Run: cm workspace upgrade" in out


def test_each_module_that_writes_a_record_type_migration_two_rekeys_checks_the_keys() -> None:
    import re

    root = Path(__file__).parents[2] / "cmkit"
    names = "|".join(store.REKEYED)
    writes = re.compile(rf"(INSERT[^\n]*INTO|UPDATE|DELETE FROM)\s+(main\.)?\"?({names})\b")
    lacking = [
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "store.py"
        and writes.search(path.read_text(encoding="utf-8"))
        and "require_later_keys" not in path.read_text(encoding="utf-8")
        and "later_keys_ready" not in path.read_text(encoding="utf-8")
    ]
    assert lacking == []


def test_a_change_that_fails_after_its_backup_leaves_no_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store.create(tmp_path)
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        db.execute("ALTER TABLE transfer DROP COLUMN received_by")
        db.commit()

    def broken(*_: object) -> None:
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(store, "_add", broken)
    with pytest.raises(sqlite3.OperationalError):
        store.create(tmp_path)
    assert list(workspace_module.backups(tmp_path).glob("*")) == []


def test_an_upgrade_whose_additions_fail_part_way_adds_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store.create(tmp_path)
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        db.execute("DROP TABLE delivery_bundle")
        db.execute("ALTER TABLE transfer DROP COLUMN received_by")
        db.commit()
    real = store._add

    def part_way(
        db: sqlite3.Connection, tables: list[types.RecordType], columns: list[tuple[str, str]]
    ) -> None:
        real(db, tables, [])
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(store, "_add", part_way)
    with pytest.raises(sqlite3.OperationalError):
        store.upgrade(tmp_path, dry_run=False)
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "delivery_bundle" not in tables


def test_upgrade_in_a_folder_with_no_store_leaves_no_lock_file(tmp_path: Path) -> None:
    with pytest.raises(store.NoStore):
        store.upgrade(tmp_path, dry_run=False)
    assert not workspace_module.lock_file(tmp_path).exists()


def test_record_create_brings_forward_a_format_one_store_whose_keys_are_the_later_ones(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    later_keys_format_one(tmp_path)
    (tmp_path / "settings.toml").write_text(WORKSPACE, encoding="utf-8")
    code, out, _ = run(tmp_path, capsys, "record", "create")
    assert code == 0 and "Backed up to" in out
    with closing(sqlite3.connect(tmp_path / "record.db")) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == store.MIGRATIONS.latest
        applied = db.execute("SELECT applied FROM kit_migration WHERE number = 2").fetchone()[0]
    assert applied.endswith("Z")


def test_join_reads_an_earlier_workspace_whose_store_waits_for_the_upgrade(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = tmp_path / "old"
    old.mkdir()
    earlier(old)
    before = digest(old / "record.db")
    app = tmp_path / "app"
    app.mkdir()
    (app / "settings.toml").write_text(WORKSPACE, encoding="utf-8")
    store.create(app)
    code, out, err = run(app, capsys, "record", "join", str(old))
    assert code == 0, err
    assert "problem_declaration" in out
    assert digest(old / "record.db") == before


def test_upgrade_waits_for_a_command_that_holds_the_lock_shared(tmp_path: Path) -> None:
    later_keys_format_one(tmp_path)
    other = holder(tmp_path, "shared")
    try:
        with pytest.raises(LockTimeout):
            store.upgrade(tmp_path, dry_run=False, wait=0.3)
    finally:
        other.communicate("")
    assert not workspace_module.backups(tmp_path).exists()


def test_a_command_waits_for_an_upgrade_that_holds_the_lock_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    store.create(tmp_path)
    (tmp_path / "settings.toml").write_text(WORKSPACE, encoding="utf-8")
    monkeypatch.setattr(cli, "LOCK_WAIT", 0.3)
    other = holder(tmp_path, "alone")
    try:
        code, _, err = run(tmp_path, capsys, "record", "status")
    finally:
        other.communicate("")
    assert code == 2 and "cm.lock is in use by another run" in err
    assert run(tmp_path, capsys, "record", "status")[0] == 0


def test_the_store_format_has_one_source() -> None:
    assert store.FORMATS.latest("store") == store.MIGRATIONS.latest
    with pytest.raises(KeyError):
        workspace_module.FORMATS.latest("store")
