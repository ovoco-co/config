from datetime import date, datetime

import pytest

from cmkit.errors import Failure
from cmkit.warehouse import facts, history


def test_a_value_that_is_not_a_whole_number_is_refused_naming_its_file_field_and_value() -> None:
    assert facts.number("install.csv", "id", "12") == 12
    with pytest.raises(Failure, match="^install.csv: id 1.5 is not a whole number"):
        facts.number("install.csv", "id", "1.5")


def test_a_time_with_a_zone_is_utc_with_none_and_text_that_is_no_time_is_refused() -> None:
    from datetime import datetime

    file = "work_item_state.csv"
    assert facts.moment(file, "changed_at", "2026-10-01T09:00:00+02:00") == datetime(2026, 10, 1, 7)
    assert facts.moment(file, "changed_at", "2026-10-01T09:00:00") == datetime(2026, 10, 1, 9)
    assert facts.moment(file, "changed_at", None) is None
    with pytest.raises(Failure, match="^work_item_state.csv: changed_at soon is not a time"):
        facts.moment(file, "changed_at", "soon")


def test_a_day_is_read_as_a_date_and_text_that_is_no_day_is_refused() -> None:
    from datetime import date

    assert facts.day("install.csv", "date", "2026-10-05") == date(2026, 10, 5)
    assert facts.day("install.csv", "date", None) is None
    with pytest.raises(Failure, match="^install.csv: date 5 October is not a day"):
        facts.day("install.csv", "date", "5 October")


ITEMS: list[dict[str, str | None]] = [
    {"id": "101", "rev": "1", "type": "Feature"},
    {"id": "101", "rev": "3", "type": "Epic"},
    {"id": "102", "rev": "1", "type": "Bug"},
]
STATES: list[dict[str, str | None]] = [
    {"work_item_id": "102", "rev": "1", "state": "New", "changed_by": "Kel", "changed_at": None},
    {
        "work_item_id": "101",
        "rev": "2",
        "state": "Approved",
        "changed_by": "Fen",
        "changed_at": None,
    },
    {"work_item_id": "101", "rev": "1", "state": "New", "changed_by": "Kel", "changed_at": None},
]


def test_the_transitions_come_in_order_of_work_item_and_revision() -> None:
    rows = facts.transitions(ITEMS, STATES, "Demo 2026-10-19T00:00:00Z")
    assert [(r["work_item_number"], r["revision"]) for r in rows] == [(101, 1), (101, 2), (102, 1)]


def test_a_transitions_from_state_is_the_items_previous_state_and_its_first_has_none() -> None:
    rows = facts.transitions(ITEMS, STATES, "Demo")
    assert [(r["from_state"], r["to_state"]) for r in rows] == [
        (None, "New"),
        ("New", "Approved"),
        (None, "New"),
    ]


def test_a_transitions_type_is_its_revisions_else_its_latest_revisions() -> None:
    later = {**STATES[1], "rev": "4", "state": "Closed"}
    rows = facts.transitions(ITEMS, [*STATES, later], "Demo")
    assert [(r["revision"], r["work_item_type"]) for r in rows] == [
        (1, "Feature"),
        (2, "Epic"),
        (4, "Epic"),
        (1, "Bug"),
    ]


def install(number: str, system: str, on: str = "2026-03-05") -> dict[str, str | None]:
    return {
        "id": number,
        "site": "Site A",
        "system": system,
        "release": "Planner 1.0",
        "updates": None,
        "media": "Disc",
        "date": on,
        "installed_by": "Jem",
        "case_name": "Case 1",
    }


def versions() -> dict[str, list[history.Version]]:
    return {
        "dim_site": [history.Version(1, "site a", datetime(2026, 3, 1), None)],
        "dim_site_system": [
            history.Version(10, "system one", datetime(2026, 3, 1), datetime(2026, 3, 10)),
            history.Version(11, "system one", datetime(2026, 3, 10), None),
        ],
        "dim_product_version": [history.Version(20, "planner 1.0", datetime(2026, 3, 1), None)],
    }


def test_an_installs_site_system_and_release_each_join_their_dimension_by_its_day() -> None:
    rows, _ = facts.installs([install("1", "System One", "2026-03-12")], versions(), "Demo")
    keys = (
        rows[0]["dim_site_key"],
        rows[0]["dim_site_system_key"],
        rows[0]["dim_product_version_key"],
    )
    assert keys == (1, 11, 20)
    rows, _ = facts.installs([install("1", "System One", "2026-03-05")], versions(), "Demo")
    assert rows[0]["dim_site_system_key"] == 10


