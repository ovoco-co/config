"""Code facts through the records session: the load, the listing's helpers, the scope, export."""

from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.change import listing
from cmkit.database import records
from cmkit.database.code import Commit, MemoryCode, PullRequest, ScopedCode
from cmkit.record import export, load_code
from cmkit.store import store

A, B = "a" * 40, "b" * 40


class Reader:
    """A server with one repository: two commits on develop and one completed pull request."""

    def repository(self, project: str, name: str) -> tuple[str, str]:
        return "repo-id", name

    def commits(self, project: str, repository_id: str, branch: str) -> list[dict[str, Any]]:
        if branch != "develop":
            return []
        return [
            {"commitId": A, "author": {"name": "Dev", "date": "2026-12-01T10:00:00Z"}},
            {"commitId": B, "author": {"name": "Dev", "date": "2026-12-02T10:00:00Z"}},
        ]

    def pull_requests(self, project: str, repository_id: str, target: str) -> list[dict[str, Any]]:
        return [
            {
                "pullRequestId": 7,
                "status": "completed",
                "title": "Fix",
                "sourceRefName": "refs/heads/feature/7",
                "targetRefName": "refs/heads/develop",
                "closedBy": {"displayName": "Lead"},
                "closedDate": "2026-12-02T11:00:00Z",
                "lastMergeCommit": {"commitId": B},
            }
        ]

    def branch_names(self, project: str, repository_id: str) -> list[str]:
        return ["develop"]

    def pull_request(self, project: str, repository_id: str, pr: int) -> dict[str, Any]:
        return {}

    def pull_request_work_items(self, project: str, repository_id: str, pr: int) -> list[int]:
        return [42]

    def pull_request_reviewers(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        return [{"id": "r1", "displayName": "Lead", "vote": 10}]

    def pull_request_commits(self, project: str, repository_id: str, pr: int) -> list[str]:
        return [A]

    def pull_request_threads(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        return []

    def pull_request_iterations(self, project: str, repository_id: str, pr: int) -> list[str]:
        return []

    def commits_added(self, project: str, repository_id: str, before: str, after: str) -> list[str]:
        return []

    def history(self, project: str, repository_id: str, commit: str) -> list[dict[str, Any]]:
        return []


SETTINGS: Any = SimpleNamespace(
    require_work_tracking=lambda: ("https://ado.example/dc", "Proj"),
    require_repository=lambda: "App",
    repositories=lambda: [("App", "develop")],
    project_of=lambda repository: "Proj",
    repository="App",
    integration_branch="develop",
    unit_test_evidence="unit test",
)


@pytest.fixture
def held(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeRecords]:
    scheme = SimpleNamespace(release_branches=lambda known: [], items=[])
    monkeypatch.setattr("cmkit.branching.of", lambda settings, repository: scheme)
    monkeypatch.setattr(load_code, "_release_branches", lambda *a: [])
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_the_code_load_keeps_commits_pull_requests_and_its_run(
    held: FakeRecords, tmp_path: Path
) -> None:
    result = load_code.load(SETTINGS, Reader(), tmp_path, dry_run=False)
    assert result.new["commit"] == 2 and result.new["pull_request"] == 1
    assert held.code.pull_request_work_items() == [(7, 42)]
    assert [v.reviewer for v in held.code.votes()] == ["Lead"]
    assert held.load_runs.latest("code") == result.finished
    assert [r.name for r in held.code.repositories()] == ["App"]
    assert held.commits == 1


def test_a_dry_run_rolls_back(held: FakeRecords, tmp_path: Path) -> None:
    load_code.load(SETTINGS, Reader(), tmp_path, dry_run=True)
    assert held.rollbacks == 1 and held.load_runs.latest("code") is None


def test_the_listing_reads_the_code_facts(held: FakeRecords, tmp_path: Path) -> None:
    load_code.load(SETTINGS, Reader(), tmp_path, dry_run=False)
    assert [c[0] for c in listing.commits_on("app", "develop")] == [B, A]
    prs, brought = listing.pull_requests("App")
    assert prs[7].links == [42] and brought[7] == [A]
    assert listing.branches_kept("App") == ["develop"]


def test_a_project_s_scope_shows_its_own_repositories() -> None:
    code = MemoryCode()
    code.put_commits([Commit(A, "App", "develop"), Commit(B, "Other", "develop")], False)
    code.put_pull_request(PullRequest(7, "Other"), listed=False)
    scoped = ScopedCode(code, ("app",))
    assert [c.id for c in scoped.commits()] == [A] and scoped.pull_requests() == []


def test_the_export_writes_the_code_facts(held: FakeRecords, tmp_path: Path) -> None:
    load_code.load(SETTINGS, Reader(), tmp_path, dry_run=False)
    store.create(tmp_path)
    written = export.write(tmp_path, tmp_path / "out", ["commit", "pull_request"], "app", "local")
    assert {w.file: w.rows for w in written} == {"commit.csv": 2, "pull_request.csv": 1}
