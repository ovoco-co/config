import re
from datetime import date, datetime

import pytest

from cmkit.change import paths
from cmkit.errors import Failure
from cmkit.status import metrics
from cmkit.status.metrics import Revision

PATH = "P\\Iteration 1"


def rev(
    number: int,
    revision: int,
    at: str,
    category: str | None = "Proposed",
    kind: str = "User Story",
    iteration: str = PATH,
    area: str = "P\\Team A",
    points: float | None = None,
    severity: str | None = None,
) -> Revision:
    return Revision(
        number,
        revision,
        datetime.fromisoformat(at),
        kind,
        category or "",
        iteration,
        area,
        points,
        severity,
        category,
    )


def test_a_path_matches_itself_and_the_paths_under_it_whole_and_ignoring_capitals() -> None:
    assert paths.under("P\\Sprint 1", "p\\sprint 1")
    assert paths.under("P\\Sprint 1\\Week 2", "P\\Sprint 1")
    assert not paths.under("P\\Sprint 10", "P\\Sprint 1")
    assert not paths.under("P", "P\\Sprint 1")


def test_an_item_reads_on_a_day_as_its_latest_revision_made_before_the_next_day() -> None:
    history = [
        rev(1, 1, "2026-10-05T09:00:00"),
        rev(1, 2, "2026-10-05T23:59:59.999000", "InProgress"),
        rev(1, 3, "2026-10-06T00:00:00", "Completed"),
    ]
    assert metrics.at_end(history, date(2026, 10, 4)) is None
    assert metrics.at_end(history, date(2026, 10, 5)) == history[1]
    assert metrics.at_end(history, date(2026, 10, 6)) == history[2]


def test_an_item_starts_on_its_first_move_into_a_started_category_and_finishes_on_completed() -> (
    None
):
    history = [
        rev(1, 1, "2026-10-05T09:00:00"),
        rev(1, 2, "2026-10-06T09:00:00", "InProgress"),
        rev(1, 3, "2026-10-07T09:00:00", "Resolved"),
        rev(1, 4, "2026-10-08T09:00:00", "Completed"),
        rev(1, 5, "2026-10-09T09:00:00", "InProgress"),
        rev(1, 6, "2026-10-10T09:00:00", "Completed"),
    ]
    assert metrics.started(history) == history[1]
    assert metrics.finished(history) == history[3]


def test_an_item_created_finished_has_no_start_and_finishes_on_its_first_revision() -> None:
    history = [rev(1, 1, "2026-10-05T09:00:00", "Completed")]
    assert metrics.started(history) is None
    assert metrics.finished(history) == history[0]


def test_an_item_never_finished_has_no_finish() -> None:
    assert metrics.finished([rev(1, 1, "2026-10-05T09:00:00", "InProgress")]) is None


DAYS = [date(2026, 10, d) for d in range(5, 10)]
SCOPE = metrics.Scope(DAYS, (PATH,), "P\\Team A")


def iteration_revisions() -> list[Revision]:
    """Work items through Iteration 1, Oct 5 to 9, with figures counted by hand."""
    return [
        rev(1, 1, "2026-10-01T09:00:00", points=3),
        rev(1, 2, "2026-10-05T09:00:00", "InProgress", points=3),
        rev(1, 3, "2026-10-07T09:00:00", "Completed", points=3),
        rev(2, 1, "2026-10-01T09:00:00", points=5),
        rev(2, 2, "2026-10-06T09:00:00", "InProgress", points=5),
        rev(3, 1, "2026-10-01T09:00:00", iteration="P"),
        rev(3, 2, "2026-10-07T09:00:00"),
        rev(3, 3, "2026-10-08T09:00:00", "Completed"),
        rev(4, 1, "2026-10-05T09:00:00", kind="Bug", points=2, severity="2 - High"),
        rev(4, 2, "2026-10-06T09:00:00", "Resolved", "Bug", points=2, severity="2 - High"),
        rev(4, 3, "2026-10-08T09:00:00", "Completed", "Bug", points=2, severity="2 - High"),
        rev(5, 1, "2026-10-01T09:00:00", kind="Bug", points=1),
        rev(5, 2, "2026-10-05T09:00:00", "InProgress", "Bug", points=1),
        rev(5, 3, "2026-10-09T09:00:00", "Completed", "Bug", points=1),
        rev(6, 1, "2026-10-01T09:00:00", points=8),
        rev(6, 2, "2026-10-08T09:00:00", iteration="P\\Iteration 2", points=8),
        rev(7, 1, "2026-10-01T09:00:00", points=2),
        rev(7, 2, "2026-10-06T09:00:00", "Removed", points=2),
        rev(8, 1, "2026-10-01T09:00:00", area="P\\Team B", points=1),
        rev(9, 1, "2026-10-01T09:00:00", iteration=PATH + "\\Week 1", points=1),
    ]


