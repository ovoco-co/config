from datetime import date, datetime

import pytest

from cmkit.errors import Failure
from cmkit.status import engineering
from cmkit.status.engineering import Review, Run

ITERATIONS: list[engineering.Iteration] = [
    ("P\\Iteration 2", date(2026, 10, 19), date(2026, 10, 30))
]
LOADED = datetime(2026, 10, 31, 8)
REPOSITORIES = [("Repo", "DevMaster"), ("Other", "OtherMaster")]


def review(
    number: int,
    result: str = "reviewed",
    opened: datetime = datetime(2026, 10, 19, 9),
    completed: datetime | None = datetime(2026, 10, 20, 15),
    repository: str = "Repo",
    target: str = "DevMaster",
    status: str = "completed",
    bypassed: bool = False,
) -> Review:
    return Review(repository, number, target, status, opened, completed, result, bypassed)


def run(
    build: str,
    status: str,
    stored: datetime,
    repository: str = "Repo",
    branch: str = "DevMaster",
) -> Run:
    return Run(repository, build, 1, branch, status, stored)


def figures(made: engineering.Report, metric: str) -> dict[str, str]:
    return {f["Repository"]: f["Figure"] for f in made.figures if f["Metric"] == metric}


def made(
    reviews: list[Review] | None = None,
    runs: list[Run] | None = None,
    measures: list[tuple[str, str, int, str, str, str, float]] | None = None,
    repository: str | None = None,
) -> engineering.Report:
    return engineering.report(
        reviews or [],
        runs or [],
        measures or [],
        ITERATIONS,
        "P\\Iteration 2",
        None,
        REPOSITORIES,
        repository,
        LOADED,
    )


# T002: peer review and review time


def test_the_peer_review_share_counts_reviewed_over_completed_and_names_the_rest() -> None:
    reviews = [
        review(1),
        review(2),
        review(3),
        review(4, "self-approved"),
        review(5, completed=datetime(2026, 10, 1, 9)),
        review(6, status="abandoned"),
        review(7, target="feature"),
    ]
    report = made(reviews)
    assert figures(report, "Peer review") == {
        "Repo": "0.750, 3 of 4",
        "Other": "none",
        "Program": "0.750, 3 of 4",
    }
    assert "Completed without another person's review: Repo 4 (self-approved)" in report.named
    assert report.code == 1


def test_the_review_time_is_the_hours_from_opened_to_completed() -> None:
    reviews = [review(1), review(2, opened=datetime(2026, 10, 20, 13))]
    report = made(reviews)
    assert figures(report, "Review time")["Repo"] == (
        "median 16.0 hours, 85th percentile 30.0 hours"
    )
    assert report.code == 0


def test_a_policy_bypass_is_named_and_one_repository_alone_counts_with_repository() -> None:
    reviews = [review(1, bypassed=True), review(2, repository="Other", target="OtherMaster")]
    report = made(reviews, repository="other")
    assert set(figures(report, "Peer review")) == {"Other", "Program"}
    assert figures(report, "Peer review")["Program"] == "1.000, 1 of 1"
    assert "Completed with its policy bypassed: Repo 1" in made(reviews).named


# T003: build health and time to restore


def test_build_health_counts_the_integration_runs_that_passed_and_the_time_to_restore() -> None:
    runs = [
        run("10", "Succeeded", datetime(2026, 10, 20, 8)),
        run("11", "Failed", datetime(2026, 10, 20, 9)),
        run("12", "SucceededWithIssues", datetime(2026, 10, 20, 11)),
        run("13", "Failed", datetime(2026, 10, 20, 10), branch="refs/pull/7/merge"),
    ]
    report = made(runs=runs)
    assert figures(report, "Build health")["Repo"] == "0.667, 2 of 3"
    assert figures(report, "Time to restore")["Repo"] == "median 2.0 hours"
    assert figures(report, "Build health")["Other"] == "none"
    assert "Failed: Repo build 11, restored after 2.0 hours" in report.named
    assert report.code == 0


