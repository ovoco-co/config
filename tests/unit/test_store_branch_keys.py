"""The repository in the keys of a branch's decisions."""

import sqlite3
from pathlib import Path

from cmkit.record import store, types

DECISIONS = (
    "control_change",
    "control_commit",
    "converted_commit",
    "commit_acceptance",
    "closed_release",
    "closed_commit",
    "commit_flag",
    "acceptance",
)


def keys(db: sqlite3.Connection, name: str) -> tuple[str, ...]:
    """Return a table's primary key columns in order."""
    placed = sorted((r[5], r[1]) for r in db.execute(f'PRAGMA table_info("{name}")') if r[5])
    return tuple(column for _, column in placed)


def earlier(folder: Path) -> None:
    """Make a store whose control change and flags an earlier kit keyed by the branch alone."""
    store.create(folder)
    with sqlite3.connect(folder / store.STORE_FILE) as db:
        db.execute("DROP TABLE control_change")
        db.execute(
            "CREATE TABLE control_change (branch TEXT, controlled_from TEXT, decided_by TEXT,"
            " reason TEXT, recorded_at TEXT, plan TEXT, PRIMARY KEY (branch))"
        )
        db.execute("DROP TABLE commit_flag")
        db.execute(
            "CREATE TABLE commit_flag (branch TEXT, commit_id TEXT, first_flagged_at TEXT,"
            " first_status TEXT, settled_at TEXT, settled_as TEXT, PRIMARY KEY (branch, commit_id))"
        )
        db.executemany(
            "INSERT INTO control_change (branch, controlled_from, decided_by) VALUES (?,?,?)",
            [("DevMaster", "2026-10-01", "Chief"), ("Shared-Dev", "2026-10-02", "Chief")],
        )
        db.execute("INSERT INTO commit_flag (branch, commit_id) VALUES ('DevMaster', 'abc12345')")
        db.execute("DROP TABLE kit_migration")
        db.execute("PRAGMA user_version = 1")


def test_each_decision_type_is_keyed_by_the_repository_then_its_earlier_key() -> None:
    for name in DECISIONS:
        record_type = types.by_name(name)
        assert record_type.key[:2] == ("repository", "branch"), name
        assert "repository" in [f.name for f in record_type.fields]


def test_a_new_store_keys_the_decisions_by_the_repository(tmp_path: Path) -> None:
    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        for name in DECISIONS:
            assert keys(db, name)[:2] == ("repository", "branch"), name


def test_owners_gives_a_branch_the_repository_alone_where_one_repository_has_it() -> None:
    owners = store.branch_owners(
        [("CM-System", "DevMaster"), ("Shared-A", "Shared-Dev"), ("Shared-B", "Shared-Dev")]
    )
    assert owners == {"DevMaster": "CM-System"}


def test_record_create_keeps_the_rows_and_gives_each_its_repository_by_the_branch(
    tmp_path: Path,
) -> None:
    earlier(tmp_path)
    assert store.upgrade(tmp_path, dry_run=False).counts == {2: 2}
    store.create(tmp_path, {"DevMaster": "CM-System"})
    with store.connect(tmp_path) as db:
        assert keys(db, "control_change") == ("repository", "branch")
        rows = db.execute(
            "SELECT repository, branch, controlled_from FROM control_change ORDER BY branch"
        ).fetchall()
        assert rows == [
            ("CM-System", "DevMaster", "2026-10-01"),
            (None, "Shared-Dev", "2026-10-02"),
        ]
        flag = db.execute("SELECT repository, branch, commit_id FROM commit_flag").fetchall()
        assert flag == [("CM-System", "DevMaster", "abc12345")]


def test_a_later_create_with_the_settings_fills_a_repository_an_earlier_one_could_not(
    tmp_path: Path,
) -> None:
    earlier(tmp_path)
    store.upgrade(tmp_path, dry_run=False)
    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT repository FROM control_change").fetchall() == [(None,), (None,)]
    result = store.create(tmp_path, {"DevMaster": "CM-System", "Shared-Dev": "Shared-A"})
    assert isinstance(result, store.Existed)
    with store.connect(tmp_path) as db:
        filled = db.execute("SELECT repository FROM control_change ORDER BY branch").fetchall()
        assert filled == [("CM-System",), ("Shared-A",)]


def test_two_repositories_with_a_branch_of_one_name_keep_their_decisions_apart(
    tmp_path: Path,
) -> None:
    from cmkit.change import listing
    from cmkit.governance import control
    from tests.unit.status_store import WORKSPACE, loaded

    s = loaded(tmp_path, workspace=WORKSPACE + '\n[code.repositories]\n"Other" = "DevMaster"\n')
    other = s.as_code("Other")
    control.record(s, tmp_path, "2026-10-01", "Chief", "First", "T1", False)
    control.record(other, tmp_path, "2026-10-05", "Lead", "Second", "T2", False)
    first = control.current(tmp_path, listing.Line("Example-Project", "DevMaster"))
    second = control.current(tmp_path, listing.Line("Other", "DevMaster"))
    assert first is not None and first["Controlled from"] == "2026-10-01"
    assert second is not None and second["Controlled from"] == "2026-10-05"
    assert store.branch_owners(s.repositories()) == {}


def test_a_branch_two_repositories_have_takes_the_one_whose_commits_the_store_has_on_it(
    tmp_path: Path,
) -> None:
    earlier(tmp_path)
    with sqlite3.connect(tmp_path / store.STORE_FILE) as db:
        db.execute(
            'INSERT INTO "commit" (id, repository, branch) VALUES (?,?,?)',
            ("c1", "CM-System", "DevMaster"),
        )
    store.upgrade(tmp_path, dry_run=False)
    store.create(
        tmp_path, store.branch_owners([("CM-System", "DevMaster"), ("Proto", "DevMaster")])
    )
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "SELECT repository, branch FROM control_change ORDER BY branch"
        ).fetchall()
    assert rows == [("CM-System", "DevMaster"), (None, "Shared-Dev")]
