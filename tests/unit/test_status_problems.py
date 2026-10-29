from datetime import date, datetime

from cmkit.status import problems
from cmkit.status.metrics import Revision

LAST = date(2026, 10, 20)
CATEGORIES = {"DR Preventative": "DR", "ER Adaptive": "ER"}


def rev(
    number: int,
    revision: int,
    at: str,
    kind: str = "Bug",
    category: str = "Proposed",
    *,
    parent: int | None = None,
    change_type: str | None = None,
    cause: str | None = "Design",
    priority: str | None = "2",
    found_in: str | None = "R-1",
    duplicate_of: int | None = None,
    area: str = "P\\Team A",
) -> Revision:
    return Revision(
        number,
        revision,
        datetime.fromisoformat(at),
        kind,
        category,
        "P\\Sprint 1",
        area,
        None,
        None,
        category,
        parent,
        f"{kind} {number}",
        None,
        change_type,
        cause,
        priority,
        found_in,
        duplicate_of,
    )


# Problems counted by hand, at the end of Oct 20:
# 1 open Bug made Oct 10, age 10, Design, priority 2, found in R-1, fixed in no release.
# 2 Bug closed Oct 15, fixed in R-2 (its own pull request), Interface.
# 3 DR Feature, open since Oct 5, age 15, its child Story 31 delivered in R-2 and Story 32 in R-3:
#   fixed in R-2, the earlier tag; Design.
# 4 Bug with no Board Priority and no found in release, Design: named twice.
# 5 Bug, a Duplicate of 1: left out and listed apart.
# 6 ER Feature: no problem. 7 Bug in Team B: out with an area.
# 8 Bug Removed Oct 12: closed, no cause.
REVISIONS = [
    rev(1, 1, "2026-10-10T09:00:00"),
    rev(2, 1, "2026-10-08T09:00:00", cause="Interface"),
    rev(2, 2, "2026-10-15T09:00:00", category="Completed", cause="Interface"),
    rev(3, 1, "2026-10-05T09:00:00", "Feature", change_type="DR Preventative"),
    rev(31, 1, "2026-10-06T09:00:00", "User Story", parent=3),
    rev(32, 1, "2026-10-06T09:00:00", "User Story", parent=3),
    rev(4, 1, "2026-10-12T09:00:00", priority=None, found_in=None),
    rev(5, 1, "2026-10-13T09:00:00", duplicate_of=1),
    rev(6, 1, "2026-10-13T09:00:00", "Feature", change_type="ER Adaptive"),
    rev(7, 1, "2026-10-13T09:00:00", area="P\\Team B"),
    rev(8, 1, "2026-10-11T09:00:00", cause=None),
    rev(8, 2, "2026-10-12T09:00:00", category="Removed", cause=None),
]
RELEASES = {
    2: problems.Release("R-2", "Repo", datetime(2026, 10, 14)),
    31: problems.Release("R-2", "Repo", datetime(2026, 10, 14)),
    32: problems.Release("R-3", "Repo", datetime(2026, 10, 18)),
}


def counted(area: str | None = None) -> problems.Problems:
    return problems.problems(REVISIONS, RELEASES, LAST, area, CATEGORIES, ["Bug"], "Feature")


def test_a_problem_is_a_defect_type_or_a_dr_feature_open_ones_first_oldest_first() -> None:
    found = counted()
    assert [p.number for p in found.listed] == [3, 1, 4, 7, 2, 8]
    assert [p.number for p in found.listed if p.closed is None] == [3, 1, 4, 7]


def test_an_open_problems_age_is_the_days_from_its_first_revision_to_the_last_day() -> None:
    by = {p.number: p for p in counted().listed}
    assert (by[1].age, by[3].age, by[2].age) == (10, 15, None)


def test_a_closed_problem_has_its_latest_move_into_a_closed_state() -> None:
    by = {p.number: p for p in counted().listed}
    assert (by[2].closed, by[8].closed) == (datetime(2026, 10, 15, 9), datetime(2026, 10, 12, 9))


