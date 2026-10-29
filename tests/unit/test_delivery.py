from datetime import date, datetime

import pytest

from cmkit.errors import Failure
from cmkit.status import delivery
from cmkit.status.delivery import Install, Release, Submission

ITERATIONS: list[delivery.Iteration] = [
    ("P\\Iteration 2", date(2026, 10, 1), date(2026, 10, 30)),
]
LOADED = datetime(2026, 10, 28, 8)
FORMS = {"Engineering": "Release-.*-ER-B[0-9]+", "Formal": "Release-.*-FR-B[0-9]+"}


def release(name: str, tagged: datetime) -> Release:
    return Release(name, "Repo", tagged)


def submission(
    deliverable: str,
    due: date,
    submitted: date | None = None,
    decision: str | None = None,
    decided: date | None = None,
    contract: str = "C1",
    revision: str = "A",
) -> Submission:
    return Submission(
        contract, "", deliverable, revision, due, submitted, decision, decided, "Design"
    )


def made(
    releases: list[Release] | None = None,
    found_in: dict[int, str] | None = None,
    installs: list[Install] | None = None,
    submissions: list[Submission] | None = None,
) -> delivery.Report:
    return delivery.report(
        releases or [],
        found_in or {},
        installs or [],
        submissions or [],
        ITERATIONS,
        None,
        "2026-10-01:2026-10-30",
        FORMS,
        LOADED,
    )


def figures(report: delivery.Report, metric: str) -> dict[str, str]:
    return {f["Group"]: f["Figure"] for f in report.figures if f["Metric"] == metric}


# T002: release frequency and change failure rate


def test_releases_count_by_type_and_a_release_with_a_defect_found_in_it_failed() -> None:
    releases = [
        release("Release-1.0-FR-B1", datetime(2026, 10, 2, 9)),
        release("Release-1.1-FR-B1", datetime(2026, 10, 9, 9)),
        release("Release-1.2-FR-B1", datetime(2026, 10, 16, 9)),
        release("Release-1.2-ER-B4", datetime(2026, 10, 12, 9)),
        release("build-123", datetime(2026, 10, 12, 9)),
        release("Release-0.9-FR-B1", datetime(2026, 9, 2, 9)),
    ]
    report = made(releases, found_in={12: "release-1.1-fr-b1", 15: "Release-1.1-FR-B1"})
    assert figures(report, "Release frequency") == {
        "Engineering": "1 release",
        "Formal": "3 releases",
        "All releases": "4 releases",
    }
    assert figures(report, "Change failure rate") == {
        "Engineering": "0.000, 0 of 1",
        "Formal": "0.333, 1 of 3",
        "All releases": "0.250, 1 of 4",
    }
    assert "Failed: Release-1.1-FR-B1, found in it: 12, 15" in report.named
    assert report.code == 0


# T003: delivery lead time


def test_the_delivery_lead_time_is_the_days_from_tag_to_install_and_an_untagged_one_is_named() -> (
    None
):
    releases = [
        release("Release-8.0.0.3-FR-B1", datetime(2026, 10, 25, 18, 41)),
        release("Release-8.0.0.2-FR-B1", datetime(2026, 9, 27, 4, 16)),
    ]
    installs = [
        Install("Norfolk MPC", "Planner 1", "Release-8.0.0.3-FR-B1", date(2026, 10, 26)),
        Install("San Diego MPC", "Planner 1", "Release-8.0.0.2-FR-B1", date(2026, 10, 26)),
        Install("Yokosuka MPC", "Planner 1", "Release-7.9-FR-B1", date(2026, 10, 26)),
        Install("Yokosuka MPC", "Planner 1", "Release-8.0.0.2-FR-B1", date(2026, 9, 3)),
    ]
    report = made(releases, installs=installs)
    assert figures(report, "Delivery lead time")["Formal"] == (
        "median 15.0 days, 85th percentile 29.0 days"
    )
    assert figures(report, "Delivery lead time")["Engineering"] == "none"
    assert (
        "Installed with no release tag: Release-7.9-FR-B1 at Yokosuka MPC, Planner 1 on 2026-10-26"
        in report.named
    )


# T004: on-time delivery and acceptance


def test_on_time_delivery_counts_the_submissions_due_and_names_the_late_and_overdue() -> None:
    submissions = [
        submission("A001", date(2026, 10, 10), date(2026, 10, 9)),
        submission("A002", date(2026, 10, 12), date(2026, 10, 12)),
        submission("A003", date(2026, 10, 14), date(2026, 10, 16)),
        submission("A004", date(2026, 10, 20)),
        submission("A005", date(2026, 10, 29)),
        submission("A006", date(2026, 9, 20), date(2026, 9, 25), contract="C2"),
    ]
    report = made(submissions=submissions)
    assert figures(report, "On-time delivery") == {
        "C1": "0.500, 2 of 4",
        "C2": "none",
        "All contracts": "0.500, 2 of 4",
    }
    assert "Late: C1 A003 revision A (Design), due 2026-10-14, submitted 2026-10-16" in report.named
    assert "Overdue: C1 A004 revision A (Design), due 2026-10-20" in report.named
    assert report.code == 1


def test_acceptance_counts_the_decisions_and_the_latest_decision_sets_the_exit() -> None:
    submissions = [
        submission("A00A", date(2026, 9, 10), date(2026, 9, 9), "disapproved", date(2026, 10, 2)),
        submission(
            "A00A",
            date(2026, 9, 30),
            date(2026, 9, 29),
            "approved",
            date(2026, 10, 6),
            revision="B",
        ),
        submission(
            "A003",
            date(2026, 9, 20),
            date(2026, 9, 19),
            "approved with comments",
            date(2026, 10, 24),
            revision="C",
        ),
    ]
    report = made(submissions=submissions)
    assert figures(report, "Acceptance")["All contracts"] == "0.667, 2 of 3"
    assert "Not accepted: C1 A00A revision A (Design), disapproved on 2026-10-02" in report.named
    assert report.code == 0
    later = [
        *submissions,
        submission(
            "A003",
            date(2026, 10, 5),
            date(2026, 10, 1),
            "disapproved",
            date(2026, 10, 26),
            revision="D",
        ),
    ]
    assert made(submissions=later).code == 1


def test_no_release_types_is_refused() -> None:
    with pytest.raises(Failure, match="Settings file names no release.types"):
        delivery.report([], {}, [], [], ITERATIONS, None, "2026-10-01:2026-10-30", {}, LOADED)


def test_a_defect_reads_the_found_in_release_of_its_latest_revision_by_the_day() -> None:
    from cmkit.status.metrics import revision_of

    def row(number: int, rev: int, at: datetime, kind: str, found: str) -> tuple[object, ...]:
        return (
            number,
            rev,
            at,
            kind,
            "Active",
            "P",
            "P",
            None,
            None,
            "InProgress",
            None,
            "",
            None,
            None,
            None,
            None,
            found,
            None,
        )

    revisions = [
        revision_of(row(12, 1, datetime(2026, 10, 2), "Bug", "Release-1.0-FR-B1")),
        revision_of(row(12, 2, datetime(2026, 10, 5), "Bug", "Release-1.1-FR-B1")),
        revision_of(row(12, 3, datetime(2026, 10, 29), "Bug", "Release-1.2-FR-B1")),
        revision_of(row(13, 1, datetime(2026, 10, 2), "User Story", "Release-1.0-FR-B1")),
        revision_of(row(14, 1, datetime(2026, 10, 2), "Bug", "")),
    ]
    found = delivery.found_in_release(revisions, ["Bug"], date(2026, 10, 28))
    assert found == {12: "Release-1.1-FR-B1"}
