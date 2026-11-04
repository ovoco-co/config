"""Scan results read from a scanner's SARIF file."""

import json
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.release import sarif, shipping
from tests.unit.status_store import FR, WORKSPACE, loaded

REAL = Path(__file__).parent.parent / "fixtures" / "sarif" / "ruff.sarif"


def run(name: str, results: list[dict[str, Any]], **more: Any) -> dict[str, Any]:
    return {
        "tool": {"driver": {"name": name, **more.pop("driver", {})}},
        "results": results,
        **more,
    }


def file(folder: Path, *runs: dict[str, Any]) -> Path:
    path = folder / "scan.sarif"
    path.write_text(json.dumps({"version": "2.1.0", "runs": list(runs)}))
    return path


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    return loaded(
        tmp_path, tags=True, workspace=WORKSPACE + '[release]\nblocking_categories = ["error"]\n'
    )


def counts(rows: list[tuple[int, dict[str, str]]]) -> dict[tuple[str, str], str]:
    return {(c["Tool"], c["Category"]): c["Findings"] for _, c in rows}


def test_a_real_tools_file_gives_its_name_and_a_count_for_each_level() -> None:
    rows = sarif.rows(REAL, "2026-10-10")
    assert counts(rows) == {("ruff", "error"): "6", ("ruff", "warning"): "0", ("ruff", "note"): "0"}
    assert {c["Scanned On"] for _, c in rows} == {"2026-10-10"}


def test_the_level_comes_from_the_result_then_the_rule_then_warning(tmp_path: Path) -> None:
    rules = [{"id": "R1", "defaultConfiguration": {"level": "note"}}, {"id": "R2"}]
    results: list[dict[str, Any]] = [
        {"ruleId": "R1", "level": "error"},
        {"ruleId": "R1"},
        {"ruleIndex": 0},
        {"ruleId": "R2"},
        {"ruleId": "R9", "level": "none"},
    ]
    rows = sarif.rows(file(tmp_path, run("Scan", results, driver={"rules": rules})), "2026-10-10")
    assert counts(rows) == {
        ("Scan", "error"): "1",
        ("Scan", "warning"): "1",
        ("Scan", "note"): "2",
        ("Scan", "none"): "1",
    }


def test_suppressed_and_passing_results_are_left_out(tmp_path: Path) -> None:
    results: list[dict[str, Any]] = [
        {"level": "error", "suppressions": [{"kind": "inSource"}]},
        {"level": "error", "suppressions": [{"kind": "external", "status": "rejected"}]},
        {"level": "error", "kind": "pass"},
        {"level": "error", "kind": "fail"},
    ]
    rows = sarif.rows(file(tmp_path, run("Scan", results)), "2026-10-10")
    assert counts(rows)[("Scan", "error")] == "2"


def test_runs_of_one_tool_add_up_and_the_day_comes_from_the_run(tmp_path: Path) -> None:
    ended = {"invocations": [{"endTimeUtc": "2026-10-09T23:10:00Z"}]}
    later = {"invocations": [{"endTimeUtc": "2026-10-10T01:00:00Z"}]}
    path = file(
        tmp_path,
        run("Scan", [{"level": "error"}], **ended),
        run("scan", [{"level": "error"}, {"level": "note"}], **later),
        run("Other", [], **ended),
    )
    rows = sarif.rows(path, None)
    assert counts(rows)[("Scan", "error")] == "2" and counts(rows)[("Scan", "note")] == "1"
    assert counts(rows)[("Other", "error")] == "0"
    days = {c["Tool"]: c["Scanned On"] for _, c in rows}
    assert days == {"Scan": "2026-10-10", "Other": "2026-10-09"}


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("{not json", "is not a SARIF file"),
        ('{"version": "2.1.0"}', "is not a SARIF file"),
        ('{"version": "2.1.0", "runs": []}', "has no run"),
        ('{"version": "2.1.0", "runs": [{"results": []}]}', "names no tool"),
        ('{"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "S"}}}]}', "has no results"),
        (
            '{"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "S"}}, "results": []}]}',
            "names no end time; add --scanned-on",
        ),
        (
            '{"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "S"}},'
            ' "results": [{"level": "fatal"}]}]}',
            "has a result with the level fatal",
        ),
    ],
)
def test_a_file_the_kit_cannot_count_is_refused(tmp_path: Path, body: str, message: str) -> None:
    path = tmp_path / "scan.sarif"
    path.write_text(body)
    with pytest.raises(sarif.Refused, match=message):
        sarif.rows(path, None)