def test_the_fixed_in_release_is_the_earliest_that_delivers_the_problem_or_a_child() -> None:
    by = {p.number: p for p in counted().listed}
    assert (by[1].fixed_in, by[2].fixed_in, by[3].fixed_in) == ("", "R-2", "R-2")


def test_a_duplicate_is_left_out_and_listed_apart_with_what_it_duplicates() -> None:
    found = counted()
    assert [(p.number, p.duplicate_of) for p in found.duplicates] == [(5, 1)]
    assert 5 not in [p.number for p in found.listed]


def test_the_data_checks_name_a_problem_with_no_priority_or_no_found_in_release() -> None:
    found = counted()
    assert (found.no_priority, found.no_found_in) == ([4], [4])
    assert found.exit == 1


def test_an_area_lists_the_problems_in_it_or_under_it() -> None:
    assert 7 not in [p.number for p in counted("P\\Team A").listed]


def test_the_figures_count_open_and_closed_and_the_oldest_and_median_open_age() -> None:
    figures = problems.figures(counted())
    assert (figures.open, figures.closed, figures.oldest, figures.median) == (4, 2, 15, 9.0)


def test_the_pareto_counts_by_cause_largest_first_with_shares_and_no_cause_apart() -> None:
    made = problems.pareto(counted().listed, None)
    assert [(r.cause, r.count, r.share, r.running) for r in made.rows] == [
        ("Design", 4, 0.8, 0.8),
        ("Interface", 1, 0.2, 1.0),
    ]
    assert made.no_cause == [8]


def test_the_pareto_of_a_release_counts_the_problems_found_in_it() -> None:
    made = problems.pareto(counted().listed, "R-1")
    assert [(r.cause, r.count) for r in made.rows] == [("Design", 3), ("Interface", 1)]
    assert made.no_cause == [8]


LOADED = datetime(2026, 10, 20, 8)


def test_the_problem_report_heads_counts_lists_and_names() -> None:
    made = problems.problems_report(
        REVISIONS, RELEASES, None, LOADED, CATEGORIES, ["Bug"], "Feature"
    )
    assert made.heading == [
        "Problem status, all areas, from the facts load of 2026-10-20T08:00:00Z",
        "Problems: 6, the work items of a defect type and the Features of category DR at the end"
        " of 2026-10-20, with the Duplicates left out",
    ]
    figures = {row["Metric"]: row["Figure"] for row in made.figures}
    assert figures == {
        "Open": "4",
        "Closed": "2",
        "Oldest open, days": "15",
        "Median open age, days": "9.0",
        "Duplicates left out": "1",
    }
    assert made.rows[0] == {
        "Problem": 3,
        "Type": "Feature",
        "Title": "Feature 3",
        "State": "Proposed",
        "Board priority": "2",
        "Found in": "R-1",
        "Fixed in": "R-2",
        "Closed": "",
        "Age days": 15,
        "Cause": "Design",
    }
    assert made.named == [
        "Duplicates, left out: 5 (of 1)",
        "No Board Priority: 4",
        "No found in release: 4",
    ]
    assert made.code == 1


def test_the_pareto_report_heads_counts_and_names_the_problems_with_no_cause() -> None:
    made = problems.pareto_report(
        REVISIONS, RELEASES, "R-1", None, LOADED, CATEGORIES, ["Bug"], "Feature"
    )
    assert made.heading == [
        "Pareto of causes, release R-1, all areas, from the facts load of 2026-10-20T08:00:00Z",
        "Problems with a Cause: 4; with none: 1",
    ]
    assert made.rows == [
        {"Cause": "Design", "Problems": 3, "Share": "0.750", "Running share": "0.750"},
        {"Cause": "Interface", "Problems": 1, "Share": "0.250", "Running share": "1.000"},
    ]
    assert (made.named, made.code) == (["No Cause, counted apart: 8"], 1)
