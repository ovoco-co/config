"""The commands that read a repository read each one the settings file names."""

import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit.change import listing as change_listing
from cmkit.record import walk
from cmkit.status import changes as status_changes
from tests.unit.status_store import SECOND, WORKSPACE, loaded

TWO = WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n'
TOKEN = {"CM_TOKEN": "a-token"}


def two(folder: Path) -> None:
    """Load the fixtures' repository and History, whose two commits on line-a no change brought."""
    history = {"commits": SECOND, "pull_requests": []}
    loaded(folder, workspace=TWO, repositories={"History": history})
    (folder / "output" / "manual").mkdir(parents=True, exist_ok=True)
    (folder / "output" / "manual" / "Manual.md").write_text("# Manual\n")


def one(folder: Path) -> None:
    loaded(folder)
    (folder / "output" / "manual").mkdir(parents=True, exist_ok=True)
    (folder / "output" / "manual" / "Manual.md").write_text("# Manual\n")


def sql(folder: Path, statement: str, values: tuple[object, ...] = ()) -> None:
    with sqlite3.connect(folder / "record.db") as db:
        db.execute(statement, values)


def control(folder: Path, branch: str) -> None:
    sql(
        folder,
        "INSERT INTO control_change (repository, branch, controlled_from, decided_by, reason,"
        " recorded_at) VALUES (?, ?, '2026-10-01', 'Lead', 'r', 't')",
        ({"line-a": "History"}.get(branch, "Example-Project"), branch),
    )


