"""ATC's records through the records session's FactRows: collect, and the reports that read it."""

import json
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit import sheet
from cmkit.atc import atc, evidence
from cmkit.database import records
from cmkit.database.tags import Tag
from cmkit.status import matrix, traces

A, B = "a" * 40, "b" * 40


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def _record(root: Path, folder: str, build: str, branch: str, commit: str, stored: str) -> None:
    where = root / folder
    where.mkdir(parents=True, exist_ok=True)
    body = {
        "run": {
            "team_project": "App",
            "source_repository": "App",
            "build_id": build,
            "branch": branch,
            "commit_hash": commit,
            "job_status": "Succeeded",
            "atc_version": "ATC 2.4.1",
        },
        "evidence": {"files": []},
        "stored_at": stored,
    }
    (where / atc.RECORD).write_text(json.dumps(body), encoding="utf-8")


def _found(*_: Any) -> evidence.Evidence:
    return evidence.Evidence(
        verification=[
            {
                "position": 1,
                "requirement": "REQ-1",
                "test_case": "TC-1",
                "procedure": "",
                "sub_case": "",
                "by_hand": 0,
                "result": "passed",
                "status": "",
                "test_type": "unit",
                "environment": "",
                "result_time": "",
                "requirement_type": "",
            }
        ],
        design=[
            {"position": 1, "requirement": "REQ-1", "design_element": "D1", "relation": "traced"},
            {"position": 2, "requirement": "REQ-2", "design_element": "D2", "relation": "other"},
        ],
        implementations=[{"requirement": "REQ-1", "state": "implemented", "reason": ""}],
    )


@pytest.fixture
def store_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(evidence, "read", _found)
    root = tmp_path / "evidence"
    _record(root, "r1", "101", "refs/heads/main", A, "2026-12-01T10:00:00Z")
    _record(root, "r2", "102", "refs/pull/5/merge", B, "2026-12-02T10:00:00Z")
    return root


def _settings(root: Path, folder: Path) -> Any:
    return SimpleNamespace(
        atc_evidence_store=str(root),
        folder=folder,
        project="App",
        projects=lambda: ["App"],
        atc_specifications={},
        atc_sources_folders=[],
    )


def test_collect_keeps_each_run_and_its_evidence_once(
    held: FakeRecords, store_root: Path, tmp_path: Path
) -> None:
    settings = _settings(store_root, tmp_path)
    first = atc.collect(settings, tmp_path, "2026-12-03T10:00:00Z", False)
    assert (first.new, len(first.evidence)) == (2, 2)
    again = atc.collect(settings, tmp_path, "2026-12-03T11:00:00Z", False, reload=True)
    assert (again.already, again.again) == (2, 2)
    assert len(held.facts.rows("atc_verification")) == 2
    assert held.load_runs.latest("collect") == "2026-12-03T11:00:00Z"
    assert atc.of_commit(A, "main") == ("passed", "101", "2.4.1")
    assert atc.of_pull_requests() == {5: "passed"}
    assert [r["Build"] for r in atc.rows(settings, tmp_path, False)] == ["102", "101"]


def test_a_run_moved_to_another_folder_takes_its_evidence_along(
    held: FakeRecords, store_root: Path, tmp_path: Path
) -> None:
    settings = _settings(store_root, tmp_path)
    atc.collect(settings, tmp_path, "2026-12-03T10:00:00Z", False)
    (store_root / "r1").rename(store_root / "moved")
    moved = atc.collect(settings, tmp_path, "2026-12-03T11:00:00Z", False)
    assert (moved.new, moved.already) == (0, 2)
    assert held.facts.rows("atc_verification", {"folder": "r1"}) == []
    assert len(held.facts.rows("atc_verification", {"folder": "moved"})) == 1


def test_the_traces_read_a_release_runs_and_the_latest_traced_design(
    held: FakeRecords, store_root: Path, tmp_path: Path
) -> None:
    atc.collect(_settings(store_root, tmp_path), tmp_path, "2026-12-03T10:00:00Z", False)
    held.tags.put(Tag("v1", "App", A, 1, "Lead", "2026-12-01T10:00:00Z", "Release", None), [A])
    assert traces.release_runs("v1") == [traces.Run("r1", "101", 1)]
    assert matrix.latest("atc_design", ("design_element",), traced=True) == {
        sheet.key("REQ-1"): [("D1",)]
    }
    assert matrix.spellings() == {sheet.key("REQ-1"): "REQ-1"}
