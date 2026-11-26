from pathlib import Path

import pytest

from cmkit.api import moment
from cmkit.record import load_files, numstat
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import loaded, stray_commit


def test_load_writes_a_row_per_file_a_commit_changed_and_marks_each_commit_read(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    report = load_files.load(s, FakeReader(), tmp_path, dry_run=False)
    assert report.read == {"commit": 14} and report.new == {"commit_scan": 14, "commit_file": 14}
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "SELECT path, change FROM commit_file WHERE commit_id LIKE '2e3a528b%'"
        ).fetchall()
        scan = db.execute(
            "SELECT files FROM commit_scan WHERE commit_id LIKE '2e3a528b%'"
        ).fetchone()
        assert db.execute("SELECT loader FROM load_run WHERE loader = 'files'").fetchone()
    assert rows == [("route-summary.txt", "add")] and scan == (1,)


def test_a_second_load_asks_for_no_commit_it_has_read(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    reader = FakeReader()
    load_files.load(s, reader, tmp_path, dry_run=False)
    reader.calls.clear()
    report = load_files.load(s, reader, tmp_path, dry_run=False)
    assert report.new == {"commit_scan": 0, "commit_file": 0}
    assert not [c for c in reader.calls if c.startswith("commit_changes")]


def test_a_folder_entry_is_left_out_and_a_commit_with_no_file_is_still_marked_read(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    reader = FakeReader()
    first = next(iter(reader.code_changes))
    reader.code_changes[first] = [
        {"item": {"path": "/src", "gitObjectType": "tree"}, "changeType": "edit"}
    ]
    load_files.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute(
            "SELECT files FROM commit_scan WHERE commit_id = ?", (first,)
        ).fetchone() == (0,)
        assert db.execute(
            "SELECT COUNT(*) FROM commit_file WHERE commit_id = ?", (first,)
        ).fetchone() == (0,)


def test_a_dry_run_leaves_the_store_as_it_was_and_no_code_load_raises(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    report = load_files.load(s, FakeReader(), tmp_path, dry_run=True)
    assert report.new["commit_file"] == 14 and report.dry_run
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM commit_scan").fetchone() == (0,)
    (tmp_path / "bare").mkdir()
    bare = loaded(tmp_path / "bare", code=False)
    with pytest.raises(moment.NoLoad, match="No code load has run"):
        load_files.load(bare, FakeReader(), tmp_path / "bare", dry_run=False)


def test_the_files_load_reads_the_code_sections_repository_alone(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    stray_commit(tmp_path, "9" * 40, "DevMaster")
    report = load_files.load(s, FakeReader(), tmp_path, dry_run=False)
    assert report.read == {"commit": 14}


FIRST = "2e3a528b"


def counter(missing: str = "") -> tuple[list[str], "load_files.Counter"]:
    """A stand-in for the clone: the commits it was asked for, and five lines added to each file."""
    asked: list[str] = []

    def count(commit: str) -> dict[str, numstat.Count] | None:
        asked.append(commit)
        if missing and commit.startswith(missing):
            return None
        return {"route-summary.txt": numstat.Count(5, 1)} if commit.startswith(FIRST) else {}

    return asked, count


def scanned(folder: Path, prefix: str) -> tuple[object, ...]:
    with store.connect(folder) as db:
        row = db.execute(
            "SELECT f.lines_added, f.lines_removed, s.counted FROM commit_scan s"
            " LEFT JOIN commit_file f ON f.commit_id = s.commit_id WHERE s.commit_id LIKE ?",
            (prefix + "%",),
        ).fetchone()
    return tuple(row)


def test_the_load_keeps_each_files_counts_and_marks_each_commit_counted(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    asked, count = counter()
    report = load_files.load(s, FakeReader(), tmp_path, dry_run=False, count=count)
    assert scanned(tmp_path, FIRST) == (5, 1, 1)
    assert len(asked) == 14 and report.counted == 14 and report.not_counted == []


def test_a_commit_read_with_no_counts_is_counted_by_the_next_load_with_a_clone_once(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    load_files.load(s, FakeReader(), tmp_path, dry_run=False)
    assert scanned(tmp_path, FIRST) == (None, None, None)
    asked, count = counter()
    assert load_files.load(s, FakeReader(), tmp_path, dry_run=False, count=count).counted == 14
    assert scanned(tmp_path, FIRST) == (5, 1, 1)
    asked.clear()
    assert load_files.load(s, FakeReader(), tmp_path, dry_run=False, count=count).counted == 0
    assert asked == []


def test_a_commit_the_clone_cannot_give_is_named_and_left_uncounted(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    _, count = counter(missing=FIRST)
    report = load_files.load(s, FakeReader(), tmp_path, dry_run=False, count=count)
    assert [c[:8] for c in report.not_counted] == [FIRST] and report.counted == 13
    assert scanned(tmp_path, FIRST) == (None, None, None)
    assert "Not counted: " + report.not_counted[0][:8] in load_files.text(report)


def test_without_a_clone_the_load_counts_nothing_and_says_nothing_of_counts(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    report = load_files.load(s, FakeReader(), tmp_path, dry_run=False)
    assert report.counted is None and "Counted" not in load_files.text(report)


def test_a_dry_run_reads_the_counts_and_writes_none(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    asked, count = counter()
    report = load_files.load(s, FakeReader(), tmp_path, dry_run=True, count=count)
    assert report.counted == 14 and len(asked) == 14
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM commit_scan").fetchone() == (0,)


def with_clone(folder: Path, clone: str) -> None:
    """Add a clone line to the code section of the workspace's settings file."""
    text = (folder / "settings.toml").read_text()
    (folder / "settings.toml").write_text(
        text.replace("[code]\n", f'[code]\nclone = "{clone}"\n', 1)
    )


def test_a_clone_that_is_not_a_git_repository_stops_the_load_before_it_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit import settings as settings_module
    from cmkit.errors import Failure
    from tests.fakes import FakeClient

    loaded(tmp_path)
    (tmp_path / "not-a-clone").mkdir()
    with_clone(tmp_path, "not-a-clone")
    monkeypatch.setattr(load_files, "Client", FakeClient)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    s = settings_module.load(tmp_path)
    with pytest.raises(Failure, match="code.clone .*not-a-clone is not a Git repository"):
        load_files.command(s, dry_run=False, as_json=False)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM commit_scan").fetchone() == (0,)


def test_the_command_counts_from_the_clone_and_exits_1_naming_a_commit_it_lacks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess

    from cmkit import settings as settings_module
    from tests.fakes import FakeClient

    loaded(tmp_path)
    subprocess.run(["git", "init", "-q", str(tmp_path / "clone")], check=True)
    with_clone(tmp_path, "clone")
    monkeypatch.setattr(load_files, "Client", FakeClient)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    code, out = load_files.command(settings_module.load(tmp_path), dry_run=False, as_json=False)
    assert code == 1
    not_counted = next(line for line in out.splitlines() if line.startswith("Not counted: "))
    assert "Counted: 0" in out and FIRST in not_counted


def test_the_report_names_a_commit_not_counted_by_its_first_eight_characters(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    _, count = counter(missing=FIRST)
    report = load_files.load(s, FakeReader(), tmp_path, dry_run=False, count=count)
    assert "Not counted: " + FIRST + "\n" in load_files.text(report) + "\n"
    assert len(report.not_counted[0]) == 40
