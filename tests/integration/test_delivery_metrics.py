"""Counts the release and delivery metrics of a store's tags, installs, and submissions."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit.record import store
from tests.integration.test_warehouse import build, create, drop, run, select, workspace

pytestmark = pytest.mark.integration

ITERATION = "Repo\\Iteration 2"
# Releases within the days: two formal, one engineering, and a tag of no type. Bug 12 was found in
# Release-1.1-FR-B1. Formal: 2 releases, change failure 0.500; all: 3 releases, 0.333.
TAGS = [
    ("Release-1.0-FR-B1", "2026-10-02T09:00:00Z"),
    ("Release-1.1-FR-B1", "2026-10-09T09:00:00Z"),
    ("Release-1.2-ER-B4", "2026-10-12T09:00:00Z"),
    ("build-123", "2026-10-12T09:00:00Z"),
]
# Installs: 2 days and 10 days from the tag, and one of a release that is no tag. Formal lead
# time median 6.0 days, 85th percentile 10.0 days.
INSTALLS = [
    (1, "Site A", "System 1", "Release-1.0-FR-B1", "2026-10-04"),
    (2, "Site B", "System 1", "Release-1.1-FR-B1", "2026-10-19"),
    (3, "Site C", "System 1", "Release-0.5-FR-B1", "2026-10-20"),
]
# Submissions: A001 on time and approved, A002 late and disapproved, A003 overdue. On-time 1 of 3,
# 0.333; acceptance 1 of 2, 0.500; the command exits 1.
SUBMISSIONS = [
    ("A001", "A", "2026-10-10", "2026-10-09", "approved", "2026-10-15"),
    ("A002", "A", "2026-10-14", "2026-10-16", "disapproved", "2026-10-20"),
    ("A003", "A", "2026-10-20", "", "", ""),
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
            + '\n[release.types]\n"Engineering" = "Release-.*-ER-B[0-9]+"\n'
            '"Formal" = "Release-.*-FR-B[0-9]+"\n'
        )
        store.create(folder)
        with store.connect(folder) as db:
            db.execute(
                "INSERT INTO iteration (path, start, finish) VALUES (?, ?, ?)",
                (ITERATION, "2026-10-01", "2026-10-27"),
            )
            db.executemany(
                "INSERT INTO tag (name, repository, commit_id, tagged_by, tagged_at)"
                " VALUES (?, 'Repo', 'abc', 'Ann', ?)",
                TAGS,
            )
            db.executemany(
                "INSERT INTO install (id, site, system, release, date, installed_by)"
                " VALUES (?, ?, ?, ?, ?, 'Ann')",
                INSTALLS,
            )
            db.executemany(
                "INSERT INTO submission (contract_key, contract, delivery_order_key,"
                " delivery_order, deliverable_key, deliverable, revision, due, submitted,"
                " decision, decided) VALUES ('c1', 'C1', '', '', ?, ?, ?, ?, ?, ?, ?)",
                [(d.lower(), d, *rest) for d, *rest in SUBMISSIONS],
            )
            db.execute(
                "INSERT INTO work_item (id, rev, type, title, state, changed, iteration_path,"
                " found_in_release) VALUES (12, 1, 'Bug', 'Wrong day', 'Active',"
                " '2026-10-20T10:00:00Z', ?, 'Release-1.1-FR-B1')",
                (ITERATION,),
            )
            db.commit()
        argv = ["--workspace", str(folder)]
        assert run([*argv, "warehouse", "tables", "apply"], capsys)[0] == 0
        types = ["work_item", "work_item_state", "install", "iteration", "tag", "submission"]
        export = ["record", "export", *(a for t in types for a in ("--type", t))]
        assert run([*argv, *export], capsys)[0] == 0
        records = str(folder / "output" / "records")
        code, out, err = run([*argv, "warehouse", "facts", "--from", records], capsys)
        # The installs name sites the CM tables lack, which the facts load names and exits 1 on.
        assert code in (0, 1) and "fact_release: 4 read, 4 added" in out, (out, err)
        yield folder, cm
    finally:
        drop(cm)


def test_the_release_and_delivery_metrics_match_a_count_by_hand(
    measured: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, _ = measured
    argv = ["--workspace", str(folder), "--json", "status", "delivery", "--iteration", ITERATION]
    code, out, err = run(argv, capsys)
    assert code == 1, err
    body = json.loads(out)
    figures = {(f["Metric"], f["Group"]): f["Figure"] for f in body["figures"]}
    assert figures == {
        ("Release frequency", "Engineering"): "1 release",
        ("Release frequency", "Formal"): "2 releases",
        ("Release frequency", "All releases"): "3 releases",
        ("Change failure rate", "Engineering"): "0.000, 0 of 1",
        ("Change failure rate", "Formal"): "0.500, 1 of 2",
        ("Change failure rate", "All releases"): "0.333, 1 of 3",
        ("Delivery lead time", "Engineering"): "none",
        ("Delivery lead time", "Formal"): "median 6.0 days, 85th percentile 10.0 days",
        ("Delivery lead time", "All releases"): "median 6.0 days, 85th percentile 10.0 days",
        ("On-time delivery", "C1"): "0.333, 1 of 3",
        ("On-time delivery", "All contracts"): "0.333, 1 of 3",
        ("Acceptance", "C1"): "0.500, 1 of 2",
        ("Acceptance", "All contracts"): "0.500, 1 of 2",
    }
    assert body["named"] == [
        "Failed: Release-1.1-FR-B1, found in it: 12",
        "Installed with no release tag: Release-0.5-FR-B1 at Site C, System 1 on 2026-10-20",
        "Late: C1 A002 revision A, due 2026-10-14, submitted 2026-10-16",
        "Overdue: C1 A003 revision A, due 2026-10-20",
        "Not accepted: C1 A002 revision A, disapproved on 2026-10-20",
    ]


def test_the_warehouse_rows_of_the_releases_and_submissions_name_no_person(
    measured: tuple[Path, str],
) -> None:
    _, cm = measured
    rows = [
        *select(cm, "SELECT * FROM [wh].[fact_release]"),
        *select(cm, "SELECT * FROM [wh].[fact_submission]"),
    ]
    assert len(rows) == len(TAGS) + len(SUBMISSIONS)
    assert not [v for row in rows for v in row if v == "Ann"]
