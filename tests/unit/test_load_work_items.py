import copy
import json
from pathlib import Path
from typing import Any

import pytest

from cmkit import settings as settings_module
from cmkit.record import load_work_items, report
from cmkit.store import store, types
from tests.fakes import FakeReader


def workspace(folder: Path) -> settings_module.Settings:
    (folder / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n'
        '[work_tracking]\ncollection = "http://server/DefaultCollection"\n'
        'project = "Example-Project"\n'
    )
    store.create(folder)
    return settings_module.load(folder)


def counts(folder: Path) -> dict[str, int]:
    return store.status(folder)


def test_one_work_item_row_per_revision_and_one_state_row_per_state_change(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    rep = load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert rep.read == {"Feature": 5, "User Story": 1, "Bug": 2, "iteration": 4}
    # revisions: 216:2, 217:5, 218:2, 219:2, 220:2, 221:2, 222:3, 223:3 = 21 rows
    assert rep.new["work_item"] == 21
    with store.connect(tmp_path) as db:
        states = db.execute(
            "select rev, state, changed_by from work_item_state"
            " where work_item_id = 217 order by rev"
        ).fetchall()
    assert states == [(1, "New", "cm-lead"), (3, "Approved", "cm-lead")]
    assert counts(tmp_path)["load_run"] == 1


def test_a_repeat_load_adds_no_row(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    before = counts(tmp_path)
    calls_before = len(reader.calls)
    rep = load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert rep.new == {"work_item": 0, "work_item_state": 0, "iteration": 0}
    after = counts(tmp_path)
    assert after["work_item"] == before["work_item"]
    assert after["work_item_state"] == before["work_item_state"]
    assert after["load_run"] == before["load_run"] + 1
    assert not any(c.startswith("revisions") for c in reader.calls[calls_before:])


def test_a_changed_item_adds_only_its_new_rows(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    item = next(i for i in reader.items if i["id"] == 221)
    item["rev"] = 3
    item["fields"]["System.Rev"] = 3
    item["fields"]["System.State"] = "Approved"
    reader.revs[221] = reader.revs[221] + [
        {
            "id": 221,
            "rev": 3,
            "fields": {
                "System.State": "Approved",
                "System.ChangedDate": "2026-10-10T21:00:00Z",
                "System.ChangedBy": {"displayName": "Owner"},
                "System.Parent": 217,
                "System.Title": "Summary misses the last leg",
                "System.WorkItemType": "Bug",
                "System.CreatedDate": "2026-10-06T22:57:03.26Z",
            },
        }
    ]
    rep = load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert rep.new == {"work_item": 1, "work_item_state": 1, "iteration": 0}
    with store.connect(tmp_path) as db:
        rows = db.execute("select rev, state from work_item where id = 221 order by rev").fetchall()
        states = db.execute(
            "select rev, state, changed_by from work_item_state"
            " where work_item_id = 221 order by rev"
        ).fetchall()
    assert rows == [(1, "New"), (2, "New"), (3, "Approved")]
    assert states == [(1, "New", "cm-lead"), (3, "Approved", "Owner")]


def test_parents_absent_and_items_absent_from_the_server_are_listed(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    reader.remove(217)
    for item in reader.items:
        if item["fields"].get("System.Parent") == 217:
            item["fields"]["System.Parent"] = 999
            item["rev"] += 1
            item["fields"]["System.Rev"] = item["rev"]
    reader.revs.pop(221, None)
    rep = load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert rep.parents_absent == [220, 221]
    assert rep.absent_from_server == [217]
    assert rep.flagged()


def test_a_load_run_row_is_written_with_the_counts_and_dry_run_writes_nothing(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    rep = load_work_items.load(s, reader, tmp_path, dry_run=True)
    assert rep.dry_run
    assert rep.new["work_item"] == 21
    assert counts(tmp_path) == {t.name: 0 for t in types.RECORD_TYPES}
    rep = load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        row = db.execute("select loader, counts, dry_run from load_run").fetchone()
    assert row[0] == "work-items" and row[2] == 0
    assert json.loads(row[1])["new"] == rep.new


def test_a_failure_mid_way_leaves_the_store_as_it_was(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    broken = copy.deepcopy(reader)

    def explode(project: str, work_item_id: int) -> list[dict[str, Any]]:
        if work_item_id == 219:
            raise RuntimeError("server went away")
        return reader.revisions(project, work_item_id)

    broken.revisions = explode  # type: ignore[method-assign]
    with pytest.raises(RuntimeError):
        load_work_items.load(s, broken, tmp_path, dry_run=False)
    assert counts(tmp_path) == {t.name: 0 for t in types.RECORD_TYPES}


def test_a_project_with_no_work_items_writes_one_run_and_reports_zero(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.clear()
    rep = load_work_items.load(s, reader, tmp_path, dry_run=False)
    # The project's iterations are kept though it has no work items.
    assert rep.read == {"iteration": 4}
    assert rep.new == {"work_item": 0, "work_item_state": 0, "iteration": 4}
    assert not rep.flagged()
    assert counts(tmp_path) == {
        **{t.name: 0 for t in types.RECORD_TYPES},
        "load_run": 1,
        "iteration": 4,
    }
    assert reader.calls == ["query_ids", "work_items", "iterations"]


def test_the_load_writes_the_requirement_fields_current_value(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    (tmp_path / "settings.toml").write_text(
        (tmp_path / "settings.toml").read_text()
        + '[atc]\nrequirement_field = "Custom.Requirements"\n'
    )
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    for item in reader.items:
        if int(item["id"]) in (217, 220):
            item["fields"]["Custom.Requirements"] = f"view-llr-{item['id']}; view-llr-9"
    first = load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "SELECT work_item_id, field, value FROM work_item_field ORDER BY work_item_id"
        ).fetchall()
    assert rows == [
        (217, "Custom.Requirements", "view-llr-217; view-llr-9"),
        (220, "Custom.Requirements", "view-llr-220; view-llr-9"),
    ]
    assert first.read["work_item_field"] == 2 and first.new["work_item_field"] == 2
    for item in reader.items:
        if int(item["id"]) == 217:
            item["fields"]["Custom.Requirements"] = "view-llr-1"
    again = load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert again.read["work_item_field"] == 2 and again.new["work_item_field"] == 1
    assert "work_item_field 1" in report.text(again).splitlines()[2]


def test_a_load_with_no_named_field_counts_no_field_rows(tmp_path: Path) -> None:
    rep = load_work_items.load(workspace(tmp_path), FakeReader(), tmp_path, dry_run=False)
    assert "work_item_field" not in rep.read and "work_item_field" not in rep.new


def _parent_link(parent: int) -> dict[str, Any]:
    return {
        "rel": "System.LinkTypes.Hierarchy-Reverse",
        "url": f"http://server/DefaultCollection/_apis/wit/workItems/{parent}",
        "attributes": {"name": "Parent"},
    }


def test_each_revision_keeps_the_parent_its_relations_name(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    item = next(i for i in reader.items if i["id"] == 221)
    item["fields"]["System.Parent"] = 217
    fields = {
        "System.WorkItemType": "Bug",
        "System.Title": "Summary misses the last leg",
        "System.State": "New",
        "System.CreatedDate": "2026-10-06T22:57:03.26Z",
        "System.ChangedDate": "2026-10-06T22:57:03.26Z",
        "System.ChangedBy": {"displayName": "Owner"},
    }
    reader.revs[221] = [
        {"id": 221, "rev": 1, "fields": dict(fields)},
        {"id": 221, "rev": 2, "fields": dict(fields), "relations": [_parent_link(216)]},
    ]
    item["rev"] = 2
    item["fields"]["System.Rev"] = 2
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "select rev, parent_id from work_item where id = 221 order by rev"
        ).fetchall()
    assert rows == [(1, None), (2, 216)]


def _revisions_with_paths(reader: FakeReader, paths: list[str]) -> None:
    item = next(i for i in reader.items if i["id"] == 221)
    fields = {
        "System.WorkItemType": "Bug",
        "System.Title": "Summary misses the last leg",
        "System.State": "New",
        "System.CreatedDate": "2026-10-06T22:57:03.26Z",
        "System.ChangedDate": "2026-10-06T22:57:03.26Z",
        "System.ChangedBy": {"displayName": "Owner"},
    }
    reader.revs[221] = [
        {"id": 221, "rev": rev, "fields": dict(fields, **{"System.IterationPath": path})}
        for rev, path in enumerate(paths, start=1)
    ]
    item["rev"] = len(paths)
    item["fields"]["System.Rev"] = len(paths)
    item["fields"]["System.IterationPath"] = paths[-1]


def test_each_revision_keeps_its_iteration_path(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    _revisions_with_paths(reader, ["Example-Project", "Example-Project\\Increment 2"])
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "select rev, iteration_path from work_item where id = 221 order by rev"
        ).fetchall()
    assert rows == [(1, "Example-Project"), (2, "Example-Project\\Increment 2")]


def test_an_item_stored_at_its_current_revision_gets_its_iteration_path_once(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    _revisions_with_paths(reader, ["Example-Project", "Example-Project\\Increment 2"])
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("update work_item set iteration_path = null")
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "select rev, iteration_path from work_item where id = 221 order by rev"
        ).fetchall()
    assert rows == [(1, None), (2, "Example-Project\\Increment 2")]
    rep = load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert rep.new == {"work_item": 0, "work_item_state": 0, "iteration": 0}
    with store.connect(tmp_path) as db:
        again = db.execute(
            "select rev, iteration_path from work_item where id = 221 order by rev"
        ).fetchall()
    assert again == rows


DESIGN = "Custom.DesignDocument"


def designed(folder: Path) -> settings_module.Settings:
    """A workspace whose settings file names the design document field."""
    workspace(folder)
    text = (folder / "settings.toml").read_text()
    (folder / "settings.toml").write_text(text + f'design_document_field = "{DESIGN}"\n')
    return settings_module.load(folder)


def design_rows(folder: Path) -> list[tuple[int, str]]:
    with store.connect(folder) as db:
        return db.execute(
            "SELECT work_item_id, value FROM work_item_field WHERE field = ? ORDER BY 1", (DESIGN,)
        ).fetchall()


def test_the_load_asks_for_the_design_document_field_and_keeps_its_values(
    tmp_path: Path,
) -> None:
    s = designed(tmp_path)
    reader = FakeReader()
    for item in reader.items:
        if int(item["id"]) == 217:
            item["fields"][DESIGN] = "SDD-14 rev B"
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert DESIGN in reader.fields_asked
    assert design_rows(tmp_path) == [(217, "SDD-14 rev B")]


def test_without_the_line_the_load_asks_for_no_design_document_field(tmp_path: Path) -> None:
    reader = FakeReader()
    load_work_items.load(workspace(tmp_path), reader, tmp_path, dry_run=False)
    assert DESIGN not in reader.fields_asked


def test_the_load_names_the_settings_named_fields_it_read_in_its_counts(tmp_path: Path) -> None:
    load_work_items.load(designed(tmp_path), FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        counts = json.loads(db.execute("SELECT counts FROM load_run").fetchone()[0])
    assert counts["fields"] == [DESIGN]


def test_a_design_document_cleared_on_the_server_leaves_no_row_after_the_next_load(
    tmp_path: Path,
) -> None:
    s = designed(tmp_path)
    reader = FakeReader()
    item = next(i for i in reader.items if int(i["id"]) == 217)
    item["fields"][DESIGN] = "SDD-14 rev B"
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    del item["fields"][DESIGN]
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert design_rows(tmp_path) == []


def _revisions_with(reader: FakeReader, changes: list[dict[str, Any]]) -> None:
    """Give work item 221 one revision per change, each with the fields the change states."""
    _revisions_with_paths(reader, ["Example-Project"] * len(changes))
    for revision, change in zip(reader.revs[221], changes, strict=True):
        revision["fields"].update(change)
    item = next(i for i in reader.items if i["id"] == 221)
    item["fields"].update(changes[-1])


def test_each_revision_keeps_its_area_path_points_and_severity(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    _revisions_with(
        reader,
        [
            {"System.AreaPath": "Example-Project"},
            {
                "System.AreaPath": "Example-Project\\Team A",
                "Microsoft.VSTS.Scheduling.StoryPoints": 3.0,
                "Microsoft.VSTS.Common.Severity": "3 - Medium",
            },
            {
                "System.AreaPath": "Example-Project\\Team A",
                "Microsoft.VSTS.Scheduling.StoryPoints": 5.0,
                "Microsoft.VSTS.Common.Severity": "2 - High",
            },
        ],
    )
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "select rev, area_path, story_points, severity from work_item"
            " where id = 221 order by rev"
        ).fetchall()
    assert rows == [
        (1, "Example-Project", None, None),
        (2, "Example-Project\\Team A", 3.0, "3 - Medium"),
        (3, "Example-Project\\Team A", 5.0, "2 - High"),
    ]


def test_categories_take_the_servers_and_keep_a_held_state_the_type_no_longer_lists() -> None:
    listed = {
        "Bug": [
            {"name": "New", "category": "Proposed"},
            {"name": "Closed", "category": "Completed"},
        ]
    }
    held = {("Bug", "New"): "Proposed", ("Bug", "Triaged"): "Proposed"}
    found, unlisted = load_work_items.categories(listed, held)
    assert found == {
        ("Bug", "New"): "Proposed",
        ("Bug", "Closed"): "Completed",
        ("Bug", "Triaged"): "Proposed",
    }
    assert unlisted == [("Bug", "Triaged")]


def test_each_revision_keeps_its_states_category_and_the_store_keeps_each_types_states(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        categories = set(db.execute("select distinct state, state_category from work_item"))
        kept = db.execute("select count(*) from work_item_state_category").fetchone()[0]
        bug = db.execute(
            "select category from work_item_state_category"
            " where type = 'Bug' and state = 'Resolved'"
        ).fetchone()
    assert categories <= {("New", "Proposed"), ("Approved", "Proposed")} and categories
    assert kept == 17
    assert bug == ("Resolved",)


def test_a_held_state_the_type_no_longer_lists_keeps_its_category_and_is_named(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("insert into work_item_state_category values ('Bug', 'Triaged', 'Proposed')")
        db.commit()
    result = load_work_items.load(s, FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        kept = db.execute(
            "select category from work_item_state_category where state = 'Triaged'"
        ).fetchone()
    assert kept == ("Proposed",)
    assert result.states_unlisted == ["Bug: Triaged"]
    assert "States the server no longer lists: Bug: Triaged" in report.text(result)


def test_iteration_rows_name_each_iteration_as_a_work_item_does_with_its_days() -> None:
    tree = {
        "name": "Example-Project",
        "path": "\\Example-Project\\Iteration",
        "children": [
            {
                "name": "PI 71",
                "path": "\\Example-Project\\Iteration\\PI 71",
                "children": [
                    {
                        "name": "Sprint 1",
                        "path": "\\Example-Project\\Iteration\\PI 71\\Sprint 1",
                        "attributes": {
                            "startDate": "2026-11-02T00:00:00Z",
                            "finishDate": "2026-11-13T00:00:00Z",
                        },
                    }
                ],
            }
        ],
    }
    assert load_work_items.iteration_rows(tree) == [
        ("Example-Project", None, None),
        ("Example-Project\\PI 71", None, None),
        ("Example-Project\\PI 71\\Sprint 1", "2026-11-02", "2026-11-13"),
    ]


def test_the_load_keeps_the_projects_iterations(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    load_work_items.load(s, FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute("select path, start, finish from iteration order by path").fetchall()
    assert rows == [
        ("Example-Project", None, None),
        ("Example-Project\\Iteration 1", "2026-10-05", "2026-10-16"),
        ("Example-Project\\Iteration 2", "2026-10-19", "2026-10-30"),
        ("Example-Project\\Iteration 3", None, None),
    ]


def _emptied(folder: Path) -> None:
    """Clear the values a store made before this load kept them would lack."""
    with store.connect(folder) as db:
        db.execute(
            "update work_item set area_path = null, story_points = null,"
            " severity = null, state_category = null"
        )
        db.commit()


def test_reload_fills_the_values_of_the_revisions_the_store_has_and_counts_them(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    _revisions_with(
        reader,
        [
            {"System.AreaPath": "Example-Project\\Team A"},
            {
                "System.AreaPath": "Example-Project\\Team A",
                "Microsoft.VSTS.Scheduling.StoryPoints": 2.0,
            },
        ],
    )
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    _emptied(tmp_path)
    plain = load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        empty = db.execute("select count(*) from work_item where state_category is null").fetchone()
    assert "filled" not in plain.new and empty[0] > 0
    filled = load_work_items.load(s, reader, tmp_path, dry_run=False, reload=True)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "select rev, area_path, story_points, state_category from work_item"
            " where id = 221 order by rev"
        ).fetchall()
        left = db.execute("select count(*) from work_item where state_category is null").fetchone()
    assert rows == [
        (1, "Example-Project\\Team A", None, "Proposed"),
        (2, "Example-Project\\Team A", 2.0, "Proposed"),
    ]
    assert left == (0,)
    assert filled.new["filled"] == empty[0]
    again = load_work_items.load(s, reader, tmp_path, dry_run=False, reload=True)
    assert again.new["filled"] == 0


def _planned(folder: Path) -> settings_module.Settings:
    from dataclasses import replace

    return replace(
        workspace(folder),
        planned_increment_field="Custom.PI",
        category_field="CR Type",
        field_map={"CR Type": "Custom.CRType"},
    )


def test_each_revision_keeps_its_increment_and_its_change_type(tmp_path: Path) -> None:
    s = _planned(tmp_path)
    reader = FakeReader()
    _revisions_with(
        reader,
        [
            {"Custom.CRType": "Enhancement"},
            {"Custom.CRType": "Enhancement", "Custom.PI": "PI-1"},
        ],
    )
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "select rev, planned_increment, change_type from work_item where id = 221 order by rev"
        ).fetchall()
    assert rows == [(1, None, "Enhancement"), (2, "PI-1", "Enhancement")]


def test_reload_fills_the_increment_and_the_change_type(tmp_path: Path) -> None:
    s = _planned(tmp_path)
    reader = FakeReader()
    _revisions_with(reader, [{"Custom.CRType": "Defect", "Custom.PI": "PI-2"}])
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("update work_item set planned_increment = null, change_type = null")
        db.commit()
    load_work_items.load(s, reader, tmp_path, dry_run=False, reload=True)
    with store.connect(tmp_path) as db:
        row = db.execute(
            "select planned_increment, change_type from work_item where id = 221"
        ).fetchone()
    assert row == ("PI-2", "Defect")


def _duplicate_of(number: int) -> list[dict[str, Any]]:
    url = f"http://server/DefaultCollection/_apis/wit/workItems/{number}"
    return [{"rel": "System.LinkTypes.Duplicate-Reverse", "url": url}]


def test_each_revision_keeps_its_cause_priority_found_in_release_and_duplicate_of(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    _revisions_with(
        reader,
        [
            {"Custom.Cause": "Design"},
            {"Custom.Cause": "Design", "Custom.BoardPriority": "2", "Custom.FoundInRelease": "R-1"},
        ],
    )
    reader.revs[221][1]["relations"] = _duplicate_of(217)
    found = load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "select rev, cause, board_priority, found_in_release, duplicate_of from work_item"
            " where id = 221 order by rev"
        ).fetchall()
    assert rows == [(1, "Design", None, None, None), (2, "Design", "2", "R-1", 217)]
    assert found.duplicates_absent == []


def test_a_duplicate_of_a_work_item_the_store_lacks_is_named_and_flags_the_load(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    _revisions_with(reader, [{"Custom.Cause": "Design"}])
    reader.revs[221][0]["relations"] = _duplicate_of(9999)
    found = load_work_items.load(s, reader, tmp_path, dry_run=False)
    assert (found.duplicates_absent, found.flagged()) == ([9999], True)
    assert "Duplicates of work items absent from the store: 9999" in report.text(found)


def test_reload_fills_the_problem_values(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    _revisions_with(reader, [{"Custom.Cause": "Interface", "Custom.BoardPriority": "1"}])
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("update work_item set cause = null, board_priority = null")
        db.commit()
    load_work_items.load(s, reader, tmp_path, dry_run=False, reload=True)
    with store.connect(tmp_path) as db:
        row = db.execute("select cause, board_priority from work_item where id = 221").fetchone()
    assert row == ("Interface", "1")


FIX, WORKAROUND = "Microsoft.VSTS.CMMI.ProposedFix", "Custom.Workaround"


def test_the_load_asks_for_the_fix_and_workaround_only_with_the_svd_section(
    tmp_path: Path,
) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    plain = FakeReader()
    load_work_items.load(workspace(tmp_path / "a"), plain, tmp_path / "a", dry_run=False)
    assert FIX not in plain.fields_asked and WORKAROUND not in plain.fields_asked
    folder = tmp_path / "b"
    workspace(folder)
    text = (folder / "settings.toml").read_text()
    (folder / "settings.toml").write_text(text + '[svd]\nsections_folder = "svd"\n')
    with_svd = FakeReader()
    load_work_items.load(settings_module.load(folder), with_svd, folder, dry_run=False)
    assert FIX in with_svd.fields_asked and WORKAROUND in with_svd.fields_asked


def test_a_work_item_the_server_no_longer_has_is_left_out_and_named(tmp_path: Path) -> None:
    from cmkit.ado import ServerError

    s = workspace(tmp_path)

    class GoneReader(FakeReader):
        def revisions(self, project: str, work_item_id: int) -> list[dict[str, Any]]:
            if work_item_id == 217:
                raise ServerError("http://server answered 404 for http://server/revisions")
            return super().revisions(project, work_item_id)

    rep = load_work_items.load(s, GoneReader(), tmp_path, dry_run=False)
    assert rep.absent_from_server == [217]
    with store.connect(tmp_path) as db:
        assert db.execute("select count(*) from work_item where id = 217").fetchone() == (0,)
        assert db.execute("select count(*) from work_item").fetchone()[0] > 0


def test_another_server_fault_on_the_revisions_still_stops_the_load(tmp_path: Path) -> None:
    from cmkit.ado import ServerError

    s = workspace(tmp_path)

    class FaultReader(FakeReader):
        def revisions(self, project: str, work_item_id: int) -> list[dict[str, Any]]:
            raise ServerError("http://server answered 500 for http://server/revisions")

    with pytest.raises(ServerError):
        load_work_items.load(s, FaultReader(), tmp_path, dry_run=False)


def test_a_work_item_the_server_no_longer_has_is_no_parent_of_the_items_beneath_it(
    tmp_path: Path,
) -> None:
    from cmkit.ado import ServerError

    s = workspace(tmp_path)

    class GoneReader(FakeReader):
        def revisions(self, project: str, work_item_id: int) -> list[dict[str, Any]]:
            if work_item_id == 217:
                raise ServerError("http://server answered 404 for http://server/revisions")
            return super().revisions(project, work_item_id)

    rep = load_work_items.load(s, GoneReader(), tmp_path, dry_run=False)
    assert rep.parents_absent == [220, 221]