def test_the_installs_come_in_order_of_install_number() -> None:
    records = [install("3", "System One"), install("1", "System One"), install("2", "System One")]
    rows, _ = facts.installs(records, versions(), "Demo")
    assert [r["install_number"] for r in rows] == [1, 2, 3]


IDENTITY = ("install_number",)
ROW = {
    "install_number": 1,
    "dim_site_key": 1,
    "evidence_origin": "observed",
    "observed_in_run": "A",
}


def test_a_fact_row_the_table_lacks_is_added() -> None:
    found = facts.changes([ROW], {}, IDENTITY)
    assert (found.added, found.changed, found.unchanged) == ([ROW], [], 0)


def test_a_fact_row_equal_but_for_its_export_is_unchanged() -> None:
    held = {(1,): {**ROW, "observed_in_run": "an earlier export"}}
    found = facts.changes([ROW], held, IDENTITY)
    assert (found.added, found.changed, found.unchanged) == ([], [], 1)


def test_a_fact_row_held_with_the_unknown_key_and_now_joined_is_changed() -> None:
    held = {(1,): {**ROW, "dim_site_key": -1}}
    found = facts.changes([ROW], held, IDENTITY)
    assert (found.added, found.changed, found.unchanged) == ([], [ROW], 0)


def test_a_transition_row_has_its_time_in_utc_who_moved_it_and_where_it_came_from() -> None:
    moved = {**STATES[2], "changed_at": "2026-10-01T09:00:00+02:00"}
    assert facts.transitions(ITEMS, [moved], "Demo 2026-10-19T00:00:00Z", "south", "Demo") == [
        {
            "work_item_number": 101,
            "revision": 1,
            "work_item_type": "Epic",
            "from_state": None,
            "to_state": "New",
            "changed_at": datetime(2026, 10, 1, 7),
            "changed_by": "Kel",
            "parent_number": None,
            "iteration_path": None,
            "area_path": None,
            "story_points": None,
            "severity": None,
            "state_category": None,
            "title": None,
            "planned_increment": None,
            "change_type": None,
            "cause": None,
            "board_priority": None,
            "found_in_release": None,
            "duplicate_of": None,
            "evidence_origin": "observed",
            "observed_in_run": "Demo 2026-10-19T00:00:00Z",
            "network": "south",
            "workspace": "Demo",
        }
    ]


def test_an_install_row_has_each_field_as_the_export_spells_it_and_where_it_came_from() -> None:
    from datetime import date

    record = {**install("1", "System One", "2026-03-12"), "updates": "Patch 1;Patch 2"}
    rows, unknown = facts.installs(
        [record], versions(), "Demo 2026-10-19T00:00:00Z", "north", "Demo"
    )
    assert (rows, unknown) == (
        [
            {
                "install_number": 1,
                "dim_site_key": 1,
                "dim_site_system_key": 11,
                "dim_product_version_key": 20,
                "site": "Site A",
                "site_system": "System One",
                "release": "Planner 1.0",
                "updates": "Patch 1;Patch 2",
                "media": "Disc",
                "installed_on": date(2026, 3, 12),
                "installed_by": "Jem",
                "case_name": "Case 1",
                "evidence_origin": "observed",
                "observed_in_run": "Demo 2026-10-19T00:00:00Z",
                "network": "north",
                "workspace": "Demo",
            }
        ],
        [],
    )


def test_an_install_with_a_blank_site_names_no_site_and_takes_the_unknown_key() -> None:
    rows, unknown = facts.installs(
        [{**install("4", "System One"), "site": " "}], versions(), "Demo"
    )
    assert (rows[0]["dim_site_key"], unknown) == (history.UNKNOWN, ["install 4 names no site"])


def test_two_fact_rows_each_equal_to_its_held_row_are_counted_as_two_unchanged() -> None:
    second = {**ROW, "install_number": 2}
    held = {(1,): ROW, (2,): second}
    found = facts.changes([ROW, second], held, IDENTITY)
    assert (found.added, found.changed, found.unchanged) == ([], [], 2)


