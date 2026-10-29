from datetime import date, datetime

from cmkit.status import screening
from cmkit.status.problems import Problem
from cmkit.status.screening import Install, Version

VERSIONS = {
    v.name.casefold(): v
    for v in (
        Version("Planner 1.0", "Planner", "1.0"),
        Version("Planner 1.1", "Planner", "1.1"),
        Version("Planner 1.10", "Planner", "1.10"),
        Version("Planner 2.0", "Planner", "2.0"),
        Version("Viewer 1.0", "Viewer", "1.0"),
    )
}
INSTALLS = [
    Install("North Planner", date(2026, 9, 1), "Planner 1.0"),
    Install("North Planner", date(2026, 10, 1), "Planner 1.1"),
    Install("South Viewer", date(2026, 10, 2), "Viewer 1.0"),
]


def problem(
    number: int,
    priority: str = "1",
    found_in: str = "Planner 1.0",
    fixed_in: str = "",
    cause: str = "Design",
    created: str = "2026-10-10T09:00:00",
) -> Problem:
    return Problem(
        number,
        "Bug",
        f"Bug {number}",
        "New",
        priority,
        found_in,
        fixed_in,
        None,
        5,
        cause,
        None,
        datetime.fromisoformat(created),
    )


def test_version_numbers_order_part_by_part_numbers_as_numbers() -> None:
    numbers = ["1.10", "2.0", "1.1", "1.0", "1.0.1"]
    assert sorted(numbers, key=screening.parts) == ["1.0", "1.0.1", "1.1", "1.10", "2.0"]


def test_a_site_system_runs_the_release_of_its_latest_install() -> None:
    assert screening.running(INSTALLS) == {
        "North Planner": "Planner 1.1",
        "South Viewer": "Viewer 1.0",
    }


def test_a_problem_is_in_a_release_of_its_line_from_its_found_in_up_to_its_fixed_in() -> None:
    def held(found: str, fixed: str | None, release: str) -> bool:
        return screening.in_release(
            VERSIONS[found.casefold()],
            VERSIONS[fixed.casefold()] if fixed else None,
            VERSIONS[release.casefold()],
        )

    assert held("Planner 1.0", None, "Planner 1.1")
    assert held("Planner 1.0", "Planner 2.0", "Planner 1.10")
    assert not held("Planner 1.0", "Planner 1.1", "Planner 1.1")
    assert not held("Planner 1.1", None, "Planner 1.0")
    assert not held("Planner 1.0", None, "Viewer 1.0")


def screened(*problems: Problem, since: date | None = None) -> dict[int, screening.Screening]:
    found = screening.screen(list(problems), VERSIONS, screening.running(INSTALLS), since)
    return {s.number: s for s in found}


def test_priority_1_in_a_release_a_site_system_runs_is_a_non_conformance() -> None:
    found = screened(problem(1, fixed_in="Planner 2.0"))
    assert found[1].non_conformance == "yes"
    assert found[1].non_conformance_reason == (
        "Board Priority 1, in Planner 1.1, which North Planner runs"
    )


def test_a_problem_fixed_in_the_release_a_site_system_runs_is_no_non_conformance() -> None:
    found = screened(problem(1, fixed_in="Planner 1.1"))
    assert (found[1].non_conformance, found[1].non_conformance_reason) == (
        "no",
        "In no release a site system runs",
    )


def test_a_problem_of_another_priority_is_no_non_conformance() -> None:
    found = screened(problem(1, priority="2 - High"))
    assert (found[1].non_conformance, found[1].non_conformance_reason) == (
        "no",
        "Board Priority 2 - High",
    )


def test_a_missing_input_reads_undetermined_and_names_it() -> None:
    found = screened(
        problem(1, found_in="Planner 9.9"),
        problem(2, priority=""),
        problem(3, found_in=""),
    )
    assert (found[1].non_conformance, found[1].non_conformance_reason) == (
        "undetermined",
        "Its found in release, Planner 9.9, names no Version",
    )
    assert (found[2].non_conformance, found[2].non_conformance_reason) == (
        "undetermined",
        "No Board Priority",
    )
    assert found[3].non_conformance_reason == "No found in release"


