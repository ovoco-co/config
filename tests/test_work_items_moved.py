"""Work item facts through the records session: the load, the readers, the scope, the export."""

from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.change import approval, listing, paths
from cmkit.database import records
from cmkit.database.work_items import Revision, ScopedWorkItems
from cmkit.record import export, load_work_items
from cmkit.store import store


def _revision(item: int, rev: int, state: str, by: str, area: str = "App") -> dict[str, Any]:
    return {
        "id": item,
        "rev": rev,
        "fields": {
            "System.WorkItemType": "Bug",
            "System.Title": f"Item {item}",
            "System.State": state,
            "System.ChangedBy": {"displayName": by, "uniqueName": f"corp\\{by.lower()}"},
            "System.ChangedDate": f"2026-12-0{rev}T10:00:00.250Z",
            "System.IterationPath": "App\\Sprint 1",
            "System.AreaPath": area,
            "Custom.Service": "Ledger",
        },
    }


class Reader:
    """A server with two items: one approved at its second revision, one in another area."""

    revisions_of = {
        7: [_revision(7, 1, "New", "Dev"), _revision(7, 2, "Approved", "Lead")],
        8: [_revision(8, 1, "New", "Dev", area="Other")],
    }

    def query_ids(self, project: str) -> list[int]:
        return [7, 8]

    def work_items(self, ids: list[int], fields: list[str]) -> list[dict[str, Any]]:
        return [self.revisions_of[i][-1] for i in ids if i in self.revisions_of]

    def revisions(self, project: str, work_item_id: int) -> list[dict[str, Any]]:
        return self.revisions_of[work_item_id]

    def work_item_type_states(self, project: str, kind: str) -> list[dict[str, Any]]:
        return [
            {"name": "New", "category": "Proposed"},
            {"name": "Approved", "category": "InProgress"},
        ]

    def iterations(self, project: str) -> dict[str, Any]:
        return {"path": "\\App\\Iteration", "children": [{"path": "\\App\\Iteration\\Sprint 1"}]}


SETTINGS: Any = SimpleNamespace(
    require_work_tracking=lambda: ("https://ado.example/dc", "App"),
    story_points_field="",
    severity_field="",
    planned_increment_field="",
    change_type_field="",
    cause_field="",
    board_priority_field="",
    found_in_release_field="",
    service_field="Custom.Service",
    service_change_field="",
    atc_requirement_field="",
    design_document_field="",
    svd_sections_folder="",
    proposed_fix_field="",
    workaround_field="",
)


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_the_load_keeps_each_revision_once_with_its_run(held: FakeRecords, tmp_path: Path) -> None:
    first = load_work_items.load(SETTINGS, Reader(), tmp_path, dry_run=False)
    assert first.new["work_item"] == 3 and first.new["work_item_state"] == 3
    assert held.load_runs.latest("work-items") == first.finished
    assert [f.value for f in held.work_items.fields("Custom.Service")] == ["Ledger", "Ledger"]
    assert [i.path for i in held.work_items.iterations()] == ["App", "App\\Sprint 1"]
    again = load_work_items.load(SETTINGS, Reader(), tmp_path, dry_run=False)
    assert again.new["work_item"] == 0
    assert held.commits == 2


def test_a_dry_run_keeps_nothing(held: FakeRecords, tmp_path: Path) -> None:
    load_work_items.load(SETTINGS, Reader(), tmp_path, dry_run=True)
    assert held.work_items.revisions() == [] and held.load_runs.latest("work-items") is None


def test_the_readers_ask_the_facts(held: FakeRecords, tmp_path: Path) -> None:
    load_work_items.load(SETTINGS, Reader(), tmp_path, dry_run=False)
    items, titles, latest = listing.facts()
    assert items[7] == ("Bug", None, "Approved") and titles[8] == "Item 8"
    assert latest[7] == ("Lead", "2026-12-02T10:00:00.250Z")
    assert approval.standing("Approved", [])[7].by == "Lead"
    assert paths.iterations()[7] == "App\\Sprint 1"


def test_a_project_s_scope_shows_its_own_items() -> None:
    from cmkit.database.work_items import MemoryWorkItems

    facts = MemoryWorkItems()
    facts.add([Revision(7, 1, area_path="App\\Team"), Revision(8, 1, area_path="Other")], [])
    facts.add([Revision(9, 1)], [])
    assert [r.id for r in ScopedWorkItems(facts, "app").latest()] == [7, 9]


def test_the_export_writes_the_work_items_from_the_facts(held: FakeRecords, tmp_path: Path) -> None:
    load_work_items.load(SETTINGS, Reader(), tmp_path, dry_run=False)
    store.create(tmp_path)
    out = tmp_path / "export"
    written = export.write(tmp_path, out, ["work_item", "iteration"], "app", "local")
    assert {w.file: w.rows for w in written} == {"work_item.csv": 3, "iteration.csv": 2}
    assert "Item 7" in (out / "work_item.csv").read_text(encoding="utf-8")
