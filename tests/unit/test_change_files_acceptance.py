"""The acceptance scenarios of the files a change altered and the files of a release."""

import csv
from pathlib import Path

import pytest

from cmkit import cli
from cmkit.record import store
from tests.unit.status_store import FR, loaded


def commit(folder: Path, prefix: str) -> str:
    with store.connect(folder) as db:
        return str(
            db.execute('SELECT id FROM "commit" WHERE id LIKE ?', (prefix + "%",)).fetchone()[0]
        )


def read_all_but(folder: Path, unread: str, files: list[tuple[str, str, str]]) -> None:
    """Mark every branch commit but one as read, and give the commits their files."""
    with store.connect(folder) as db:
        scanned = [str(r[0]) for r in db.execute('SELECT id FROM "commit"') if r[0] != unread]
        db.executemany("INSERT INTO commit_scan (commit_id) VALUES (?)", [(c,) for c in scanned])
        db.executemany("INSERT INTO commit_file (commit_id, path, change) VALUES (?,?,?)", files)
        db.commit()


def test_change_show_lists_each_file_its_commits_altered_once_with_its_last_change(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    first, second = commit(tmp_path, "2e3a528b"), commit(tmp_path, "5efa8722")
    read_all_but(tmp_path, "", [(first, "a.py", "add"), (first, "b.py", "add")])
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO commit_file (commit_id, path, change) VALUES (?, 'b.py', 'edit')",
            (second,),
        )
        db.commit()
    assert cli.main(["--workspace", str(tmp_path), "change", "show", "217"]) == 0
    out = capsys.readouterr().out
    listed = out[out.index("Files:") :].splitlines()[1:]
    assert listed == [f"  add a.py in {first[:8]}", f"  edit b.py in {second[:8]}"]


def test_release_contents_with_files_writes_one_row_per_change_and_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    first, other = commit(tmp_path, "2e3a528b"), commit(tmp_path, "16861101")
    read_all_but(tmp_path, "", [(first, "a.py", "add"), (other, "b.py", "add")])
    base = ["--workspace", str(tmp_path), "release", "contents", FR, "--files"]
    assert cli.main(base) == 0
    written = Path(capsys.readouterr().out.splitlines()[-1].removeprefix("File: "))
    with written.open(encoding="utf-8") as handle:
        rows = [r[:4] for r in csv.reader(handle)][1:]
    assert rows == [["217", "a.py", "add", first[:8]], ["218", "b.py", "add", other[:8]]]


def test_a_commit_whose_files_were_not_loaded_is_named_by_both_with_the_files_load(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    unread = commit(tmp_path, "8657b71b")
    read_all_but(tmp_path, unread, [])
    line = f"Files not read for commit {unread[:8]}; run cm record load files"
    for argv in (["change", "show", "217"], ["release", "contents", FR, "--files"]):
        assert cli.main(["--workspace", str(tmp_path), *argv]) == 0
        assert line in capsys.readouterr().out
