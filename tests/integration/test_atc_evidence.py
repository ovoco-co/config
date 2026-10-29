"""Runs the collect on a real evidence store, named in CM_TEST_EVIDENCE."""

import json
import os
import sqlite3
from pathlib import Path

import pytest

from cmkit import cli
from cmkit.pipeline import evidence

pytestmark = pytest.mark.integration
WORKSPACE = '[workspace]\nname = "Evidence"\nnetwork = "north"\n[atc]\nevidence_store = "{}"\n'


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = os.environ.get("CM_TEST_EVIDENCE")
    if not root:
        pytest.skip("CM_TEST_EVIDENCE names no evidence store")
    (tmp_path / "settings.toml").write_text(WORKSPACE.format(Path(root).as_posix()))
    assert cli.main(["--workspace", str(tmp_path), "record", "create"]) == 0
    return tmp_path


def files(root: Path) -> list[tuple[str, int, int]]:
    found = [p for p in root.rglob("*") if p.is_file()]
    return sorted((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in found)


def test_one_collect_loads_each_runs_evidence_and_a_second_writes_nothing(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = Path(os.environ["CM_TEST_EVIDENCE"])
    before = files(root)
    capsys.readouterr()
    code = cli.main(["--workspace", str(workspace), "--json", "pipeline", "collect"])
    first = json.loads(capsys.readouterr().out)
    assert code == 0 and first["refused"] == [] and first["evidence"]
    with sqlite3.connect(workspace / "record.db") as db:
        for name, table in evidence.TABLES.items():
            reported = sum(run["written"][name] for run in first["evidence"])
            assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone() == (reported,), name
        loaded = db.execute("SELECT COUNT(*) FROM atc_evidence").fetchone()[0]
        runs = db.execute("SELECT COUNT(*) FROM atc_run").fetchone()[0]
        counts = [
            db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
            for table in evidence.TABLES.values()
        ]
    assert loaded == len(first["evidence"]) and runs == first["read"] == first["new"]
    assert loaded + len(first["without"]) == runs
    code = cli.main(["--workspace", str(workspace), "--json", "pipeline", "collect"])
    second = json.loads(capsys.readouterr().out)
    assert code == 0 and (second["new"], second["evidence"]) == (0, [])
    with sqlite3.connect(workspace / "record.db") as db:
        assert counts == [
            db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
            for table in evidence.TABLES.values()
        ]
    assert files(root) == before


def test_each_runs_measures_are_its_summary_exports_numbers(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = Path(os.environ["CM_TEST_EVIDENCE"])
    assert cli.main(["--workspace", str(workspace), "pipeline", "collect"]) == 0
    capsys.readouterr()
    with sqlite3.connect(workspace / "record.db") as db:
        folders = [row[0] for row in db.execute("SELECT folder FROM atc_evidence")]
        kept = {
            (folder, kind, measure): value
            for folder, kind, part, measure, value in db.execute(
                "SELECT folder, kind, part, measure, value FROM atc_measure"
            )
            if part == ""
        }
        named = {row[0] for row in db.execute("SELECT DISTINCT measure FROM atc_measure")}
    assert kept and not named & {"build_id", "pipeline_id", "commit_hash", "branch"}
    checked = 0
    for folder in folders:
        for path in (root / folder).rglob("*code-coverage-summary.export.json"):
            record = json.loads(path.read_text(encoding="utf-8"))[0]
            details = record["code_coverage_details"]
            for field in ("covered_statements", "total_statements"):
                measure = f"code_coverage_details.{field}"
                assert kept[(folder, "code-coverage-summary", measure)] == details[field]
            checked += 1
        for path in (root / folder).rglob("*traceability-summary.export.json"):
            record = json.loads(path.read_text(encoding="utf-8"))[0]
            orphans = kept[(folder, "traceability-summary", "orphan_count")]
            assert orphans == record["orphan_count"]
            checked += 1
        if not any((root / folder).rglob("*calculate-artifact-volatility-summary.export.json")):
            assert not [
                k for k in kept if k[:2] == (folder, "calculate-artifact-volatility-summary")
            ]
    assert checked


def test_the_facts_load_keeps_each_measure_with_its_runs_build_and_commit(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.integration.test_warehouse import build, create, drop, select
    from tests.integration.test_warehouse import workspace as warehouse_workspace

    assert cli.main(["--workspace", str(workspace), "pipeline", "collect"]) == 0
    with sqlite3.connect(workspace / "record.db") as db:
        expected = sorted(
            (str(build_id), str(commit), kind, part, measure, value)
            for build_id, commit, kind, part, measure, value in db.execute(
                "SELECT r.build_id, r.commit_hash, m.kind, m.part, m.measure, m.value "
                "FROM atc_measure m JOIN atc_run r ON r.folder = m.folder"
            )
        )
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        settings = workspace / "settings.toml"
        evidence_lines = settings.read_text().split("[atc]", 1)[1]
        warehouse_workspace(workspace, cm)
        settings.write_text(settings.read_text() + "[atc]" + evidence_lines)
        argv = ["--workspace", str(workspace)]
        assert cli.main([*argv, "warehouse", "tables", "apply"]) == 0
        types = ["work_item", "work_item_state", "install", "iteration", "atc_run", "atc_measure"]
        assert (
            cli.main([*argv, "record", "export", *(a for t in types for a in ("--type", t))]) == 0
        )
        records = str(workspace / "output" / "records")
        assert cli.main([*argv, "warehouse", "facts", "--from", records]) == 0
        capsys.readouterr()
        loaded = select(
            cm,
            "SELECT [build_id], [commit_hash], [kind], [part], [measure], [value] "
            "FROM [wh].[fact_atc_measure]",
        )
    finally:
        drop(cm)
    assert expected and sorted(tuple(row) for row in loaded) == expected
