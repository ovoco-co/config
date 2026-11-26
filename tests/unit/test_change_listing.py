from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.record import load_code, load_work_items
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import SECOND, stray_commit

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)


@pytest.fixture
def loaded(tmp_path: Path) -> tuple[settings_module.Settings, Path]:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    load_code.load(s, reader, tmp_path, dry_run=False)
    return s, tmp_path


def by_commit(rows: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    return {str(r["Commit"]): r for r in rows}


K = ("Feature",)


def test_rows_newest_first_with_the_eleven_columns_and_each_status(
    loaded: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = loaded
    rows = listing.rows(s, folder)
    assert list(rows[0]) == [
        "Commit",
        "Author",
        "Date",
        "Pull request",
        "Change",
        "Type",
        "Title",
        "State",
        "Approved by",
        "Approved at",
        "Status",
    ]
    assert rows[0]["Commit"] == "6bc31dc5" and rows[-1]["Commit"] == "0ad769a7"
    r = by_commit(rows)
    assert r["6bc31dc5"]["Status"] == "unauthorized" and r["6bc31dc5"]["Pull request"] == ""
    assert r["0ad769a7"]["Status"] == "unauthorized"
    assert r["5efa8722"]["Status"] == "authorized" and r["5efa8722"]["Change"] == 217
    assert r["5efa8722"]["Approved by"] == "cm-lead" and r["5efa8722"]["Type"] == "Feature"
    assert r["8657b71b"]["Change"] == 217 and r["8657b71b"]["Status"] == "authorized"
    assert r["1e86c051"]["Pull request"] == 36 and r["1e86c051"]["Status"] == "authorized"
    assert r["3d27766f"]["Change"] == 222 and r["3d27766f"]["Type"] == "Bug"
    assert r["16861101"]["Status"] == "unapproved" and r["16861101"]["State"] == "New"
    assert r["abfdd37c"]["Status"] == "unlinked" and r["abfdd37c"]["Change"] == ""
    assert r["d4208c47"]["Status"] == "unlinked"
    assert listing.flagged(rows)


def test_no_work_items_or_no_commits_raise(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    with pytest.raises(listing.NoCommits):
        listing.rows(s, tmp_path)
    load_code.load(s, FakeReader(), tmp_path, dry_run=False)
    with pytest.raises(listing.NoWorkItems):
        listing.rows(s, tmp_path)


def test_a_message_naming_a_work_item_changes_nothing(
    loaded: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = loaded
    with store.connect(folder) as db:
        db.execute("update \"commit\" set message = 'AB#217 fixed it' where id like '6bc31dc5%'")
        db.commit()
    assert by_commit(listing.rows(s, folder))["6bc31dc5"]["Status"] == "unauthorized"


def test_a_converted_commit_reads_converted_and_passes_and_no_control_day_applies_beside_it() -> (
    None
):
    commits: list[tuple[str, str | None, str | None]] = [
        ("a" * 40, "Mara Vey", "2019-05-01T10:00:00Z"),
        ("b" * 40, "Kel", "2019-05-02"),
    ]
    rows = listing.judge(commits, {}, {}, {}, {}, {}, "2026-10-07", set(), {"a" * 40}, kinds=K)
    assert [row["Status"] for row in rows] == ["converted", "unauthorized"]
    assert not listing.flagged(rows[:1])
    plain = listing.judge(commits, {}, {}, {}, {}, {}, "2026-10-07", set(), kinds=K)
    assert [row["Status"] for row in plain] == ["before control", "before control"]


@pytest.fixture
def two(tmp_path: Path) -> tuple[settings_module.Settings, Path]:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n'
    )
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    reader.repositories["History"] = {"commits": SECOND, "pull_requests": []}
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    load_code.load(s, reader, tmp_path, dry_run=False)
    return s, tmp_path


def test_rows_for_a_repository_judge_its_branch_with_that_branchs_records(
    two: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = two
    with store.connect(folder) as db:
        db.execute(
            "INSERT INTO commit_acceptance (repository, branch, commit_id, accepted_by, reason,"
            " accepted_at)"
            " VALUES ('History', 'line-a', ?, 'Fen', 'converted', '2026-10-22')",
            ("2" * 40,),
        )
        db.execute(
            "INSERT INTO control_change (repository, branch, controlled_from, decided_by,"
            " reason, recorded_at)"
            "VALUES"
            " ('History', 'line-a', '2019-05-02', 'Fen', 'port', '2026-10-22')"
        )
        db.commit()
    rows = listing.rows(s, folder, "History")
    assert [(r["Commit"], r["Status"]) for r in rows] == [
        ("2" * 8, "accepted"),
        ("1" * 8, "before control"),
    ]


def test_rows_for_a_repository_read_its_branchs_converted_commits_as_converted(
    two: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = two
    with store.connect(folder) as db:
        db.execute(
            "INSERT INTO converted_commit (repository, branch, commit_id) VALUES ('History',"
            " 'line-a', ?)",
            ("1" * 40,),
        )
        db.commit()
    rows = listing.rows(s, folder, "History")
    assert [(r["Commit"], r["Status"]) for r in rows] == [
        ("2" * 8, "unauthorized"),
        ("1" * 8, "converted"),
    ]


def test_rows_for_a_repository_named_in_other_capitals_list_its_commits(
    two: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = two
    rows = listing.rows(s, folder, "HISTORY")
    assert [r["Commit"] for r in rows] == ["2" * 8, "1" * 8]


def test_rows_for_a_repository_judge_a_shared_commit_by_that_repositorys_pull_requests(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n'
    )
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    shared = next(c for c in reader.code_commits if c["commitId"].startswith("5efa8722"))
    reader.repositories["History"] = {"commits": [*SECOND, shared], "pull_requests": []}
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    load_code.load(s, reader, tmp_path, dry_run=False)
    main = {r["Commit"]: r["Status"] for r in listing.rows(s, tmp_path)}
    further = {r["Commit"]: r["Status"] for r in listing.rows(s, tmp_path, "History")}
    commit = shared["commitId"][:8]
    assert (main[commit], further[commit]) == ("authorized", "unauthorized")


def test_rows_for_a_repository_leave_out_a_row_stored_on_the_branch_under_another_repository(
    two: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = two
    stray_commit(folder, "9" * 40, "line-a")
    assert [r["Commit"] for r in listing.rows(s, folder, "History")] == ["2" * 8, "1" * 8]


def test_rows_for_a_branch_with_no_commit_are_refused_naming_the_repository_and_branch(
    two: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = two
    with store.connect(folder) as db:
        db.execute("DELETE FROM \"commit\" WHERE repository = 'History'")
        db.commit()
    with pytest.raises(listing.NoCommits) as refused:
        listing.rows(s, folder, "History")
    assert str(refused.value) == (
        "No commits of History on line-a in the store; run cm record load code"
    )


def test_rows_for_a_repository_the_settings_file_lacks_are_refused_naming_it(
    two: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = two
    with pytest.raises(Exception) as refused:
        listing.rows(s, folder, "Other")
    assert (type(refused.value).__name__, str(refused.value)) == (
        "UnknownRepository",
        "Settings file names no repository Other; list it under code.repositories,"
        " or under repositories in the split layout's settings.toml",
    )
