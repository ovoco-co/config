from datetime import date, datetime

from cmkit.status import commitment
from cmkit.status.metrics import Revision

PATH = "P\\PI 1"
FIRST, LAST = date(2026, 10, 5), date(2026, 10, 16)
CATEGORIES = {"Enhancement": "ER", "Defect": "DR"}


def feature(
    number: int,
    revision: int,
    at: str,
    increment: str | None = "PI-1",
    change_type: str | None = "Enhancement",
    iteration: str = PATH + "\\Sprint 1",
    area: str = "P\\Team A",
    category: str = "Proposed",
) -> Revision:
    return Revision(
        number,
        revision,
        datetime.fromisoformat(at),
        "Feature",
        category,
        iteration,
        area,
        None,
        None,
        category,
        None,
        f"Feature {number}",
        increment,
        change_type,
    )


def child(
    number: int, revision: int, at: str, parent: int, points: float, category: str = "Proposed"
) -> Revision:
    return Revision(
        number,
        revision,
        datetime.fromisoformat(at),
        "User Story",
        category,
        PATH + "\\Sprint 1",
        "P\\Team A",
        points,
        None,
        category,
        parent,
        f"Story {number}",
    )


# An increment of nine Features, counted by hand:
# 10 committed, its children 11 (3, done), 12 (5), 13 (2, added Oct 8, done), 14 (8, Removed later):
#    planned 3 + 5 + 8 = 16, now 3 + 5 + 2 = 10, done 3 + 2 = 5.
# 20 committed and moved to PI 2, its child 21 (1): planned 1, now 1, done 0.
# 30 in the iteration, names PI-2: taken on after planning.
# 40 in the iteration, names none: states no increment.
# 50 names PI-1 with a type the categories do not map: no category.
# 60 committed, its increment filled on Oct 7: changed after the first day, no children.
# 70 committed, in Team B. 80 committed, Removed. 90 outside the iteration, names PI-2.
REVISIONS = [
    feature(10, 1, "2026-10-01T09:00:00"),
    child(11, 1, "2026-10-02T09:00:00", 10, 3),
    child(11, 2, "2026-10-12T09:00:00", 10, 3, "Completed"),
    child(12, 1, "2026-10-02T09:00:00", 10, 5),
    child(13, 1, "2026-10-08T09:00:00", 10, 2),
    child(13, 2, "2026-10-14T09:00:00", 10, 2, "Completed"),
    child(14, 1, "2026-10-02T09:00:00", 10, 8),
    child(14, 2, "2026-10-09T09:00:00", 10, 8, "Removed"),
    feature(20, 1, "2026-10-01T09:00:00", change_type="Defect"),
    feature(20, 2, "2026-10-10T09:00:00", change_type="Defect", iteration="P\\PI 2"),
    child(21, 1, "2026-10-02T09:00:00", 20, 1),
    feature(30, 1, "2026-10-01T09:00:00", increment="PI-2", change_type="Defect"),
    feature(40, 1, "2026-10-01T09:00:00", increment=None, change_type="Defect"),
    feature(50, 1, "2026-10-01T09:00:00", change_type="Study"),
    feature(60, 1, "2026-10-01T09:00:00", increment=None),
    feature(60, 2, "2026-10-07T09:00:00"),
    feature(70, 1, "2026-10-01T09:00:00", area="P\\Team B"),
    feature(80, 1, "2026-10-01T09:00:00"),
    feature(80, 2, "2026-10-03T09:00:00", category="Removed"),
    feature(90, 1, "2026-10-01T09:00:00", increment="PI-2", iteration="P\\PI 2"),
]


def counted(area: str | None = None) -> commitment.Commitment:
    return commitment.commitment(REVISIONS, "PI-1", PATH, FIRST, LAST, area, CATEGORIES, "Feature")


def test_the_committed_features_name_the_increment_and_have_a_category() -> None:
    found = counted()
    assert [f.number for f in found.committed] == [10, 20, 60, 70]
    assert [(f.category, f.title) for f in found.committed][:2] == [
        ("ER", "Feature 10"),
        ("DR", "Feature 20"),
    ]


def test_a_features_points_are_planned_at_the_first_day_and_now_and_done_at_the_last() -> None:
    by = {f.number: f for f in counted().committed}
    assert (by[10].planned, by[10].now, by[10].done) == (16.0, 10.0, 5.0)
    assert (by[20].planned, by[20].now, by[20].done) == (1.0, 1.0, 0.0)
    assert (by[60].planned, by[60].now, by[60].done) == (0.0, 0.0, 0.0)


def test_a_committed_feature_outside_the_increments_iteration_reads_moved() -> None:
    by = {f.number: f for f in counted().committed}
    assert (by[20].moved, by[20].iteration) == (True, "P\\PI 2")
    assert by[10].moved is False


def test_the_features_in_the_iteration_not_committed_are_listed_apart() -> None:
    found = counted()
    assert [(f.number, f.increment) for f in found.after] == [(30, "PI-2")]
    assert [f.number for f in found.unplanned] == [40]
    assert [f.number for f in found.uncategorized] == [50]


def test_a_committed_feature_whose_increment_changed_after_the_first_day_is_named() -> None:
    assert [f.number for f in counted().committed if f.changed] == [60]


def test_an_area_counts_the_features_in_it_or_under_it() -> None:
    assert [f.number for f in counted("P\\Team A").committed] == [10, 20, 60]


def test_the_totals_add_the_committed_features_and_the_share_of_planned_done() -> None:
    totals = commitment.totals(counted().committed)
    assert (totals.planned, totals.now, totals.done) == (17.0, 11.0, 5.0)
    assert totals.share == round(5 / 17, 3)
    assert commitment.totals([]).share is None


