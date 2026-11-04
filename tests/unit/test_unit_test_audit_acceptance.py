"""The acceptance scenarios of the unit test audit's roles, late approvals, and evidence."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from tests.fakes import FakeClient, FakeReader

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    'token_variable = "DEMO_TOKEN"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)
TEAM = "[Example-Project]\\Team Leads"
PROJECT = "[Example-Project]\\Project Leads"
DONE = "- [x] Reviewed\n- [x] Unit test evidence: plan p.md, run by Lead on 2026-10-08, pass\n"


def both_roles(reader: FakeReader) -> None:
    """Pull request 34, approved by a team lead and a project lead after its last push."""
    reader.code_votes["34"] = [
        {"id": "u-lead", "displayName": "Lead", "vote": 10, "votedFor": [TEAM]},
        {"id": "u-manager", "displayName": "Manager", "vote": 10, "votedFor": [PROJECT]},
    ]
    reader.code_threads["34"] = [
        {"kind": "VoteUpdate", "author": "u-manager", "at": "2026-10-08T10:20:00Z"},
        {"kind": "VoteUpdate", "author": "u-lead", "at": "2026-10-08T10:30:00Z"},
    ]
    reader.code_iterations["34"] = ["2026-10-08T10:10:00Z"]
    pull = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 34)
    pull["description"] = DONE


def audited(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    change: Callable[[FakeReader], None] = lambda reader: None,
) -> tuple[int, dict[str, Any]]:
    """Load pull request 34 as the change gives it, and return the audit's exit and its row."""
    from cmkit.record import load_code, load_work_items

    (tmp_path / "settings.toml").write_text(WORKSPACE)
    monkeypatch.setattr(load_work_items, "Client", FakeClient)
    monkeypatch.setattr(load_code, "Client", FakeClient)
    monkeypatch.setenv("DEMO_TOKEN", "secret-token")
    FakeClient.reset()

    def prepare(reader: FakeReader) -> None:
        both_roles(reader)
        change(reader)

    FakeClient.prepare = prepare
    base = ["--workspace", str(tmp_path)]
    for argv in (
        ["record", "create"],
        ["record", "load", "work-items"],
        ["record", "load", "code"],
    ):
        assert cli.main([*base, *argv]) == 0
    capsys.readouterr()
    code = cli.main([*base, "--json", "pipeline", "audit"])
    rows = json.loads(capsys.readouterr().out)["rows"]
    FakeClient.reset()
    return code, next(r for r in rows if r["Pull request"] == 34)


def test_a_merge_approved_by_both_roles_names_each_and_has_no_finding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, row = audited(tmp_path, monkeypatch, capsys)
    assert row["Approvers"] == "Lead (team lead); Manager (project lead)"
    assert row["Finding"] == ""


def test_a_merge_with_no_project_lead_approval_names_the_role_and_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_project_lead(reader: FakeReader) -> None:
        reader.code_votes["34"][1]["votedFor"] = []

    code, row = audited(tmp_path, monkeypatch, capsys, no_project_lead)
    assert (code, row["Finding"]) == (1, "project lead approval missing")


def test_an_approval_followed_by_a_push_reads_approval_before_the_last_push(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def pushed_after(reader: FakeReader) -> None:
        reader.code_iterations["34"].append("2026-10-08T10:40:00Z")

    _, row = audited(tmp_path, monkeypatch, capsys, pushed_after)
    assert row["Finding"] == "approval before the last push"


def test_a_pull_request_linked_to_two_changes_names_both(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def two_changes(reader: FakeReader) -> None:
        reader.code_links["34"] = ["217", "222"]

    _, row = audited(tmp_path, monkeypatch, capsys, two_changes)
    assert row["Finding"] == "more than one change: 217, 222"


def test_an_open_definition_of_done_item_reads_definition_of_done_items_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def open_item(reader: FakeReader) -> None:
        pull = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 34)
        pull["description"] = DONE + "- [ ] Documented\n"

    _, row = audited(tmp_path, monkeypatch, capsys, open_item)
    assert row["Finding"] == "definition of done items open"


def test_no_checked_unit_test_item_reads_unit_test_evidence_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_evidence(reader: FakeReader) -> None:
        pull = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 34)
        pull["description"] = "- [x] Reviewed\n"

    _, row = audited(tmp_path, monkeypatch, capsys, no_evidence)
    assert row["Finding"] == "unit test evidence missing"
