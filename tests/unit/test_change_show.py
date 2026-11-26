from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.change import show
from cmkit.record import load_code, load_work_items
from cmkit.store import store
from tests.fakes import FakeReader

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
    with store.connect(tmp_path) as db:
        db.execute(
            "insert into pull_request_vote (pull_request_id, reviewer, vote, required)"
            " values (34, 'Lead', 10, 1)"
        )
        db.commit()
    return s, tmp_path


def test_show_gathers_the_changes_pull_requests_votes_and_commits(
    loaded: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = loaded
    result = show.change(s, folder, 217)
    assert result.kind == "Feature" and result.state == "Approved"
    assert [p.id for p in result.pull_requests] == [34, 36]
    assert result.pull_requests[0].votes == [("Lead", 10, True)]
    assert [c[:8] for c in result.pull_requests[0].commits] == ["2e3a528b", "5efa8722"]
    assert result.pull_requests[1].via == 221


def test_a_non_change_reports_what_it_is_and_its_walk(
    loaded: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = loaded
    with pytest.raises(show.NotAChange) as caught:
        show.change(s, folder, 221)
    assert str(caught.value) == "221 is a Bug; its change is 217"
    with pytest.raises(show.NotInStore):
        show.change(s, folder, 9999)


def test_show_lists_the_merge_commit_once_when_the_load_also_brought_it(
    loaded: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = loaded
    merge = show.change(s, folder, 217).pull_requests[0].commits[-1]
    with store.connect(folder) as db:
        db.execute("INSERT OR IGNORE INTO pull_request_commit VALUES (?,?)", (34, merge))
    commits = show.change(s, folder, 217).pull_requests[0].commits
    assert [c[:8] for c in commits] == ["2e3a528b", "5efa8722"]


def branch_commits(folder: Path, s: settings_module.Settings, change: int) -> list[str]:
    """Return the change's commits on the integration branch, oldest first."""
    ids = [c for p in show.change(s, folder, change).pull_requests for c in p.commits]
    with store.connect(folder) as db:
        marks = ",".join("?" * len(ids))
        rows = db.execute(
            f'SELECT id FROM "commit" WHERE id IN ({marks}) ORDER BY committer_date', ids
        ).fetchall()
    return [str(r[0]) for r in rows]


def files_of(folder: Path, scanned: list[str], rows: list[tuple[str, str, str]]) -> None:
    with store.connect(folder) as db:
        db.executemany("INSERT INTO commit_scan (commit_id) VALUES (?)", [(c,) for c in scanned])
        db.executemany("INSERT INTO commit_file (commit_id, path, change) VALUES (?,?,?)", rows)
        db.commit()


def test_a_changes_files_list_each_path_once_with_its_latest_change(
    loaded: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = loaded
    on_branch = branch_commits(folder, s, 217)
    first, last = on_branch[:2]
    files_of(
        folder,
        on_branch,
        [(first, "src/a.py", "add"), (first, "src/b.py", "add"), (last, "src/a.py", "edit")],
    )
    result = show.change(s, folder, 217)
    assert [(f.path, f.change, f.commit) for f in result.files] == [
        ("src/a.py", "edit", last),
        ("src/b.py", "add", first),
    ]
    assert result.unread == []


def test_a_renamed_file_is_listed_under_each_path(
    loaded: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = loaded
    on_branch = branch_commits(folder, s, 217)
    first, last = on_branch[:2]
    files_of(folder, on_branch, [(first, "old.py", "add"), (last, "new.py", "rename")])
    result = show.change(s, folder, 217)
    assert [(f.path, f.change) for f in result.files] == [("new.py", "rename"), ("old.py", "add")]


def test_a_commit_whose_files_are_unread_is_named_with_the_files_load(
    loaded: tuple[settings_module.Settings, Path],
) -> None:
    s, folder = loaded
    first, last = branch_commits(folder, s, 217)[:2]
    files_of(folder, [first], [(first, "src/a.py", "add")])
    result = show.change(s, folder, 217)
    assert last in result.unread and first not in result.unread
    assert f"Files not read for commit {last[:8]}; run cm record load files" in show.text(result)