def test_a_transitions_type_is_its_items_highest_revisions_whatever_order_the_file_has() -> None:
    items: list[dict[str, str | None]] = [
        {"id": "101", "rev": "3", "type": "Epic"},
        {"id": "102", "rev": "1", "type": "Bug"},
        {"id": "101", "rev": "1", "type": "Feature"},
    ]
    moved = {**STATES[1], "rev": "2"}
    later = {**STATES[1], "rev": "4", "state": "Closed"}
    rows = facts.transitions(items, [moved, later], "Demo")
    assert [(r["revision"], r["work_item_type"]) for r in rows] == [(2, "Epic"), (4, "Epic")]


PARENTED: list[dict[str, str | None]] = [
    {"id": "302", "rev": "1", "type": "Bug", "parent_id": "301"},
    {"id": "302", "rev": "2", "type": "Bug", "parent_id": "305"},
]
MOVES: list[dict[str, str | None]] = [
    {"work_item_id": "302", "rev": "1", "state": "New", "changed_by": "Kel", "changed_at": None},
    {"work_item_id": "302", "rev": "2", "state": "Active", "changed_by": "Fen", "changed_at": None},
]


def test_a_transitions_parent_is_the_work_items_parent_at_that_revision() -> None:
    rows = facts.transitions(PARENTED, MOVES, "Demo")
    assert [r["parent_number"] for r in rows] == [301, 305]


def test_a_transition_whose_revision_has_no_work_item_row_takes_the_latest_revisions_parent() -> (
    None
):
    items = [PARENTED[0], {**PARENTED[1], "rev": "3"}]
    later = {**MOVES[1], "rev": "4", "state": "Closed"}
    rows = facts.transitions(items, [MOVES[1], later], "Demo")
    assert [(r["revision"], r["parent_number"]) for r in rows] == [(2, 305), (4, 305)]


def test_a_transitions_parent_is_its_items_highest_revisions_whatever_order_the_file_has() -> None:
    items = [{**PARENTED[1], "rev": "3"}, PARENTED[0]]
    later = {**MOVES[1], "rev": "4", "state": "Closed"}
    rows = facts.transitions(items, [MOVES[1], later], "Demo")
    assert [(r["revision"], r["parent_number"]) for r in rows] == [(2, 305), (4, 305)]


def test_a_transition_of_a_work_item_with_no_parent_has_no_parent_number() -> None:
    items = [{**PARENTED[0], "parent_id": None}, {**PARENTED[1], "parent_id": ""}]
    rows = facts.transitions(items, MOVES, "Demo")
    assert [r["parent_number"] for r in rows] == [None, None]


def test_a_work_items_parent_that_is_no_whole_number_is_refused_naming_its_file_and_field() -> None:
    items = [{**PARENTED[0], "parent_id": "301a"}]
    with pytest.raises(Failure, match="^work_item.csv: parent_id 301a is not a whole number"):
        facts.transitions(items, MOVES[:1], "Demo")


REPARENTED: list[dict[str, str | None]] = [
    {"id": "401", "rev": "1", "type": "Bug", "parent_id": None},
    {"id": "401", "rev": "2", "type": "Bug", "parent_id": "405"},
    {"id": "401", "rev": "3", "type": "Bug", "parent_id": "409"},
]
REMOVES: list[dict[str, str | None]] = [
    {"work_item_id": "401", "rev": "1", "state": "New", "changed_by": "Kel", "changed_at": None},
    {"work_item_id": "401", "rev": "2", "state": "Active", "changed_by": "Fen", "changed_at": None},
]


def move(item: str, rev: str) -> dict[str, str | None]:
    """Return a move of the work item to New at that revision."""
    return {
        "work_item_id": item,
        "rev": rev,
        "state": "New",
        "changed_by": "Kel",
        "changed_at": None,
    }


def test_a_work_items_latest_transition_takes_its_latest_revisions_parent_the_rest_their_own() -> (
    None
):
    rows = facts.transitions(REPARENTED, REMOVES, "Demo")
    assert [(r["revision"], r["parent_number"]) for r in rows] == [(1, None), (2, 409)]


def test_a_work_items_latest_transition_takes_its_latest_revisions_type() -> None:
    items = [*REPARENTED[:2], {**REPARENTED[2], "type": "Feature"}]
    rows = facts.transitions(items, REMOVES, "Demo")
    assert [(r["revision"], r["work_item_type"]) for r in rows] == [(1, "Bug"), (2, "Feature")]


