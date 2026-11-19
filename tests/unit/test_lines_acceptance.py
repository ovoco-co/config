"""The acceptance scenarios of counting the lines of code a release changed."""

import csv
import json
from pathlib import Path

import pytest

from cmkit import cli
from tests.unit.status_store import FR, WORKSPACE, loaded
from tests.unit.test_status_lines import MERGES, counted, full

TRACKED = (
    '[tracked_files]\nfolders = ["src"]\n'
    '[tracked_files.languages]\n"Python" = [".py"]\n"SQL" = [".sql"]\n'
)


def ready(folder: Path, tracked: str = TRACKED) -> list[str]:
    """A store with the release's four merge commits, the first two counted, and a files load."""
    loaded(folder, tags=True, workspace=WORKSPACE + tracked)
    commits = full(folder, [MERGES[n] for n in (34, 36, 43, 44)])
    counted(folder, commits[0], [("src/a.py", 10, 2), ("docs/x.md", 1, 1)])
    counted(folder, commits[1], [("src/b.sql", 0, 3)])
    from cmkit.record import store

    with store.connect(folder) as db:
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run)"
            " VALUES ('files', '2026-10-24T10:00:00Z', '2026-10-24T10:02:00Z', '{}', 0)"
        )
        db.commit()
    return commits


def run(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *argv])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_a_release_gives_its_rows_the_statement_and_the_csv_and_exits_0_when_all_are_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commits = ready(tmp_path)
    for commit in commits[2:]:
        counted(tmp_path, commit, [])
    code, out = run(tmp_path, capsys, "status", "lines", "--release", FR)
    assert code == 0
    printed = out.splitlines()
    assert printed[0] == "As of 2026-10-24T10:02:00Z (files load)"
    assert "Counts are Git's changed lines, with no weighting by language." in printed
    written = Path(printed[-1].removeprefix("File: "))
    assert written.name.startswith("status-lines-")
    with written.open(encoding="utf-8") as handle:
        rows = [r[:5] for r in csv.reader(handle)][1:]
    assert rows == [
        ["source", "Python", "1", "10", "2"],
        ["source", "SQL", "1", "0", "3"],
        ["source", "Total", "2", "10", "5"],
        ["outside", "", "1", "", ""],
    ]


def test_a_delivering_commit_not_counted_is_named_and_the_report_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commits = ready(tmp_path)
    code, out = run(tmp_path, capsys, "status", "lines", "--release", FR)
    assert code == 1
    for commit in commits[2:]:
        line = f"Lines not counted for commit {commit[:8]}; run cm record load files"
        assert line + " with code.clone set" in out


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--release", FR, "--period", "2026-10-01:2026-10-31"], "Give --release or --period"),
        ([], "Give --release or --period"),
        (["--period", "October"], "--period has to be two days, YYYY-MM-DD:YYYY-MM-DD"),
        (["--release", "Release-9"], "Tag Release-9 is not in the store"),
    ],
)
def test_the_options_given_wrongly_are_refused_with_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: list[str], message: str
) -> None:
    ready(tmp_path)
    code, out = run(tmp_path, capsys, "status", "lines", *argv)
    assert code == 2 and message in out


def test_no_tracked_files_section_is_refused_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ready(tmp_path, tracked="")
    code, out = run(tmp_path, capsys, "status", "lines", "--release", FR)
    assert (code, out.strip()) == (2, "Settings file names no tracked_files section")


def test_the_json_gives_the_rows_and_the_commits_not_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commits = ready(tmp_path)
    code, out = run(
        tmp_path, capsys, "--json", "status", "lines", "--period", "2026-10-10:2026-10-10"
    )
    body = json.loads(out)
    assert code == 1 and body["as_of"] == "2026-10-24T10:02:00Z"
    assert body["rows"][0] == {
        "Class": "source",
        "Language": "Python",
        "Files": 1,
        "Added": 10,
        "Removed": 2,
    }
    assert set(commits[2:]) <= set(body["uncounted"])


def test_a_change_to_the_tracked_files_changes_the_next_report_with_no_load(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ready(tmp_path)
    settings = tmp_path / "settings.toml"
    settings.write_text(settings.read_text().replace('"SQL" = [".sql"]\n', ""))
    _, out = run(tmp_path, capsys, "--json", "status", "lines", "--release", FR)
    classes = {(r["Class"], r["Language"]): r["Files"] for r in json.loads(out)["rows"]}
    assert classes[("untracked", "")] == 1 and ("source", "SQL") not in classes


def test_a_reversed_period_and_a_settings_file_with_no_code_section_are_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ready(tmp_path)
    code, out = run(tmp_path, capsys, "status", "lines", "--period", "2026-10-31:2026-10-01")
    assert code == 2 and "--period has to start on or before the day it ends" in out
    settings = tmp_path / "settings.toml"
    text = settings.read_text()
    settings.write_text(
        text.replace(
            '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n', ""
        )
    )
    code, out = run(tmp_path, capsys, "status", "lines", "--release", FR)
    assert (code, out.strip()) == (
        2,
        "Settings file lists no repository; add a table for each under code.repositories,"
        " or under repositories in the split layout's settings.toml",
    )