def test_the_load_takes_a_sarif_file_in_place_of_the_sheet(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    report = shipping.load_scans(ready, tmp_path, FR, REAL, "T", False, "2026-10-10")
    assert report.written and report.kept == 3
    assert shipping.scans(tmp_path, FR)[0] == {
        "Tool": "ruff",
        "Category": "error",
        "Findings": 6,
        "Scanned on": "2026-10-10",
    }
    assert shipping.status(ready, tmp_path, FR)[0]["State"] == "blocked"
    with pytest.raises(sarif.Refused, match="is not year-month-day"):
        shipping.load_scans(ready, tmp_path, FR, REAL, "T", False, "10 Oct")
    sheet_file = tmp_path / "s.csv"
    sheet_file.write_text("Tool,Category,Findings,Scanned On\nStatic scan,I,0,2026-10-10\n")
    with pytest.raises(sarif.Refused, match="--scanned-on goes with a SARIF file"):
        shipping.load_scans(ready, tmp_path, FR, sheet_file, "T", False, "2026-10-10")


def test_the_command_loads_a_sarif_file(
    ready: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(tmp_path), "release", "scans", FR, str(REAL)]
    assert cli.main(base) == 2
    assert "names no end time; add --scanned-on" in capsys.readouterr().err
    assert cli.main([*base, "--scanned-on", "2026-10-10"]) == 0
    out = capsys.readouterr().out
    assert f"Scans of {FR} loaded" in out and "Kept: 3" in out


def test_files_of_more_than_one_tool_load_together(
    ready: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ended = {"invocations": [{"endTimeUtc": "2026-10-09T23:10:00Z"}]}
    other = file(tmp_path, run("Other scan", [{"level": "note"}], **ended))
    report = shipping.load_scans(ready, tmp_path, FR, [REAL, other], "T", False, "2026-10-10")
    assert report.written and report.kept == 6
    assert {r["Tool"] for r in shipping.scans(tmp_path, FR)} == {"ruff", "Other scan"}
    sheet_file = tmp_path / "s.csv"
    sheet_file.write_text("Tool,Category,Findings,Scanned On\nStatic scan,I,0,2026-10-10\n")
    both = shipping.load_scans(ready, tmp_path, FR, [REAL, sheet_file], "T", False, "2026-10-10")
    assert both.written and both.kept == 4
    assert {r["Tool"] for r in shipping.scans(tmp_path, FR)} == {"ruff", "Static scan"}
    again = tmp_path / "t.csv"
    again.write_text("Tool,Category,Findings,Scanned On\nDependency scan,II,1,2026-10-10\n")
    with pytest.raises(sarif.Refused, match="Give one sheet"):
        shipping.load_scans(ready, tmp_path, FR, [sheet_file, again], "T", False, None)
    base = ["--workspace", str(tmp_path), "release", "scans", FR]
    assert cli.main([*base, str(REAL), str(other), "--scanned-on", "2026-10-10"]) == 0
    assert "Kept: 6" in capsys.readouterr().out


def test_a_file_that_is_absent_is_named_whatever_else_the_command_has(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit import sheet

    missing = tmp_path / "nofile.sarif"
    with pytest.raises(sheet.NoFile, match="No file: .*nofile.sarif"):
        shipping.load_scans(ready, tmp_path, FR, missing, "T", False, "2026-10-10")
    with pytest.raises(sheet.NoFile, match="No file: .*nofile.sarif"):
        shipping.load_scans(ready, tmp_path, FR, [REAL, missing], "T", False, "2026-10-10")


def test_the_day_given_fills_in_only_for_a_run_with_no_end_time(tmp_path: Path) -> None:
    ended = {"invocations": [{"endTimeUtc": "2026-10-09T23:10:00Z"}]}
    path = file(tmp_path, run("Timed", [], **ended), run("Untimed", []))
    days = {c["Tool"]: c["Scanned On"] for _, c in sarif.rows(path, "2026-10-12")}
    assert days == {"Timed": "2026-10-09", "Untimed": "2026-10-12"}


def test_an_end_time_that_is_no_date_is_refused_by_run(tmp_path: Path) -> None:
    path = file(tmp_path, run("Scan", [], invocations=[{"endTimeUtc": "yesterday"}]))
    with pytest.raises(sarif.Refused, match="Run 1 of .* has the end time yesterday"):
        sarif.rows(path, None)