def test_a_later_move_gives_the_transition_that_was_latest_its_own_revisions_parent_again() -> None:
    later = {**REMOVES[1], "rev": "3", "state": "Closed"}
    items = [*REPARENTED[:2], {**REPARENTED[2], "type": "Feature"}]
    rows = facts.transitions(items, [*REMOVES, later], "Demo")
    assert [(r["revision"], r["work_item_type"], r["parent_number"]) for r in rows] == [
        (1, "Bug", None),
        (2, "Bug", 405),
        (3, "Feature", 409),
    ]


def test_each_work_items_own_latest_transition_takes_its_latest_revision_beside_another_item() -> (
    None
):
    items: list[dict[str, str | None]] = [
        {"id": "801", "rev": "1", "type": "Bug", "parent_id": None},
        {"id": "801", "rev": "2", "type": "Bug", "parent_id": "805"},
        {"id": "801", "rev": "3", "type": "Feature", "parent_id": "809"},
        {"id": "802", "rev": "1", "type": "Bug", "parent_id": None},
    ]
    moves = [move(item, rev) for item, rev in (("801", "1"), ("801", "2"), ("802", "1"))]
    rows = facts.transitions(items, moves, "Demo")
    assert [
        (r["work_item_number"], r["revision"], r["work_item_type"], r["parent_number"])
        for r in rows
    ] == [(801, 1, "Bug", None), (801, 2, "Feature", 809), (802, 1, "Bug", None)]


def test_a_transition_before_the_last_with_no_row_of_its_own_takes_the_latest_revisions() -> None:
    items: list[dict[str, str | None]] = [
        {"id": "601", "rev": "1", "type": "Bug", "parent_id": None},
        {"id": "601", "rev": "3", "type": "Epic", "parent_id": "605"},
        {"id": "601", "rev": "4", "type": "Feature", "parent_id": "609"},
    ]
    moves = [move("601", rev) for rev in ("1", "2", "4")]
    rows = facts.transitions(items, moves, "Demo")
    assert [(r["revision"], r["work_item_type"], r["parent_number"]) for r in rows] == [
        (1, "Bug", None),
        (2, "Feature", 609),
        (4, "Feature", 609),
    ]


def test_a_work_item_with_moves_and_no_row_in_work_item_csv_has_no_type_and_no_parent() -> None:
    moves = [move("701", rev) for rev in ("1", "2")]
    rows = facts.transitions([], moves, "Demo")
    assert [(r["work_item_type"], r["parent_number"]) for r in rows] == [(None, None)] * 2


def test_a_held_transition_with_no_parent_found_with_one_is_changed_and_with_none_unchanged() -> (
    None
):
    identity = ("work_item_number", "revision")
    held = {(302, 1): {"work_item_number": 302, "revision": 1, "parent_number": None}}
    under = {"work_item_number": 302, "revision": 1, "parent_number": 301}
    alone = {**under, "parent_number": None}
    found = (facts.changes([under], held, identity), facts.changes([alone], held, identity))
    assert [(f.changed, f.unchanged) for f in found] == [([under], 0), ([], 1)]


VALUED: list[dict[str, str | None]] = [
    {
        "id": "101",
        "rev": "1",
        "type": "Feature",
        "state": "New",
        "parent_id": None,
        "changed": "2026-10-05T09:00:00Z",
        "iteration_path": "P\\Iteration 1",
        "area_path": "P\\Team A",
        "story_points": "3.0",
        "severity": None,
        "state_category": "Proposed",
    },
    {
        "id": "101",
        "rev": "2",
        "type": "Feature",
        "state": "Approved",
        "parent_id": "7",
        "changed": "2026-10-06T09:00:00Z",
        "iteration_path": "P\\Iteration 2",
        "area_path": "P\\Team A",
        "story_points": "5",
        "severity": None,
        "state_category": "Proposed",
    },
]


