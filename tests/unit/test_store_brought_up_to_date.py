"""An earlier kit's store: cm workspace upgrade brings it up to date, and a read leaves it alone."""

import hashlib
import sqlite3
from pathlib import Path

import pytest

from cmkit import cli
from cmkit.change import listing
from cmkit.governance import control
from cmkit.record import store
from cmkit.release import baseline
from tests.unit.status_store import ER, loaded

LINE = listing.Line("Example-Project", "DevMaster")

ER_COMMIT = "3d27766f"
EARLIER = {
    "problem_declaration": (
        "tag TEXT, declared_on TEXT, source TEXT, recorded_at TEXT, problems INTEGER,"
        " PRIMARY KEY (tag)"
    ),
    "declared_problem": (
        "tag TEXT, work_item_id INTEGER, type TEXT, title TEXT, state TEXT, category TEXT,"
        " PRIMARY KEY (tag, work_item_id)"
    ),
    "control_commit": (
        "branch TEXT, commit_id TEXT, decided_by TEXT, reason TEXT, recorded_at TEXT, kind TEXT,"
        " tag TEXT, audit TEXT, plan TEXT, PRIMARY KEY (branch)"
    ),
}


def earlier(folder: Path) -> None:
    """Make a store as an earlier kit left it, with a declaration and a control commit."""
    settings = loaded(folder, tags=True)
    baseline.declare(settings, folder, ER, "2026-10-12T10:00:00Z", False)
    control.record_commit(settings, folder, ER_COMMIT, "Chief", "Converted", "T1", False)
    with sqlite3.connect(folder / "record.db") as db:
        for name, columns in EARLIER.items():
            fields = columns.split(", PRIMARY KEY")[0]
            kept = ", ".join(c.split()[0] for c in fields.split(","))
            db.execute(f'ALTER TABLE "{name}" RENAME TO held')
            db.execute(f'CREATE TABLE "{name}" ({columns})')
            db.execute(f'INSERT INTO "{name}" SELECT {kept} FROM held')
            db.execute("DROP TABLE held")
        db.execute("DROP TABLE kit_migration")
        db.execute("PRAGMA user_version = 1")


def digest(folder: Path) -> str:
    """Return the hash of the store's file."""
    return hashlib.sha256((folder / "record.db").read_bytes()).hexdigest()


def run(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    """Run cm in the folder and return its exit code and what it showed."""
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *argv])
    return code, capsys.readouterr().out


def test_upgrade_reports_the_migration_and_the_keys_it_gave_an_earlier_store(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier(tmp_path)
    code, out = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 0
    assert "Ran migration 2, later keys: 3 keys changed" in out
    code, out = run(tmp_path, capsys, "record", "create")
    assert (code, out.strip()) == (0, "record.db exists; nothing changed")


def test_record_create_keeps_the_rows_of_an_earlier_store_under_the_later_keys(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier(tmp_path)
    run(tmp_path, capsys, "workspace", "upgrade")
    held = baseline.declaration(tmp_path, ER)
    assert held is not None and held.number == 1 and len(held.problems) > 1
    standing = control.current_commit(tmp_path, LINE)
    assert standing is not None and standing["Commit"][:8] == ER_COMMIT
    with store.connect(tmp_path) as db:
        keys = {
            name: tuple(
                column
                for _, column in sorted(
                    (r[5], r[1]) for r in db.execute(f'PRAGMA table_info("{name}")') if r[5]
                )
            )
            for name in EARLIER
        }
    assert keys == {
        "problem_declaration": ("tag", "number"),
        "declared_problem": ("tag", "declaration", "work_item_id"),
        "control_commit": ("repository", "branch", "recorded_at"),
    }


@pytest.mark.parametrize(
    "argv",
    [
        ("--json", "record", "resume"),
        ("release", "problems", ER),
        ("release", "status", ER),
        ("governance", "control"),
        ("record", "status"),
    ],
)
def test_a_command_that_reads_leaves_a_store_brought_up_to_date_byte_for_byte_the_same(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: tuple[str, ...]
) -> None:
    earlier(tmp_path)
    run(tmp_path, capsys, "workspace", "upgrade")
    run(tmp_path, capsys, "record", "create")
    before = digest(tmp_path)
    code, _ = run(tmp_path, capsys, *argv)
    assert code in (0, 1) and digest(tmp_path) == before