def test_the_exit_is_1_with_a_feature_with_no_increment_or_no_category_and_0_otherwise() -> None:
    assert counted().exit == 1
    clean = [r for r in REVISIONS if r.number not in (40, 50)]
    found = commitment.commitment(clean, "PI-1", PATH, FIRST, LAST, None, CATEGORIES, "Feature")
    assert found.exit == 0


def test_a_category_is_matched_ignoring_capitals_and_empty_where_unmapped() -> None:
    assert commitment.category_of("enhancement", CATEGORIES) == "ER"
    assert commitment.category_of("Study", CATEGORIES) == ""
    assert commitment.category_of(None, CATEGORIES) == ""


def test_an_increment_with_no_iteration_lists_its_committed_features_and_nothing_else() -> None:
    found = commitment.commitment(REVISIONS, "PI-1", None, None, LAST, None, CATEGORIES, "Feature")
    assert [f.number for f in found.committed] == [10, 20, 60, 70]
    assert [f.number for f in found.uncategorized] == [50]
    assert (found.after, found.unplanned) == ([], [])
    assert {(f.moved, f.planned, f.changed) for f in found.committed} == {(False, None, False)}
    assert commitment.totals(found.committed).planned is None


ITERATIONS = [(PATH, FIRST, LAST), ("P\\PI 2", date(2026, 10, 19), date(2026, 10, 30))]
LOADED = datetime(2026, 10, 20, 8)


def reported(**changed: object) -> commitment.Report:
    values: dict[str, object] = {
        "revisions": REVISIONS,
        "iterations": ITERATIONS,
        "increment": "PI-1",
        "path": PATH,
        "area": None,
        "loaded": LOADED,
        "categories": CATEGORIES,
        "feature_type": "Feature",
    }
    values.update(changed)
    return commitment.report(**values)  # type: ignore[arg-type]


def test_the_report_heads_with_the_increment_its_iteration_and_days_the_area_and_the_load() -> None:
    assert reported().heading == [
        "Increment commitment for PI-1, iteration P\\PI 1, 2026-10-05 to 2026-10-16, all areas,"
        " from the facts load of 2026-10-20T08:00:00Z",
        "Committed: 4 Features of category ER or DR that name PI-1 at the end of 2026-10-16",
    ]
    early = reported(loaded=datetime(2026, 10, 10, 8), area="P\\Team A").heading[0]
    assert "2026-10-05 to 2026-10-10, area P\\Team A," in early


def test_the_report_gives_each_figure_with_its_rule() -> None:
    figures = {row["Metric"]: row for row in reported().figures}
    assert [figures[m]["Figure"] for m in ("Points planned", "Points now", "Points done")] == [
        "17",
        "11",
        "5",
    ]
    assert figures["Share of planned points done"]["Figure"] == "0.294"
    assert [
        figures[m]["Figure"]
        for m in ("Moved out", "Taken on after planning", "States no increment", "No category")
    ] == ["1", "1", "1", "1"]
    assert figures["Points planned"]["Rule"] == (
        "The story points of the committed Features' children, not Removed, at the end of"
        " 2026-10-05"
    )


def test_the_report_gives_a_row_per_feature_with_its_list() -> None:
    rows = reported().features
    assert [(r["List"], r["Feature"]) for r in rows] == [
        ("committed", 10),
        ("committed", 20),
        ("committed", 60),
        ("committed", 70),
        ("taken on after planning", 30),
        ("states no increment", 40),
        ("no category", 50),
    ]
    assert rows[1] == {
        "List": "committed",
        "Feature": 20,
        "Title": "Feature 20",
        "Category": "DR",
        "Increment": "PI-1",
        "Iteration": "P\\PI 2",
        "Moved": "moved",
        "Planned": "1",
        "Now": "1",
        "Done": "0",
    }


def test_the_report_names_what_the_data_checks_find_and_exits_1() -> None:
    found = reported()
    assert found.named == [
        "Taken on after planning: 30 (PI-2)",
        "States no increment, out of the totals: 40 Feature 40",
        "No category, out of the totals: 50 Feature 50",
        "Increment changed after the first day: 60",
    ]
    assert found.code == 1


def test_the_report_refuses_what_it_cannot_count() -> None:
    import pytest

    from cmkit.errors import Failure

    cases: dict[str, dict[str, object]] = {
        "Iteration P\\PI 9 of increment PI-1 is not in the warehouse's dim_iteration": {
            "path": "P\\PI 9"
        },
        "Iteration P\\PI 1 of increment PI-1 has no start or finish day; set its days on the"
        " server, then load the work items, export them, and load the warehouse again": {
            "iterations": [(PATH, None, None)]
        },
        "The warehouse's last facts load, 2026-10-01T08:00:00Z, is before 2026-10-05": {
            "loaded": datetime(2026, 10, 1, 8)
        },
    }
    for message, changed in cases.items():
        with pytest.raises(Failure) as refused:
            reported(**changed)
        assert str(refused.value) == message


def test_an_increment_the_settings_file_does_not_list_says_so_and_counts_to_the_load() -> None:
    found = reported(path=None)
    assert found.heading[0] == (
        "Increment commitment for PI-1, no iteration, all areas,"
        " from the facts load of 2026-10-20T08:00:00Z"
    )
    assert found.named[0] == (
        "The settings file names no iteration for PI-1 under work_tracking.increments,"
        " so no Feature reads as moved or taken on after planning, and no points are planned"
    )