def test_a_revision_row_has_its_values_points_as_a_number_and_its_time_in_utc() -> None:
    rows = facts.revisions(VALUED, "Demo", "south", "Demo")
    assert [(r["revision"], r["iteration_path"], r["story_points"]) for r in rows] == [
        (1, "P\\Iteration 1", 3.0),
        (2, "P\\Iteration 2", 5.0),
    ]
    assert rows[1] == {
        "work_item_number": 101,
        "revision": 2,
        "changed_at": datetime(2026, 10, 6, 9),
        "work_item_type": "Feature",
        "state": "Approved",
        "state_category": "Proposed",
        "parent_number": 7,
        "iteration_path": "P\\Iteration 2",
        "area_path": "P\\Team A",
        "story_points": 5.0,
        "severity": None,
        "title": None,
        "planned_increment": None,
        "change_type": None,
        "cause": None,
        "board_priority": None,
        "found_in_release": None,
        "duplicate_of": None,
        "evidence_origin": "observed",
        "observed_in_run": "Demo",
        "network": "south",
        "workspace": "Demo",
    }


def test_points_that_are_not_a_number_are_refused_naming_the_file_field_and_value() -> None:
    with pytest.raises(Failure, match="^work_item.csv: story_points five is not a number"):
        facts.revisions([{**VALUED[0], "story_points": "five"}], "Demo")


def test_a_transition_has_the_values_of_its_revision_else_of_the_latest_revision_before_it() -> (
    None
):
    states = [
        {"work_item_id": "101", "rev": "1", "state": "New", "changed_by": "K", "changed_at": None},
        {
            "work_item_id": "101",
            "rev": "2",
            "state": "Approved",
            "changed_by": "K",
            "changed_at": None,
        },
        {
            "work_item_id": "101",
            "rev": "4",
            "state": "Closed",
            "changed_by": "K",
            "changed_at": None,
        },
    ]
    rows = facts.transitions(VALUED, states, "Demo")
    assert [
        (r["revision"], r["iteration_path"], r["story_points"], r["state_category"]) for r in rows
    ] == [
        (1, "P\\Iteration 1", 3.0, "Proposed"),
        (2, "P\\Iteration 2", 5.0, "Proposed"),
        (4, "P\\Iteration 2", 5.0, "Proposed"),
    ]


def test_the_iterations_are_dimension_records_with_their_days() -> None:
    iterations: list[dict[str, str | None]] = [
        {"path": "P\\Iteration 1", "start": "2026-10-05", "finish": "2026-10-16"},
        {"path": "P", "start": None, "finish": None},
    ]
    assert facts.iteration_records(iterations) == [
        {
            "Name": "P\\Iteration 1",
            "start": date(2026, 10, 5),
            "finish": date(2026, 10, 16),
            "increment": None,
        },
        {"Name": "P", "start": None, "finish": None, "increment": None},
    ]


def test_the_area_paths_are_the_ones_the_revisions_name_once_each() -> None:
    assert facts.area_records([*VALUED, {**VALUED[0], "area_path": None}]) == [
        {"Name": "P\\Team A"}
    ]


def test_a_revision_row_has_its_title_increment_and_change_type_and_none_where_absent() -> None:
    planned = {**VALUED[1], "title": "Plan", "planned_increment": "PI-1", "change_type": "Defect"}
    rows = facts.revisions([VALUED[0], planned], "Demo")
    assert [(r["title"], r["planned_increment"], r["change_type"]) for r in rows] == [
        (None, None, None),
        ("Plan", "PI-1", "Defect"),
    ]


def test_a_release_row_has_its_work_item_tag_repository_and_time_in_utc() -> None:
    record: dict[str, str | None] = {
        "work_item_id": "217",
        "tag": "R-2",
        "repository": "Repo",
        "tagged_at": "2026-10-11T08:00:00Z",
    }
    assert facts.releases([record], "Demo", "south", "Demo") == [
        {
            "work_item_number": 217,
            "tag": "R-2",
            "repository": "Repo",
            "tagged_at": datetime(2026, 10, 11, 8),
            "evidence_origin": "observed",
            "observed_in_run": "Demo",
            "network": "south",
            "workspace": "Demo",
        }
    ]


def test_an_objective_row_has_its_values_committed_as_a_flag_and_its_load_in_utc() -> None:
    record: dict[str, str | None] = {
        "increment": "PI-1",
        "area_path": "P\\Team A",
        "objective": "Plan by day",
        "committed": "1",
        "planned": "8",
        "achieved": None,
        "loaded_at": "2026-10-01T00:00:00Z",
    }
    row = facts.objectives([record], "Demo", "south", "Demo")[0]
    assert {k: row[k] for k in ("committed", "planned", "achieved", "loaded_at")} == {
        "committed": True,
        "planned": 8,
        "achieved": None,
        "loaded_at": datetime(2026, 10, 1),
    }


