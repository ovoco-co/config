"""Tag facts through the records session: the load, the release history, and the export."""

from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.database.tags import Tag
from cmkit.release import history, load_tags
from cmkit.warehouse import source

A, B = "a" * 40, "b" * 40


class Reader:
    """A server with one repository and two lightweight tags, v1.0 on A and v1.1 on B."""

    def repository(self, project: str, name: str) -> tuple[str, str]:
        return "repo-id", name

    def tags(self, project: str, repository_id: str) -> list[dict[str, Any]]:
        return [
            {"name": "refs/tags/v1.0", "objectId": A},
            {"name": "refs/tags/v1.1", "objectId": B},
        ]

    def annotated_tag(self, project: str, repository_id: str, object_id: str) -> dict[str, Any]:
        return {}

    def tag_commits(self, project: str, repository_id: str, tag: str) -> list[dict[str, Any]]:
        if tag == "v1.0":
            return [{"commitId": A}]
        return [{"commitId": A}, {"commitId": B}]


SETTINGS: Any = SimpleNamespace(
    require_work_tracking=lambda: ("https://ado.example/dc", "Proj"),
    require_repository=lambda: "App",
    repositories=lambda: [("App", "develop")],
    projects=lambda: ["Proj"],
    project_of=lambda repository: "Proj",
    branch_of=lambda repository: "develop",
    as_code=lambda repository: SimpleNamespace(code_clone="", folder=Path(".")),
    repository="App",
)


@pytest.fixture
def held(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeRecords]:
    scheme = SimpleNamespace(release_branches=lambda known: [], items=[])
    monkeypatch.setattr("cmkit.branching.of", lambda settings, repository: scheme)
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_the_tag_load_keeps_tags_their_reach_and_its_run(held: FakeRecords, tmp_path: Path) -> None:
    result = load_tags.load(SETTINGS, lambda _: Reader(), dry_run=False)
    assert result.new == {"tag": 2, "tag_commit": 3}
    reach, marks = history.read()
    assert marks == {"v1.0": A, "v1.1": B} and reach["v1.1"] == {A, B}
    assert history.tag_row("v1.0", "repository") == ("App",)
    assert held.load_runs.latest("tags") == result.finished
    again = load_tags.load(SETTINGS, lambda _: Reader(), dry_run=False)
    assert again.new == {"tag": 0, "tag_commit": 0}


def test_a_tag_absent_from_the_server_is_taken_out(held: FakeRecords, tmp_path: Path) -> None:
    held.tags.put(Tag("v0.9", "App", A), [A])
    result = load_tags.load(SETTINGS, lambda _: Reader(), dry_run=False)
    assert result.absent == ["v0.9"] and held.tags.get("v0.9") is None


def test_a_missing_tag_is_refused_where_one_is_required(held: FakeRecords) -> None:
    with pytest.raises(history.NoTag):
        history.require_tag_row("v9.9", "commit_id")


def test_the_warehouse_reads_the_tag_facts(held: FakeRecords) -> None:
    load_tags.load(SETTINGS, lambda _: Reader(), dry_run=False)
    assert len(source.rows_of("tag") or []) == 2
    assert len(source.rows_of("tag_commit") or []) == 3


def test_each_repository_is_read_with_its_own_server_s_reader(held: FakeRecords) -> None:
    asked: list[str] = []

    def readers(repository: str) -> Reader:
        asked.append(repository)
        return Reader()

    load_tags.load(SETTINGS, readers, dry_run=False)
    assert asked and set(asked) == {"App"}
