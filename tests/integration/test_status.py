"""Runs the status reports on a store loaded from the evaluation collection."""

import csv
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from tests.integration.default_repository import default_repository

pytestmark = pytest.mark.integration


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (tmp_path / "settings.toml").write_text(source.read_text())
    assert cli.main(["--workspace", str(tmp_path), "record", "create"]) == 0
    assert cli.main(["--workspace", str(tmp_path), "record", "load", "work-items"]) in (0, 1)
    assert cli.main(["--workspace", str(tmp_path), "record", "load", "code"]) == 0
    return tmp_path


def report(
    workspace: Path, capsys: pytest.CaptureFixture[str], *verb: str
) -> tuple[int, dict[str, Any]]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(workspace), "--json", "status", *verb])
    return code, json.loads(capsys.readouterr().out)


def test_the_three_reports_agree_with_the_branch_list_and_leave_their_files(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, changes = report(workspace, capsys, "changes")
    assert code == 0 and changes["load"] == "work-items" and changes["as_of"]
    assert {r["Type"] for r in changes["rows"]} <= {"Feature", "Bug"}
    approved_ids = {r["Change"] for r in changes["rows"] if r["State"] == "Approved"}
    assert approved_ids, "the rehearsal project has approved changes"
    for row in changes["rows"]:
        if row["State"] == "Approved":
            assert row["Approved by"] and row["Approved at"] and row["Days"] >= 0

    code, approved = report(workspace, capsys, "approved")
    assert code == 0 and {r["Change"] for r in approved["rows"]} == approved_ids
    times = [r["Approved at"] for r in approved["rows"]]
    assert times == sorted(times)

    capsys.readouterr()
    cli.main(
        ["--workspace", str(workspace), "--json", "change", "list", *default_repository(workspace)]
    )
    branch = json.loads(capsys.readouterr().out)
    tied = {r["Change"] for r in branch if r["Change"]}
    counted = {r["Change"] for r in changes["rows"] if r["Commits"]}
    assert counted >= tied

    code, reviews = report(workspace, capsys, "reviews")
    assert reviews["load"] == "code" and reviews["rows"]
    assert code == (1 if any(r["Review"] != "reviewed" for r in reviews["rows"]) else 0)
    # A hotfix's pull request is into the release branch; its review is its merge back's.
    with sqlite3.connect(workspace / "record.db") as db:
        into = {
            int(pr)
            for (pr,) in db.execute("SELECT id FROM pull_request WHERE target_branch = 'DevMaster'")
        }
    assert {r["Pull request"] for r in reviews["rows"]} >= {
        r["Pull request"] for r in branch if r["Pull request"] in into
    }

    for data in (changes, approved, reviews):
        with Path(data["file"]).open(newline="") as handle:
            lines = list(csv.reader(handle))
        assert lines[0][-1] == "As of" and len(lines) == len(data["rows"]) + 1

    again_code, again = report(workspace, capsys, "changes")
    assert again["rows"] == changes["rows"]
