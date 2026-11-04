from datetime import date, datetime

import pytest

from cmkit.errors import Failure
from cmkit.status import predictability
from cmkit.status.predictability import Objective

PLANNING = datetime(2026, 10, 5, 9)
END = datetime(2026, 10, 30, 9)


def objective(
    area: str,
    name: str,
    committed: bool,
    planned: int,
    achieved: int | None,
    at: datetime = END,
    increment: str = "PI-1",
) -> Objective:
    return Objective(increment, area, name, committed, planned, achieved, at)


# Team A: committed 8 and 5, achieved 8 and 3, and an uncommitted one achieved 2: planned 13,
# achieved 13, 1.000. Team B: committed 4, achieved 2, and one committed 6 not assessed: planned
# 10, achieved 2, 0.200. The program: planned 23, achieved 15, 0.652. The planning load and
# another increment are not read.
OBJECTIVES = [
    objective("P\\Team A", "Plan by day", True, 8, None, PLANNING),
    objective("P\\Team A", "Plan by day", True, 8, 8),
    objective("P\\Team A", "Label the window", True, 5, 3),
    objective("P\\Team A", "Share the plan", False, 3, 2),
    objective("P\\Team B", "Print the plan", True, 4, 2),
    objective("P\\Team B", "Fold the plan", True, 6, None),
    objective("P\\Team B", "Other work", True, 9, 9, increment="PI-2"),
]


def test_the_latest_load_of_the_increment_is_read() -> None:
    found = predictability.latest(OBJECTIVES, "pi-1")
    assert len(found) == 5 and {o.loaded_at for o in found} == {END}


def test_each_team_and_the_program_have_planned_achieved_and_predictability() -> None:
    made = predictability.predictability(predictability.latest(OBJECTIVES, "PI-1"), None)
    assert [
        (t.team, t.committed, t.uncommitted, t.planned, t.achieved, t.share) for t in made.teams
    ] == [
        ("P\\Team A", 2, 1, 13, 13, 1.0),
        ("P\\Team B", 2, 0, 10, 2, 0.2),
    ]
    program = made.program
    assert (program.planned, program.achieved, program.share) == (23, 15, 0.652)
    assert [(o.area_path, o.objective) for o in made.unassessed] == [("P\\Team B", "Fold the plan")]


def test_an_area_counts_its_team_or_a_team_under_it() -> None:
    made = predictability.predictability(predictability.latest(OBJECTIVES, "PI-1"), "P\\Team A")
    assert [t.team for t in made.teams] == ["P\\Team A"]
    assert made.program.share == 1.0


def test_the_report_names_the_unassessed_objectives_and_exits_1_after_the_last_day() -> None:
    def made(today: date) -> predictability.Report:
        return predictability.report(
            OBJECTIVES, "PI-1", None, date(2026, 10, 30), today, datetime(2026, 10, 31, 8)
        )

    after = made(date(2026, 10, 31))
    assert after.heading == [
        "PI predictability for PI-1, all areas, from the objectives load of"
        " 2026-10-30T09:00:00Z, in the facts load of 2026-10-31T08:00:00Z",
        "Predictability: the business value achieved by every objective over the business"
        " value planned for the committed ones, with three decimals",
    ]
    assert after.rows[-1] == {
        "Team": "Program",
        "Committed": 4,
        "Uncommitted": 1,
        "Planned value": 23,
        "Achieved value": 15,
        "Predictability": "0.652",
    }
    assert (after.named, after.code) == (["Not assessed: P\\Team B, Fold the plan"], 1)
    during = made(date(2026, 10, 20))
    assert (during.named, during.code) == ([], 0)


def test_an_increment_with_no_objectives_is_refused() -> None:
    with pytest.raises(Failure, match="^The warehouse has no objectives of PI-9;"):
        predictability.report(OBJECTIVES, "PI-9", None, None, date(2026, 10, 31), END)