def test_a_failed_run_with_no_later_pass_is_named_as_not_restored_and_exits_1() -> None:
    runs = [
        run("10", "Succeeded", datetime(2026, 10, 20, 8)),
        run("11", "Failed", datetime(2026, 10, 29, 9)),
    ]
    report = made(runs=runs)
    assert figures(report, "Time to restore")["Repo"] == "none"
    assert "Failed and not restored: Repo build 11" in report.named
    assert report.code == 1


# T004: requirements test coverage and statement coverage


def trace(
    build: str, **levels: tuple[int, int]
) -> list[tuple[str, str, int, str, str, str, float]]:
    found = []
    for level, (with_tests, total) in levels.items():
        found += [
            ("Repo", build, 1, "traceability-summary", "", f"{level}.total", float(total)),
            (
                "Repo",
                build,
                1,
                "traceability-summary",
                "",
                f"{level}.that.have_test_cases",
                float(with_tests),
            ),
        ]
    return found


def test_the_coverage_reads_the_latest_run_with_a_trace_and_an_empty_level_as_none() -> None:
    runs = [
        run("10", "Succeeded", datetime(2026, 10, 20, 8)),
        run("11", "Succeeded", datetime(2026, 10, 21, 8)),
        run("12", "Succeeded", datetime(2026, 10, 22, 8)),
    ]
    measures = [
        *trace("10", hlrs=(1, 10)),
        *trace("11", sys_reqs=(0, 0), hlrs=(8, 10), llrs=(0, 0)),
        (
            "Repo",
            "11",
            1,
            "code-coverage-summary",
            "",
            "code_coverage_details.covered_statements",
            3.0,
        ),
        (
            "Repo",
            "11",
            1,
            "code-coverage-summary",
            "",
            "code_coverage_details.total_statements",
            5.0,
        ),
    ]
    report = made(runs=runs, measures=measures)
    assert figures(report, "Requirements test coverage")["Repo"] == (
        "system none, high-level 0.800 (8 of 10), low-level none, build 11"
    )
    assert figures(report, "Statement coverage")["Repo"] == "0.600, 3 of 5, build 11"
    assert figures(report, "Statement coverage")["Other"] == "none"
    assert "The latest run has no traceability summary: Repo build 12" in report.named


def test_an_iteration_with_no_days_is_refused_as_the_work_metrics_refuse_it() -> None:
    with pytest.raises(Failure, match="Iteration Nowhere is not in the warehouse"):
        engineering.report([], [], [], ITERATIONS, "Nowhere", None, REPOSITORIES, None, LOADED)
    with pytest.raises(Failure, match="Repository Elsewhere is not in the settings file"):
        made(repository="Elsewhere")


def test_the_pull_requests_past_the_programs_85th_percentile_of_review_time_are_named() -> None:
    reviews = [
        review(n, opened=datetime(2026, 10, 20, 9), completed=datetime(2026, 10, 20, 9 + n))
        for n in range(1, 8)
    ]
    report = made(reviews)
    assert figures(report, "Review time")["Program"] == (
        "median 4.0 hours, 85th percentile 6.0 hours"
    )
    assert "Past the 85th percentile of review time: Repo 7" in report.named


def test_a_run_whose_summaries_count_nothing_names_its_build_in_both_coverage_rows() -> None:
    runs = [run("11", "Succeeded", datetime(2026, 10, 21, 8))]
    measures = [
        *trace("11", hlrs=(0, 0)),
        (
            "Repo",
            "11",
            1,
            "code-coverage-summary",
            "",
            "code_coverage_details.covered_statements",
            0.0,
        ),
        (
            "Repo",
            "11",
            1,
            "code-coverage-summary",
            "",
            "code_coverage_details.total_statements",
            0.0,
        ),
    ]
    report = made(runs=runs, measures=measures)
    assert figures(report, "Statement coverage")["Repo"] == "none, build 11"