def test_no_install_in_the_warehouse_reads_undetermined_where_the_priority_is_1() -> None:
    found = screening.screen([problem(1)], VERSIONS, {}, None)
    assert (found[0].non_conformance, found[0].non_conformance_reason) == (
        "undetermined",
        "No install in the warehouse",
    )


def test_a_cause_two_others_found_since_the_day_share_needs_a_corrective_action() -> None:
    found = screened(
        problem(1),
        problem(2),
        problem(3),
        problem(4, cause="Interface"),
        problem(5, cause="Interface", created="2026-09-01T09:00:00"),
        problem(6, cause="Interface"),
        problem(7, cause=""),
        since=date(2026, 10, 1),
    )
    assert [found[n].corrective_action for n in range(1, 8)] == [
        "yes",
        "yes",
        "yes",
        "no",
        "yes",
        "no",
        "undetermined",
    ]
    assert (
        found[1].corrective_action_reason
        == "Cause Design, shared by 2 others found since 2026-10-01"
    )
    assert (
        found[4].corrective_action_reason
        == "Cause Interface, shared by 1 other found since 2026-10-01"
    )
    assert found[5].corrective_action_reason == (
        "Cause Interface, shared by 2 others found since 2026-10-01"
    )
    assert found[7].corrective_action_reason == "No Cause"


def test_without_since_every_problem_counts_toward_a_shared_cause() -> None:
    found = screened(
        problem(4, cause="Interface"),
        problem(5, cause="Interface", created="2026-09-01T09:00:00"),
        problem(6, cause="Interface"),
    )
    assert found[4].corrective_action_reason == "Cause Interface, shared by 2 others"


def test_the_report_heads_counts_and_gives_a_row_per_open_problem() -> None:
    listed = [problem(1, fixed_in="Planner 2.0"), problem(2, priority="3", cause="Interface")]
    made = screening.report(
        listed, VERSIONS, INSTALLS, date(2026, 10, 1), None, datetime(2026, 10, 20, 8)
    )
    assert made.heading == [
        "Problem screening, found since 2026-10-01, all areas, from the facts load of"
        " 2026-10-20T08:00:00Z",
        "Open problems screened: 2",
    ]
    assert {r["Metric"]: r["Figure"] for r in made.figures} == {
        "Site systems with an install": "2",
        "Non-conformances": "1",
        "Non-conformance undetermined": "0",
        "Corrective actions": "0",
        "Corrective action undetermined": "0",
    }
    assert made.rows[1] == {
        "Problem": 2,
        "Title": "Bug 2",
        "Non-conformance": "no",
        "Non-conformance reason": "Board Priority 3",
        "Corrective action": "no",
        "Corrective action reason": "Cause Interface, shared by 0 others found since 2026-10-01",
    }
    assert made.code == 1


def test_the_since_day_has_to_be_a_day() -> None:
    import pytest

    from cmkit.errors import Failure

    assert screening.day_of("2026-10-01") == date(2026, 10, 1)
    assert screening.day_of(None) is None
    with pytest.raises(Failure, match="^--since has to be a day, YYYY-MM-DD$"):
        screening.day_of("Oct 1")


def test_an_undetermined_screening_names_every_input_it_lacks() -> None:
    found = screened(problem(1, priority="", found_in=""))
    assert (found[1].non_conformance, found[1].non_conformance_reason) == (
        "undetermined",
        "No Board Priority; No found in release",
    )


def test_a_fixed_in_release_no_version_names_reads_undetermined_naming_it() -> None:
    found = screened(problem(1, fixed_in="Release-1.0"))
    assert (found[1].non_conformance, found[1].non_conformance_reason) == (
        "undetermined",
        "Its fixed in release, Release-1.0, names no Version",
    )


def test_the_report_counts_the_site_systems_with_an_install() -> None:
    made = screening.report([], VERSIONS, INSTALLS, None, None, datetime(2026, 10, 20, 8))
    figures = {r["Metric"]: r["Figure"] for r in made.figures}
    assert figures["Site systems with an install"] == "2"
