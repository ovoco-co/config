from datetime import date, datetime

import pytest

from cmkit.errors import Failure
from cmkit.status import quality
from cmkit.status.delivery import Install, Release
from cmkit.status.quality import Expected, Finding, Reading, Scan

ITERATIONS: list[quality.Iteration] = [
    ("P\\Iteration 2", date(2026, 10, 1), date(2026, 10, 30)),
]
LOADED = datetime(2026, 10, 28, 8)
FORMS = {"Engineering": "R-.*-ER", "Formal": "R-.*-FR"}
RELEASES = [
    Release("R-1-FR", "Repo", datetime(2026, 10, 2, 9)),
    Release("R-2-FR", "Repo", datetime(2026, 10, 9, 9)),
    Release("R-3-ER", "Repo", datetime(2026, 10, 12, 9)),
    Release("R-0-FR", "Repo", datetime(2026, 9, 2, 9)),
]


def made(
    scans: list[Scan] | None = None,
    findings: list[Finding] | None = None,
    readings: list[Reading] | None = None,
    expected: list[Expected] | None = None,
    installs: list[Install] | None = None,
    releases: list[Release] | None = None,
) -> quality.Report:
    return quality.report(
        RELEASES if releases is None else releases,
        scans or [],
        findings or [],
        readings or [],
        expected or [],
        installs or [],
        ITERATIONS,
        None,
        "2026-10-01:2026-10-30",
        FORMS,
        ["I", "II"],
        [],
        LOADED,
    )


def figures(report: quality.Report, metric: str) -> dict[str, str]:
    return {f["Group"]: f["Figure"] for f in report.figures if f["Metric"] == metric}


# T002: security findings and scan coverage


def test_the_blocking_findings_and_the_releases_scanned_are_counted_by_type() -> None:
    scans = [
        Scan("R-1-FR", "Static scan", "I", 0, "sheet"),
        Scan("R-1-FR", "Static scan", "II", 2, "sheet"),
        Scan("R-1-FR", "Static scan", "III", 5, "sheet"),
        Scan("R-3-ER", "Static scan", "III", 1, "sheet"),
        Scan("R-0-FR", "Static scan", "I", 9, "sheet"),
    ]
    report = made(scans)
    assert figures(report, "Security findings") == {
        "Engineering": "0 blocking of 1",
        "Formal": "2 blocking of 7",
        "All releases": "2 blocking of 8",
    }
    assert figures(report, "Scan coverage") == {
        "Engineering": "1.000, 1 of 1",
        "Formal": "0.500, 1 of 2",
        "All releases": "0.667, 2 of 3",
    }
    assert "Blocking findings: R-1-FR, 2 of 7" in report.named
    assert "Not scanned: R-2-FR" in report.named
    assert report.code == 1


def test_a_period_with_no_release_reads_none_and_no_release_types_are_refused() -> None:
    report = made(releases=[])
    assert set(figures(report, "Security findings").values()) == {"none"}
    assert report.code == 0
    with pytest.raises(Failure, match="Settings file names no release.types"):
        quality.report(
            [], [], [], [], [], [], ITERATIONS, None, "2026-10-01:2026-10-30", {}, [], [], LOADED
        )


# T003: database findings and design coverage


def test_the_design_findings_and_the_releases_read_are_counted() -> None:
    findings = [Finding("R-1-FR", "Planner", "D-1"), Finding("R-1-FR", "Planner", "D-2")]
    readings = [
        Reading("R-1-FR", "Planner", "delivered"),
        Reading("R-2-FR", "Planner", "delivered"),
    ]
    report = made(findings=findings, readings=readings)
    assert figures(report, "Database findings")["Formal"] == "2 findings over 2 releases read"
    assert figures(report, "Design coverage")["Formal"] == "1.000, 2 of 2"
    assert figures(report, "Design coverage")["Engineering"] == "0.000, 0 of 1"
    assert "Database findings: R-1-FR, 2" in report.named
    assert "Design not read: R-3-ER" in report.named


# T004: sites at the expected release


def test_a_site_system_is_at_its_expected_release_by_its_latest_install_by_the_last_day() -> None:
    expected = [
        Expected("Norfolk", "Planner 1", "R-2-FR"),
        Expected("Norfolk", "Planner 2", "R-2-FR"),
        Expected("Yokosuka", "Planner 1", "R-2-FR"),
    ]
    installs = [
        Install("Norfolk", "Planner 1", "R-1-FR", date(2026, 10, 3)),
        Install("Norfolk", "Planner 1", "r-2-fr", date(2026, 10, 10)),
        Install("Norfolk", "Planner 2", "R-1-FR", date(2026, 10, 3)),
        Install("Norfolk", "Planner 2", "R-2-FR", date(2026, 10, 29)),
    ]
    report = made(expected=expected, installs=installs)
    assert figures(report, "Sites at the expected release") == {
        "Norfolk": "0.500, 1 of 2",
        "Yokosuka": "0.000, 0 of 1",
        "All sites": "0.333, 1 of 3",
    }
    assert "Not at the expected release: Norfolk, Planner 2 expects R-2-FR, runs R-1-FR" in (
        report.named
    )
    assert "Not at the expected release: Yokosuka, Planner 1 expects R-2-FR, not installed" in (
        report.named
    )