def test_an_iteration_gets_the_increment_whose_path_is_its_own_or_holds_it() -> None:
    records: list[dict[str, str | None]] = [
        {"path": "P\\PI 1", "start": "2026-10-05", "finish": "2026-10-30"},
        {"path": "P\\PI 1\\Sprint 1", "start": "2026-10-05", "finish": "2026-10-16"},
        {"path": "P\\PI 10", "start": None, "finish": None},
    ]
    found = facts.iteration_records(records, {"PI-1": "P\\pi 1"})
    assert [r["increment"] for r in found] == ["PI-1", "PI-1", None]


def test_a_measure_row_has_its_runs_build_and_commit_and_one_with_no_run_is_left_out() -> None:
    runs: list[dict[str, str | None]] = [
        {
            "folder": "Repo/Demo/120/999",
            "repository": "Repo",
            "project": "Demo",
            "build_id": "999",
            "job_attempt": "1",
            "branch": "refs/heads/DevMaster",
            "commit_hash": "4b4f1332",
        }
    ]
    found: list[dict[str, str | None]] = [
        {
            "folder": "Repo/Demo/120/999",
            "kind": "traceability-summary",
            "part": None,
            "measure": "orphan_count",
            "value": "3.0",
        },
        {"folder": "Gone/1", "kind": "x", "part": None, "measure": "y", "value": "1"},
    ]
    rows = facts.atc_measures(runs, found, "Demo", "south", "Demo")
    assert [
        {k: r[k] for k in ("repository", "build_id", "job_attempt", "commit_hash", "part", "value")}
        for r in rows
    ] == [
        {
            "repository": "Repo",
            "build_id": "999",
            "job_attempt": 1,
            "commit_hash": "4b4f1332",
            "part": "",
            "value": 3.0,
        }
    ]


def test_a_pull_request_row_keeps_its_review_result_and_counts_and_no_name() -> None:
    found: list[dict[str, str | None]] = [
        {
            "id": "7",
            "repository": "Repo",
            "status": "completed",
            "target_branch": "DevMaster",
            "created_by": "Ann",
            "created_at": "2026-10-19T09:00:00Z",
            "closed_at": "2026-10-20T15:00:00Z",
            "bypass_policy": "1",
        },
        {
            "id": "8",
            "repository": "Repo",
            "status": "active",
            "target_branch": "DevMaster",
            "created_by": "Ann",
            "created_at": "2026-10-21T09:00:00Z",
            "closed_at": "",
            "bypass_policy": "",
        },
    ]
    votes: list[dict[str, str | None]] = [
        {"pull_request_id": "7", "reviewer": "Ann", "vote": "10"},
        {"pull_request_id": "7", "reviewer": "Bob", "vote": "10"},
        {"pull_request_id": "7", "reviewer": "Cy", "vote": "-10"},
        {"pull_request_id": "8", "reviewer": "Ann", "vote": "10"},
    ]
    rows = facts.pull_requests(found, votes, "Demo", "south", "Demo")
    kept = ("pull_request_number", "opened_at", "completed_at", "review", "approvals")
    assert [{k: r[k] for k in kept} for r in rows] == [
        {
            "pull_request_number": 7,
            "opened_at": datetime(2026, 10, 19, 9),
            "completed_at": datetime(2026, 10, 20, 15),
            "review": "reviewed",
            "approvals": 1,
        },
        {
            "pull_request_number": 8,
            "opened_at": datetime(2026, 10, 21, 9),
            "completed_at": None,
            "review": "self-approved",
            "approvals": 0,
        },
    ]
    assert [(r["rejections"], r["policy_bypassed"]) for r in rows] == [(1, 1), (0, 0)]
    named = {"Ann", "Bob", "Cy"}
    assert not [v for r in rows for v in r.values() if v in named]


def test_an_atc_run_row_has_its_job_status_and_stored_time() -> None:
    runs: list[dict[str, str | None]] = [
        {
            "folder": "Repo/Demo/120/999",
            "repository": "Repo",
            "project": "Demo",
            "build_id": "999",
            "job_attempt": "2",
            "branch": "DevMaster",
            "commit_hash": "4b4f1332",
            "job_status": "Failed",
            "stored_at": "2026-10-20T11:00:00Z",
        }
    ]
    [row] = facts.atc_runs(runs, "Demo", "south", "Demo")
    kept = ("build_id", "job_attempt", "job_status", "stored_at", "network")
    assert {k: row[k] for k in kept} == {
        "build_id": "999",
        "job_attempt": 2,
        "job_status": "Failed",
        "stored_at": datetime(2026, 10, 20, 11),
        "network": "south",
    }