def members(scope: metrics.Scope = SCOPE) -> dict[int, list[Revision]]:
    return metrics.members(metrics.histories(iteration_revisions()), scope)


def test_the_members_are_in_the_iteration_and_area_at_the_last_day_and_not_removed() -> None:
    assert sorted(members()) == [1, 2, 3, 4, 5, 9]
    assert sorted(members(metrics.Scope(DAYS, (PATH,), None))) == [1, 2, 3, 4, 5, 8, 9]


def test_a_period_s_members_are_in_any_iteration_it_overlaps() -> None:
    scope = metrics.Scope(DAYS, (PATH, "P\\Iteration 2"), None)
    assert sorted(members(scope)) == [1, 2, 3, 4, 5, 6, 8, 9]


def test_the_velocity_sums_the_points_finished_within_the_days_and_names_those_with_none() -> None:
    assert metrics.velocity(members(), SCOPE) == metrics.Velocity(6.0, 4, [3])


def test_the_days_give_scope_done_remaining_ideal_and_the_count_by_category() -> None:
    found = metrics.days(members(), SCOPE)
    assert [(d.day.day, d.scope, d.done, d.remaining) for d in found] == [
        (5, 12.0, 0.0, 12.0),
        (6, 12.0, 0.0, 12.0),
        (7, 12.0, 3.0, 9.0),
        (8, 12.0, 5.0, 7.0),
        (9, 12.0, 6.0, 6.0),
    ]
    assert [d.ideal for d in found] == [12.0, 9.0, 6.0, 3.0, 0.0]
    assert found[0].counts == {"Proposed": 3, "InProgress": 2, "Resolved": 0, "Completed": 0}
    assert found[2].counts == {"Proposed": 2, "InProgress": 2, "Resolved": 1, "Completed": 1}
    assert found[4].counts == {"Proposed": 1, "InProgress": 1, "Resolved": 0, "Completed": 4}


def test_an_item_added_after_the_first_day_is_named_on_its_day() -> None:
    assert [(d.day.day, d.added) for d in metrics.days(members(), SCOPE)] == [
        (5, []),
        (6, []),
        (7, [3]),
        (8, []),
        (9, []),
    ]


def test_the_times_give_the_median_and_85th_percentile_and_name_the_items_with_no_start() -> None:
    found = metrics.times(members(), SCOPE)
    assert [(t.number, t.cycle, t.lead) for t in found.items] == [
        (1, 2.0, 6.0),
        (3, 7.0, 7.0),
        (4, 2.0, 3.0),
        (5, 4.0, 8.0),
    ]
    assert (found.cycle_median, found.cycle_85, found.lead_median, found.lead_85) == (
        3.0,
        7.0,
        6.5,
        8.0,
    )
    assert (found.past, found.no_start) == ([], [3])


def test_an_item_past_the_85th_percentile_is_named() -> None:
    assert metrics.percentile([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0], 0.85) == 7.0
    assert metrics.past({1: 1.0, 2: 2.0, 3: 9.0}, 2.0) == [3]


def test_no_finished_item_gives_no_times() -> None:
    found = metrics.times({}, SCOPE)
    assert (found.items, found.cycle_median, found.cycle_85) == ([], None, None)


def test_the_work_by_type_counts_the_finished_items_by_their_type_at_the_finish() -> None:
    assert metrics.types(members(), SCOPE) == [("Bug", 2, 0.5), ("User Story", 2, 0.5)]


def test_the_defect_rate_is_given_overall_and_by_severity_with_none_apart() -> None:
    found = metrics.defects(members(), SCOPE, ["Bug"])
    assert (found.finished, found.defects, found.rate) == (4, 2, 0.5)
    assert found.by_severity == [("2 - High", 1, 0.25), (None, 1, 0.25)]
    assert found.no_severity == [5]


def test_no_finished_item_gives_no_defect_rate() -> None:
    found = metrics.defects({}, SCOPE, ["Bug"])
    assert (found.finished, found.rate, found.by_severity) == (0, None, [])


