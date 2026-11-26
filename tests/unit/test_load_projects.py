"""The loads read each repository from its own project, and each project."""

import dataclasses
import sqlite3
from pathlib import Path
from typing import Any

from cmkit.record import load_code, load_people, load_work_items
from cmkit.release import load_tags
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import WORKSPACE, loaded

FURTHER = '\n[code.repositories]\n"History" = "line-a"\n'


class ProjectReader(FakeReader):
    """A reader that notes the project each repository is asked for in."""

    def __init__(self) -> None:
        super().__init__()
        self.asked: list[tuple[str, str]] = []
        self.repositories["History"] = {"commits": [], "pull_requests": []}

    def repository(self, project: str, name: str) -> tuple[str, str]:
        self.asked.append((project, name))
        return super().repository(project, name)

    def project_scope(self, project: str) -> tuple[str, str]:
        self.asked.append((project, "groups"))
        return super().project_scope(project)


def two_projects(folder: Path) -> Any:
    """Load the fixtures, then name History as a repository of the project Other."""
    s = loaded(folder, workspace=WORKSPACE + FURTHER)
    return dataclasses.replace(
        s, repository_projects={"Example-Project": "Example-Project", "History": "Other"}
    )


def test_the_code_load_asks_for_each_repository_in_its_own_project(tmp_path: Path) -> None:
    s = two_projects(tmp_path)
    reader = ProjectReader()
    load_code.load(s, reader, tmp_path, dry_run=True)
    assert ("Example-Project", "Example-Project") in reader.asked
    assert ("Other", "History") in reader.asked


def test_the_tag_load_asks_for_each_repository_in_its_own_project(tmp_path: Path) -> None:
    s = two_projects(tmp_path)
    reader = ProjectReader()
    load_tags.load(s, reader, tmp_path, dry_run=True)
    assert ("Other", "History") in reader.asked


def test_the_people_load_reads_the_groups_of_each_project(tmp_path: Path) -> None:
    s = two_projects(tmp_path)
    reader = ProjectReader()
    load_people.load(s, reader, tmp_path, dry_run=True)
    assert [p for p, what in reader.asked if what == "groups"] == ["Example-Project", "Other"]


def test_a_work_item_load_keeps_the_iterations_and_fields_of_another_project(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    with sqlite3.connect(tmp_path / store.STORE_FILE) as db:
        db.execute("INSERT INTO iteration (path) VALUES ('Other\\Sprint 9')")
        db.execute(
            "INSERT INTO work_item_field (work_item_id, field, value, rev)"
            " VALUES (99999, 'Custom.RequirementIDs', 'R-1', 1)"
        )
    extra = dataclasses.replace(s, atc_requirement_field="Custom.RequirementIDs")
    load_work_items.load(extra, FakeReader(), tmp_path, dry_run=False, reload=True)
    with store.connect(tmp_path) as db:
        paths = {r[0] for r in db.execute("SELECT path FROM iteration")}
        kept = db.execute("SELECT value FROM work_item_field WHERE work_item_id = 99999").fetchall()
    assert "Other\\Sprint 9" in paths
    assert any(p.startswith("Example-Project") for p in paths)
    assert kept == [("R-1",)]


def test_the_work_item_load_runs_once_for_each_project_with_that_projects_settings(
    tmp_path: Path, monkeypatch: Any
) -> None:
    from cmkit import api, cli

    s = two_projects(tmp_path)
    ran: list[tuple[str | None, str | None]] = []

    def joined(folder: Path, repository: str | None) -> Any:
        return s if repository is None else dataclasses.replace(s, project=s.project_of(repository))

    def command(found: Any, dry_run: bool, as_json: bool, reload: bool = False) -> tuple[int, str]:
        ran.append((found.project, "dry" if dry_run else None))
        return (1 if found.project == "Other" else 0), f"Loaded {found.project}"

    monkeypatch.setattr(api, "joined_settings", joined)
    monkeypatch.setattr(load_work_items, "command", command)
    code = cli.main(["--workspace", str(tmp_path), "record", "load", "work-items", "--dry-run"])
    assert ran == [("Example-Project", "dry"), ("Other", "dry")]
    assert code == 1


def test_the_code_load_records_each_repository_with_its_project_and_branch(
    tmp_path: Path,
) -> None:
    s = two_projects(tmp_path)
    load_code.load(s, ProjectReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "SELECT name, project, integration_branch FROM managed_repository ORDER BY name"
        ).fetchall()
    assert rows == [
        ("Example-Project", "Example-Project", "DevMaster"),
        ("History", "Other", "line-a"),
    ]


def test_pipeline_policies_runs_once_for_each_project_on_its_own_repositories(
    tmp_path: Path, monkeypatch: Any
) -> None:
    from cmkit import api, cli
    from cmkit.pipeline import policies

    s = two_projects(tmp_path)
    ran: list[list[str]] = []

    def joined(folder: Path, repository: str | None) -> Any:
        return s

    def command(found: Any, as_json: bool, write: bool) -> tuple[int, str]:
        ran.append([r for r, _ in found.repositories()])
        return 0, "checked"

    monkeypatch.setattr(api, "joined_settings", joined)
    monkeypatch.setattr(policies, "command", command)
    code = cli.main(["--workspace", str(tmp_path), "pipeline", "policies"])
    assert (code, ran) == (0, [["Example-Project"], ["History"]])


def test_a_work_item_load_names_none_of_another_projects_work_items_absent(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    with sqlite3.connect(tmp_path / store.STORE_FILE) as db:
        db.execute("INSERT INTO work_item (id, rev, area_path) VALUES (99998, 1, 'Other\\Team')")
    result = load_work_items.load(s, FakeReader(), tmp_path, dry_run=True)
    assert 99998 not in result.absent_from_server