def run(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    code = cli.main(["--workspace", str(folder), *argv])
    out, _ = capsys.readouterr()
    return code, out


def pages(result: walk.Walk, key: str) -> list[tuple[str, str]]:
    return [(step.title, found.state) for step, found in result.steps if step.key == key]


def test_each_branch_step_shows_once_for_each_repository(tmp_path: Path) -> None:
    two(tmp_path)
    control(tmp_path, "DevMaster")
    control(tmp_path, "line-a")
    result = walk.walk(tmp_path, TOKEN)
    for key, page in (
        ("S5", "Branch List"),
        ("S6", "Control Change"),
    ):
        titles = [title for title, _ in pages(result, key)]
        assert titles == [f"{page} (Example-Project)", f"{page} (History)"]


def test_a_repository_with_no_control_day_shows_its_own_step(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    two(tmp_path)
    control(tmp_path, "DevMaster")
    result = walk.walk(tmp_path, TOKEN)
    assert pages(result, "S6") == [
        ("Control Change (Example-Project)", walk.DONE),
        ("Control Change (History)", walk.NOT_DONE),
    ]
    assert "Next: Control Change (History)" in walk.text(result)


def test_one_repository_walk_names_the_page_alone(tmp_path: Path) -> None:
    one(tmp_path)
    titles = [title for title, _ in pages(walk.walk(tmp_path, TOKEN), "S6")]
    assert titles == ["Control Change"]


def test_change_list_lists_each_repository_under_its_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    two(tmp_path)
    _, out = run(tmp_path, capsys, "change", "list")
    first = out.index("Example-Project (DevMaster)")
    second = out.index("History (line-a)")
    assert first < second
    assert "2" * 8 in out[second:] and "1" * 8 in out[second:]


def test_change_list_exits_1_where_any_repository_is_flagged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    two(tmp_path)
    real = change_listing.rows

    def rows(s: Any, folder: Path, repository: str | None = None) -> list[dict[str, Any]]:
        found = real(s, folder, repository)
        if repository != "History":
            return [r for r in found if r["Status"] in change_listing.PASSING]
        return found

    monkeypatch.setattr(change_listing, "rows", rows)
    code, out = run(tmp_path, capsys, "change", "list")
    assert code == 1
    assert "History (line-a)" in out


def test_change_list_json_gives_each_row_its_repository_and_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    two(tmp_path)
    _, out = run(tmp_path, capsys, "--json", "change", "list")
    body = json.loads(out)
    assert {(r["Repository"], r["Branch"]) for r in body} == {
        ("Example-Project", "DevMaster"),
        ("History", "line-a"),
    }
    assert {r["Commit"] for r in body if r["Repository"] == "History"} == {"2" * 8, "1" * 8}
    assert all("Status" in r and "Own status" in r for r in body)


def test_settled_reads_each_repository(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    two(tmp_path)
    code, out = run(tmp_path, capsys, "governance", "settled")
    assert code == 0
    assert out.index("Example-Project (DevMaster)") < out.index("History (line-a)")


def test_control_with_no_day_prints_each_repository(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    two(tmp_path)
    control(tmp_path, "line-a")
    code, out = run(tmp_path, capsys, "governance", "control")
    assert code == 0
    second = out.index("History (line-a)")
    assert out.index("Example-Project (DevMaster)") < second
    assert "2026-10-01" in out[second:]


def test_control_with_a_day_records_on_the_default_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    two(tmp_path)
    run(tmp_path, capsys, "governance", "control", "2026-10-02", "--by", "Lead", "--reason", "r")
    with sqlite3.connect(tmp_path / "record.db") as db:
        branches = [b for (b,) in db.execute("SELECT branch FROM control_change")]
    assert branches == ["DevMaster"]


def test_status_changes_counts_commits_in_each_repository(tmp_path: Path) -> None:
    two(tmp_path)
    from cmkit import settings

    found = settings.load(tmp_path)
    before = {r["Change"]: r["Commits"] for r in status_changes.rows(found, tmp_path).rows}
    change = next(i for i, n in before.items() if n)
    commit = SECOND[0]["commitId"]
    sql(
        tmp_path,
        "INSERT INTO pull_request (id, repository, status, target_branch, merge_commit)"
        " VALUES (9001, 'History', 'completed', 'refs/heads/line-a', ?)",
        (commit,),
    )
    sql(tmp_path, "INSERT INTO pull_request_work_item VALUES (9001, ?)", (change,))
    after = {r["Change"]: r["Commits"] for r in status_changes.rows(found, tmp_path).rows}
    assert after[change] == before[change] + 1


def test_a_repositorys_control_step_names_the_repository_in_its_command(tmp_path: Path) -> None:
    two(tmp_path)
    control(tmp_path, "DevMaster")
    upcoming = walk.walk(tmp_path, TOKEN).next
    assert upcoming is not None
    assert upcoming[1].command == (
        'cm governance control <day> --by "<name>" --reason "<reason>" --repository History'
    )


HISTORY_TAG = "Release-History-1.0.0-ER-B1"


def history_release(folder: Path) -> None:
    """Load both repositories, with a control day on each branch and a tag in History."""
    history = {"commits": SECOND, "pull_requests": []}
    loaded(folder, workspace=TWO, repositories={"History": history}, tags=True)
    control(folder, "DevMaster")
    control(folder, "line-a")
    newest = str(SECOND[0]["commitId"])
    sql(
        folder,
        "INSERT INTO tag (name, repository, commit_id, annotated, tagged_by, tagged_at)"
        " VALUES (?, 'History', ?, 1, 'Build', '2026-10-02T10:00:00Z')",
        (HISTORY_TAG, newest),
    )
    for commit in SECOND:
        sql(
            folder,
            "INSERT INTO tag_commit (tag, commit_id) VALUES (?, ?)",
            (HISTORY_TAG, str(commit["commitId"])),
        )


def closed_on(folder: Path) -> list[tuple[str, str | None]]:
    with sqlite3.connect(folder / "record.db") as db:
        return db.execute("SELECT branch, withdrawn_by FROM closed_release").fetchall()


def test_a_close_is_recorded_on_the_branch_of_the_tags_repository(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    history_release(tmp_path)
    code, out = run(
        tmp_path, capsys, "governance", "close", HISTORY_TAG, "--by", "Chief", "--reason", "Audited"
    )
    assert code == 0
    assert f"Release {HISTORY_TAG} on line-a is closed at commit 22222222, by Chief" in out
    assert "cm governance decisions --repository History" in out
    assert closed_on(tmp_path) == [("line-a", None)]


def test_a_close_is_refused_where_the_repository_given_is_not_the_tags(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    history_release(tmp_path)
    code = cli.main(
        [
            "--workspace",
            str(tmp_path),
            "governance",
            "close",
            HISTORY_TAG,
            "--repository",
            "Example-Project",
            "--by",
            "Chief",
            "--reason",
            "Audited",
        ]
    )
    assert code == 2
    assert f"Tag {HISTORY_TAG} is in History, not Example-Project" in capsys.readouterr().err
    assert closed_on(tmp_path) == []


def test_a_withdrawn_close_is_found_by_the_tags_repository(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    history_release(tmp_path)
    run(
        tmp_path, capsys, "governance", "close", HISTORY_TAG, "--by", "Chief", "--reason", "Audited"
    )
    code, out = run(
        tmp_path, capsys, "governance", "close", HISTORY_TAG, "--withdraw", "--by", "Chief"
    )
    assert code == 0
    assert f"The close of {HISTORY_TAG} on line-a is withdrawn by Chief" in out
    assert closed_on(tmp_path) == [("line-a", "Chief")]


def test_a_control_step_quotes_a_repository_whose_name_has_a_space(tmp_path: Path) -> None:
    history = {"commits": SECOND, "pull_requests": []}
    spaced = TWO.replace('"History"', '"Route History"')
    loaded(tmp_path, workspace=spaced, repositories={"Route History": history})
    (tmp_path / "output" / "manual").mkdir(parents=True, exist_ok=True)
    (tmp_path / "output" / "manual" / "Manual.md").write_text("# Manual\n")
    control(tmp_path, "DevMaster")
    upcoming = walk.walk(tmp_path, TOKEN).next
    assert upcoming is not None
    assert upcoming[1].command.endswith(' --repository "Route History"')