def test_an_item_finished_then_reopened_and_started_has_no_start_before_its_finish() -> None:
    history = [
        rev(1, 1, "2026-10-05T09:00:00"),
        rev(1, 2, "2026-10-06T09:00:00", "Completed"),
        rev(1, 3, "2026-10-07T09:00:00", "InProgress"),
    ]
    found = metrics.times({1: history}, SCOPE)
    assert (found.no_start, found.items[0].cycle) == ([1], 1.0)


ITERATIONS = [
    (PATH, date(2026, 10, 5), date(2026, 10, 9)),
    ("P\\Iteration 2", date(2026, 10, 12), date(2026, 10, 16)),
    ("P\\Iteration 3", None, None),
]
LOADED = datetime(2026, 10, 28, 7, 0, 0)


def made(**given: object) -> metrics.Report:
    values: dict[str, object] = {
        "iteration": PATH,
        "period": None,
        "area": "P\\Team A",
        "loaded": LOADED,
        "defect_types": ["Bug"],
    }
    values.update(given)
    return metrics.report(iteration_revisions(), ITERATIONS, **values)  # type: ignore[arg-type]


def test_the_report_heads_with_the_iteration_its_days_the_area_and_the_load() -> None:
    found = made()
    assert found.heading[0] == (
        "Work metrics for P\\Iteration 1, 2026-10-05 to 2026-10-09, area P\\Team A,"
        " from the facts load of 2026-10-28T07:00:00Z"
    )
    assert found.heading[1] == (
        "Members: 6, the work items in the iteration and the area at the end of 2026-10-09,"
        " not Removed"
    )


def test_the_report_gives_each_figure_with_its_rule() -> None:
    rows = {r["Metric"]: (r["Figure"], r["Rule"]) for r in made().figures}
    assert rows["Velocity"] == (
        "6",
        "The points of each member at its first move into a Completed state within the days",
    )
    assert rows["Items finished"][0] == "4"
    assert rows["Cycle time, median"][0] == "3.0"
    assert rows["Cycle time, 85th percentile"][0] == "7.0"
    assert rows["Lead time, median"][0] == "6.5"
    assert rows["Lead time, 85th percentile"][0] == "8.0"
    assert rows["Work by type, Bug"][0] == "2 (0.500)"
    assert rows["Defect rate"][0] == "0.500"
    assert rows["Defect rate, 2 - High"][0] == "0.250"
    assert rows["Defect rate, no severity"][0] == "0.250"


def test_the_report_gives_a_row_per_day_and_per_finished_item() -> None:
    found = made()
    assert found.days[2] == {
        "Day": "2026-10-07",
        "Scope": "12",
        "Done": "3",
        "Remaining": "9",
        "Ideal": "6",
        "Proposed": 2,
        "InProgress": 2,
        "Resolved": 1,
        "Completed": 1,
        "Added": "3",
    }
    assert found.items[1] == {
        "Work item": 3,
        "Type": "User Story",
        "Points": "",
        "Severity": "",
        "Started": "",
        "Finished": "2026-10-08T09:00:00Z",
        "Cycle days": "7.0",
        "Lead days": "7.0",
    }


def test_the_report_names_the_items_the_data_checks_find_and_exits_1() -> None:
    found = made()
    assert found.named == [
        "Finished with no points, counted as 0: 3",
        "Finished with no move into a started state, timed from the first revision: 3",
        "Finished defects with no severity, counted apart: 5",
        "Added to the scope after the first day: 3 on 2026-10-07",
    ]
    assert found.code == 1


def test_an_item_added_to_the_scope_alone_leaves_the_exit_0() -> None:
    revisions = [
        rev(1, 1, "2026-10-01T09:00:00", iteration="P", points=1),
        rev(1, 2, "2026-10-07T09:00:00", points=1),
    ]
    found = metrics.report(revisions, ITERATIONS, PATH, None, None, LOADED, ["Bug"])
    assert (found.named, found.code) == (
        ["Added to the scope after the first day: 1 on 2026-10-07"],
        0,
    )


def test_the_days_after_the_last_facts_load_are_not_counted() -> None:
    found = made(loaded=datetime(2026, 10, 7, 12, 0, 0))
    assert [d["Day"] for d in found.days] == ["2026-10-05", "2026-10-06", "2026-10-07"]
    assert "2026-10-05 to 2026-10-07" in found.heading[0]


