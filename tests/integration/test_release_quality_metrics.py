"""Counts the release quality metrics of a store's releases, scans, designs, and sites."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit.record import store
from tests.integration.test_warehouse import build, create, drop, run, workspace

pytestmark = pytest.mark.integration

ITERATION = "Repo\\Iteration 2"
TAGS = [
    ("Release-1.0-FR-B1", "2026-10-02T09:00:00Z"),
    ("Release-1.1-FR-B1", "2026-10-09T09:00:00Z"),
    ("Release-1.2-ER-B4", "2026-10-12T09:00:00Z"),
]
# Release-1.0-FR-B1 has 2 blocking findings of 7; Release-1.2-ER-B4 has 1 in category III;
# Release-1.1-FR-B1 has no scan. Formal coverage 1 of 2, all 2 of 3; the command exits 1.
SCANS = [
    ("Release-1.0-FR-B1", "Static scan", "I", 0),
    ("Release-1.0-FR-B1", "Static scan", "II", 2),
    ("Release-1.0-FR-B1", "Static scan", "III", 5),
    ("Release-1.2-ER-B4", "Static scan", "III", 1),
]
# The two formal releases were read for their design, and the first has two findings.
OBJECTS = [
    ("Release-1.0-FR-B1", "Orders"),
    ("Release-1.0-FR-B1", "Lines"),
    ("Release-1.1-FR-B1", "Orders"),
]
FINDINGS = ["D-1", "D-2"]
# Three expected site systems: one runs the expected release, one an earlier one, one none.
EXPECTED = [("Site A", "System 1"), ("Site A", "System 2"), ("Site B", "System 1")]
INSTALLS = [
    (1, "Site A", "System 1", "Release-1.1-FR-B1", "2026-10-15"),
    (2, "Site A", "System 2", "Release-1.0-FR-B1", "2026-10-04"),
]
TYPES = [
    "work_item",
    "work_item_state",
    "install",
    "iteration",
    "tag",
    "release_scan",
    "design_finding",
    "design_object",
    "site_expected",
]


@pytest.fixture
def measured(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[Path]:
    """Yield a workspace whose warehouse has the store's rows loaded."""
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        folder = workspace(tmp_path, cm)
        settings_file = folder / "settings.toml"
        settings_file.write_text(
            settings_file.read_text() + '\n[release]\nblocking_categories = ["I", "II"]\n'
            '[release.types]\n"Engineering" = "Release-.*-ER-B[0-9]+"\n'
            '"Formal" = "Release-.*-FR-B[0-9]+"\n'
        )
        store.create(folder)
        with store.connect(folder) as db:
            db.execute(
                "INSERT INTO iteration (path, start, finish) VALUES (?, ?, ?)",
                (ITERATION, "2026-10-01", "2026-10-27"),
            )
            db.executemany(
                "INSERT INTO tag (name, repository, commit_id, tagged_at)"
                " VALUES (?, 'Repo', 'a', ?)",
                TAGS,
            )
            db.executemany(
                "INSERT INTO release_scan (tag, tool, category, findings, scanned_on, source)"
                " VALUES (?, ?, ?, ?, '2026-10-13', 'sheet')",
                SCANS,
            )
            db.executemany(
                "INSERT INTO design_object (database, side, release, object_type, parent_object,"
                " object_name, data_type, read_at)"
                " VALUES ('Planner', 'delivered', ?, 'table', '', ?, '', '2026-10-14T09:00:00Z')",
                OBJECTS,
            )
            db.executemany(
                "INSERT INTO design_finding (tag, database, source, finding, detail, change,"
                " found_at) VALUES ('Release-1.0-FR-B1', 'Planner', 'check', ?, '', '',"
                " '2026-10-14T09:00:00Z')",
                [(f,) for f in FINDINGS],
            )
            db.executemany(
                "INSERT INTO site_expected (site_key, system_key, site, system, release)"
                " VALUES (?, ?, ?, ?, 'Release-1.1-FR-B1')",
                [(s.lower(), y.lower(), s, y) for s, y in EXPECTED],
            )
            db.executemany(
                "INSERT INTO install (id, site, system, release, date) VALUES (?, ?, ?, ?, ?)",
                INSTALLS,
            )
            db.commit()
        argv = ["--workspace", str(folder)]
        assert run([*argv, "warehouse", "tables", "apply"], capsys)[0] == 0
        export = ["record", "export", *(a for t in TYPES for a in ("--type", t))]
        assert run([*argv, *export], capsys)[0] == 0
        records = str(folder / "output" / "records")
        code, out, err = run([*argv, "warehouse", "facts", "--from", records], capsys)
        # The installs name sites the CM tables lack, which the facts load names and exits 1 on.
        assert code in (0, 1) and "fact_release_scan: 4 read, 4 added" in out, (out, err)
        yield folder
    finally:
        drop(cm)


def test_the_release_quality_metrics_match_a_count_by_hand(
    measured: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["--workspace", str(measured), "--json", "status", "release-quality"]
    code, out, err = run([*argv, "--iteration", ITERATION], capsys)
    assert code == 1, err
    body = json.loads(out)
    figures = {(f["Metric"], f["Group"]): f["Figure"] for f in body["figures"]}
    assert figures == {
        ("Security findings", "Engineering"): "0 blocking of 1",
        ("Security findings", "Formal"): "2 blocking of 7",
        ("Security findings", "All releases"): "2 blocking of 8",
        ("Scan coverage", "Engineering"): "1.000, 1 of 1",
        ("Scan coverage", "Formal"): "0.500, 1 of 2",
        ("Scan coverage", "All releases"): "0.667, 2 of 3",
        ("Database findings", "Engineering"): "none",
        ("Database findings", "Formal"): "2 findings over 2 releases read",
        ("Database findings", "All releases"): "2 findings over 2 releases read",
        ("Design coverage", "Engineering"): "0.000, 0 of 1",
        ("Design coverage", "Formal"): "1.000, 2 of 2",
        ("Design coverage", "All releases"): "0.667, 2 of 3",
        ("Sites at the expected release", "Site A"): "0.500, 1 of 2",
        ("Sites at the expected release", "Site B"): "0.000, 0 of 1",
        ("Sites at the expected release", "All sites"): "0.333, 1 of 3",
    }
    assert body["named"] == [
        "Blocking findings: Release-1.0-FR-B1, 2 of 7",
        "Not scanned: Release-1.1-FR-B1",
        "Database findings: Release-1.0-FR-B1, 2",
        "Design not read: Release-1.2-ER-B4",
        "Not at the expected release: Site A, System 2 expects Release-1.1-FR-B1,"
        " runs Release-1.0-FR-B1",
        "Not at the expected release: Site B, System 1 expects Release-1.1-FR-B1, not installed",
    ]
