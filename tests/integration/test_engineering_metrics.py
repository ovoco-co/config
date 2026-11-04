"""Counts the engineering metrics of a store's pull requests and ATC runs in a warehouse."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit.record import store
from tests.integration.test_warehouse import build, create, drop, run, select, workspace

pytestmark = pytest.mark.integration

ITERATION = "Repo\\Iteration 2"
# Pull requests into DevMaster: 1 reviewed in 30 hours, 2 self-approved in 2 hours, 3 reviewed in
# 4 hours with its policy bypassed, 4 abandoned, 5 into another branch. Peer review 2 of 3, 0.667;
# review time median 4.0 hours, 85th percentile 30.0 hours.
PULL_REQUESTS = [
    (1, "completed", "DevMaster", "Ann", "2026-10-20T09:00:00Z", "2026-10-21T15:00:00Z", 0),
    (2, "completed", "DevMaster", "Ann", "2026-10-22T10:00:00Z", "2026-10-22T12:00:00Z", 0),
    (3, "completed", "DevMaster", "Ann", "2026-10-23T08:00:00Z", "2026-10-23T12:00:00Z", 1),
    (4, "abandoned", "DevMaster", "Ann", "2026-10-23T08:00:00Z", "2026-10-23T09:00:00Z", 0),
    (5, "completed", "feature", "Ann", "2026-10-23T08:00:00Z", "2026-10-23T09:00:00Z", 0),
]
VOTES = [(1, "Bob", 10), (2, "Ann", 10), (3, "Bob", 10), (5, "Ann", 10)]
# Runs: 10 passed, 11 failed, 12 passed 3 hours later, 13 a pull request build that failed.
# Build health 2 of 3, 0.667; time to restore 3.0 hours.
RUNS = [
    ("10", "DevMaster", "Succeeded", "2026-10-20T08:00:00Z"),
    ("11", "DevMaster", "Failed", "2026-10-21T09:00:00Z"),
    ("12", "DevMaster", "SucceededWithIssues", "2026-10-21T12:00:00Z"),
    ("13", "refs/pull/3/merge", "Failed", "2026-10-23T09:00:00Z"),
]
# Build 12's summaries: no system requirements, 8 of 10 high-level and 1 of 4 low-level with test
# cases, 3 of 5 statements covered.
MEASURES = [
    ("traceability-summary", "sys_reqs.total", 0.0),
    ("traceability-summary", "sys_reqs.that.have_test_cases", 0.0),
    ("traceability-summary", "hlrs.total", 10.0),
    ("traceability-summary", "hlrs.that.have_test_cases", 8.0),
    ("traceability-summary", "llrs.total", 4.0),
    ("traceability-summary", "llrs.that.have_test_cases", 1.0),
    ("code-coverage-summary", "code_coverage_details.covered_statements", 3.0),
    ("code-coverage-summary", "code_coverage_details.total_statements", 5.0),
]


@pytest.fixture
def measured(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[tuple[Path, str]]:
    """Yield a workspace and its CM database, whose warehouse has the store's rows loaded."""
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        folder = workspace(tmp_path, cm)
        settings_file = folder / "settings.toml"
        settings_file.write_text(
            settings_file.read_text()
            + '\n[code]\nrepository = "Repo"\nintegration_branch = "DevMaster"\n'
        )
        store.create(folder)
        with store.connect(folder) as db:
            db.execute(
                "INSERT INTO iteration (path, start, finish) VALUES (?, ?, ?)",
                (ITERATION, "2026-10-19", "2026-10-27"),
            )
            db.executemany(
                "INSERT INTO pull_request (id, repository, status, target_branch, created_by,"
                " created_at, closed_at, bypass_policy) VALUES (?, 'Repo', ?, ?, ?, ?, ?, ?)",
                PULL_REQUESTS,
            )
            db.executemany(
                "INSERT INTO pull_request_vote (pull_request_id, reviewer, vote) VALUES (?, ?, ?)",
                VOTES,
            )
            db.executemany(
                "INSERT INTO atc_run (folder, repository, project, build_id, job_attempt, branch,"
                " job_status, stored_at) VALUES (?, 'Repo', 'Demo', ?, 1, ?, ?, ?)",
                [(f"Repo/{b}", b, branch, status, at) for b, branch, status, at in RUNS],
            )
            db.executemany(
                "INSERT INTO atc_measure (folder, kind, part, measure, value)"
                " VALUES ('Repo/12', ?, '', ?, ?)",
                MEASURES,
            )
            db.commit()
        argv = ["--workspace", str(folder)]
        assert run([*argv, "warehouse", "tables", "apply"], capsys)[0] == 0
        types = [
            "work_item",
            "work_item_state",
            "install",
            "iteration",
            "pull_request",
            "pull_request_vote",
            "atc_run",
            "atc_measure",
        ]
        assert (
            run([*argv, "record", "export", *(a for t in types for a in ("--type", t))], capsys)[0]
            == 0
        )
        records = str(folder / "output" / "records")
        facts = run([*argv, "warehouse", "facts", "--from", records], capsys)
        assert facts[0] == 0, facts
        yield folder, cm
    finally:
        drop(cm)


def test_the_engineering_metrics_match_a_count_by_hand(
    measured: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, _ = measured
    argv = ["--workspace", str(folder), "--json", "status", "engineering"]
    code, out, err = run([*argv, "--iteration", ITERATION], capsys)
    assert code == 1, err
    body = json.loads(out)
    figures = {(f["Metric"], f["Repository"]): f["Figure"] for f in body["figures"]}
    assert {k: v for k, v in figures.items() if k[1] == "Repo"} == {
        ("Peer review", "Repo"): "0.667, 2 of 3",
        ("Review time", "Repo"): "median 4.0 hours, 85th percentile 30.0 hours",
        ("Build health", "Repo"): "0.667, 2 of 3",
        ("Time to restore", "Repo"): "median 3.0 hours",
        ("Requirements test coverage", "Repo"): (
            "system none, high-level 0.800 (8 of 10), low-level 0.250 (1 of 4), build 12"
        ),
        ("Statement coverage", "Repo"): "0.600, 3 of 5, build 12",
    }
    assert body["named"] == [
        "Completed without another person's review: Repo 2 (self-approved)",
        "Completed with its policy bypassed: Repo 3",
        "Failed: Repo build 11, restored after 3.0 hours",
    ]
    assert Path(body["files"][0]).name.startswith("status-engineering-")


def test_the_warehouse_rows_of_the_pull_requests_name_no_person(
    measured: tuple[Path, str],
) -> None:
    _, cm = measured
    rows = select(cm, "SELECT * FROM [wh].[fact_pull_request]")
    assert len(rows) == len(PULL_REQUESTS)
    assert not [v for row in rows for v in row if v in ("Ann", "Bob")]
    reviews = select(
        cm, "SELECT [pull_request_number], [review] FROM [wh].[fact_pull_request] ORDER BY 1"
    )
    assert [r[1] for r in reviews] == [
        "reviewed",
        "self-approved",
        "reviewed",
        "no approval",
        "self-approved",
    ]