def test_a_release_row_has_its_tag_commit_and_time_and_no_name() -> None:
    found: list[dict[str, str | None]] = [
        {
            "name": "Release-1.0-FR-B1",
            "repository": "Repo",
            "commit_id": "4b4f1332",
            "tagged_by": "Ann",
            "tagged_at": "2026-10-25T18:41:36Z",
        }
    ]
    [row] = facts.tags(found, "Demo", "south", "Demo")
    assert {k: row[k] for k in ("tag", "repository", "commit_hash", "tagged_at")} == {
        "tag": "Release-1.0-FR-B1",
        "repository": "Repo",
        "commit_hash": "4b4f1332",
        "tagged_at": datetime(2026, 10, 25, 18, 41, 36),
    }
    assert "Ann" not in row.values()


def test_a_submission_row_has_its_days_and_decision() -> None:
    found: list[dict[str, str | None]] = [
        {
            "contract": "N00019-25-D-0001",
            "delivery_order": "0001",
            "deliverable": "A00A",
            "document": "Software Design",
            "revision": "B",
            "due": "2026-09-30",
            "submitted": "2026-09-29",
            "decision": "approved",
            "decided": "2026-10-06",
        },
        {
            "contract": "",
            "delivery_order": "",
            "deliverable": "A009",
            "document": "",
            "revision": "B",
            "due": "2026-10-28",
            "submitted": "",
            "decision": "",
            "decided": "",
        },
    ]
    rows = facts.submissions(found, "Demo", "south", "Demo")
    kept = ("contract", "deliverable", "due", "submitted", "decision", "decided")
    assert [{k: r[k] for k in kept} for r in rows] == [
        {
            "contract": "N00019-25-D-0001",
            "deliverable": "A00A",
            "due": date(2026, 9, 30),
            "submitted": date(2026, 9, 29),
            "decision": "approved",
            "decided": date(2026, 10, 6),
        },
        {
            "contract": "",
            "deliverable": "A009",
            "due": date(2026, 10, 28),
            "submitted": None,
            "decision": None,
            "decided": None,
        },
    ]


def test_the_release_quality_rows_from_the_export() -> None:
    scans: list[dict[str, str | None]] = [
        {
            "tag": "R1",
            "tool": "Static scan",
            "category": "II",
            "findings": "2",
            "scanned_on": "2026-10-26",
            "source": "sheet",
        }
    ]
    [scan] = facts.release_scans(scans, "Demo", "south", "Demo")
    assert (scan["findings"], scan["scanned_on"]) == (2, date(2026, 10, 26))
    found: list[dict[str, str | None]] = [
        {
            "tag": "R1",
            "database": "Planner",
            "source": "check",
            "finding": "D-1",
            "change": "",
            "found_at": "2026-10-26T09:00:00Z",
        }
    ]
    [finding] = facts.design_findings(found, "Demo", "south", "Demo")
    assert (finding["finding"], finding["change"]) == ("D-1", None)
    reads = (
        ("designed", "2026-10-26T09:00:00Z"),
        ("designed", "2026-10-26T10:00:00Z"),
        ("delivered", "2026-10-26T11:00:00Z"),
    )
    objects: list[dict[str, str | None]] = [
        {"database": "Planner", "side": side, "release": "R1", "read_at": at} for side, at in reads
    ]
    readings = facts.design_readings(objects, "Demo", "south", "Demo")
    assert [(r["side"], r["objects"], r["read_at"]) for r in readings] == [
        ("delivered", 1, datetime(2026, 10, 26, 11)),
        ("designed", 2, datetime(2026, 10, 26, 10)),
    ]
    expected: list[dict[str, str | None]] = [
        {"site": "Norfolk MPC", "system": "Planner 1", "release": "R1", "updates": ""}
    ]
    [site] = facts.site_expected(expected, "Demo", "south", "Demo")
    assert (site["site"], site["release"], site["updates"]) == ("Norfolk MPC", "R1", None)