def test_a_period_counts_the_iterations_it_overlaps() -> None:
    found = made(iteration=None, period="2026-10-05:2026-10-12", area=None)
    assert found.heading[0].startswith(
        "Work metrics for 2026-10-05 to 2026-10-12, iterations P\\Iteration 1 and"
        " P\\Iteration 2, all areas,"
    )
    assert found.heading[1].startswith("Members: 8,")


def test_the_report_refuses_what_it_cannot_count() -> None:
    cases: dict[str, dict[str, object]] = {
        "Give --iteration or --period, one of them": {"iteration": None},
        "Iteration P\\Nothing is not in the warehouse's dim_iteration": {"iteration": "P\\Nothing"},
        "Iteration P\\Iteration 3 has no start or finish day": {"iteration": "P\\Iteration 3"},
        "--period has to be two days, YYYY-MM-DD:YYYY-MM-DD": {
            "iteration": None,
            "period": "2026-10-05",
        },
        "--period has to start on or before the day it ends": {
            "iteration": None,
            "period": "2026-10-09:2026-10-05",
        },
        "No iteration with days overlaps 2026-11-01 to 2026-11-05": {
            "iteration": None,
            "period": "2026-11-01:2026-11-05",
        },
        "The warehouse's last facts load, 2026-10-01T00:00:00Z, is before 2026-10-05": {
            "loaded": datetime(2026, 10, 1)
        },
    }
    for message, given in cases.items():
        with pytest.raises(Failure, match=re.escape(message)):
            made(**given)


def test_changes_after_the_last_day_leave_the_iteration_s_figures_as_they_were() -> None:
    later = [
        rev(1, 4, "2026-10-12T09:00:00", "Completed", points=13),
        rev(2, 3, "2026-10-12T09:00:00", "Completed", points=5),
        rev(3, 4, "2026-10-12T09:00:00", "Completed", iteration="P\\Iteration 2"),
        rev(4, 4, "2026-10-12T09:00:00", "Completed", "Bug", points=2, severity="1 - Critical"),
    ]
    before = metrics.report(
        iteration_revisions(), ITERATIONS, PATH, None, "P\\Team A", LOADED, ["Bug"]
    )
    after = metrics.report(
        iteration_revisions() + later, ITERATIONS, PATH, None, "P\\Team A", LOADED, ["Bug"]
    )
    assert (after.heading, after.figures, after.days, after.items, after.named) == (
        before.heading,
        before.figures,
        before.days,
        before.items,
        before.named,
    )


def test_a_row_gives_the_revisions_parent_title_increment_and_change_type() -> None:
    row = (
        7,
        2,
        datetime(2026, 10, 6, 9),
        "Feature",
        "Active",
        "P\\PI 1",
        "P",
        None,
        None,
        "InProgress",
        5,
        "Plan",
        "PI-1",
        "Defect",
    )
    found = metrics.revision_of(row)
    assert (found.parent, found.title, found.increment, found.change_type) == (
        5,
        "Plan",
        "PI-1",
        "Defect",
    )
    assert metrics.REVISION_COLUMNS[10:14] == [
        "parent_number",
        "title",
        "planned_increment",
        "change_type",
    ]


def test_a_row_gives_the_revisions_cause_priority_found_in_release_and_duplicate_of() -> None:
    row = (7, 2, datetime(2026, 10, 6, 9), "Bug", "Active", "P", "P", None, None, "InProgress")
    found = metrics.revision_of((*row, None, "", None, None, "Design", "2", "R-1", 5))
    assert (found.cause, found.board_priority, found.found_in_release, found.duplicate_of) == (
        "Design",
        "2",
        "R-1",
        5,
    )
    assert metrics.REVISION_COLUMNS[-4:] == [
        "cause",
        "board_priority",
        "found_in_release",
        "duplicate_of",
    ]


def test_a_period_cut_at_the_last_facts_load_says_the_day_it_is_counted_to() -> None:
    found = made(iteration=None, period="2026-10-05:2026-10-12", loaded=datetime(2026, 10, 7, 12))
    assert found.heading[0].startswith(
        "Work metrics for 2026-10-05 to 2026-10-12, counted to 2026-10-07, iterations"
    )


def test_a_workspace_reads_the_iterations_of_its_own_project() -> None:
    held: list[metrics.Iteration] = [
        ("P\\Iteration 1", date(2026, 10, 5), date(2026, 10, 9)),
        ("Q\\Iteration 1", date(2026, 10, 5), date(2026, 10, 9)),
        ("p", None, None),
    ]
    assert [i[0] for i in metrics.own(held, "P")] == ["P\\Iteration 1", "p"]
    assert metrics.own(held, None) == held
