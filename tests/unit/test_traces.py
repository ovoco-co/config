from pathlib import Path
from typing import Any

import pytest

from cmkit import settings as settings_module
from cmkit.api import moment
from cmkit.atc import atc
from cmkit.release import history
from cmkit.status import traces
from cmkit.store import store
from tests.unit.atc_store import (
    ATC_SECTION,
    EARLIER,
    EXPORTS,
    implementation,
    store_run,
    total,
    verification,
)
from tests.unit.status_store import ER, FR, WORKSPACE, loaded


def ready(tmp_path: Path) -> settings_module.Settings:
    (tmp_path / "evidence-store").mkdir()
    return loaded(tmp_path, tags=True, workspace=WORKSPACE + ATC_SECTION)


def collected(tmp_path: Path, s: settings_module.Settings) -> None:
    assert not atc.collect(s, tmp_path, "2026-10-11T13:00:00Z", dry_run=False).flagged()


def table(trace: traces.Trace, name: str) -> list[dict[str, Any]]:
    return next(t.rows for t in trace.tables if t.name == name)


def test_the_runs_of_a_release_are_the_branch_builds_of_the_tagged_commit(tmp_path: Path) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root)
    store_run(root, build="98", branch="refs/heads/DevMaster")
    store_run(root, build="501", branch="refs/pull/36/merge")
    store_run(root, build="504", commit=EARLIER)
    store_run(root, build="506", bundle=False)
    collected(tmp_path, s)
    with store.connect(tmp_path) as db:
        assert [run.build for run in traces.release_runs(db, FR)] == ["98", "503"]
        assert [run.build for run in traces.release_runs(db, ER)] == ["504"]
        with pytest.raises(history.NoTag, match="Tag v9 is not in the store"):
            traces.release_runs(db, "v9")


def test_unimplemented_lists_a_requirement_no_build_has_code_for(tmp_path: Path) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root)
    later = [
        implementation("VIEW-HLR-1", "/project/source_code/View.cs", "Draw", (1, 9)),
        implementation("view-llr-3"),
        implementation("view-llr-4"),
    ]
    store_run(root, build="505", exports={"implementation": later})
    collected(tmp_path, s)
    trace = traces.unimplemented(s, tmp_path, FR)
    assert [t.name for t in trace.tables] == ["requirements"]
    assert trace.tables[0].columns == ["Requirement", "Builds", "Reason"]
    assert table(trace, "requirements") == [
        {"Requirement": "view-llr-3", "Builds": "503, 505", "Reason": "Drawn by the platform"},
        {"Requirement": "view-llr-4", "Builds": "505", "Reason": ""},
    ]
    assert trace.flagged and trace.as_of == "2026-10-11T13:00:00Z"
    assert trace.statement == (
        f"{FR}, builds read: 503, 505. 2 requirements have no implementation."
    )


def test_unimplemented_is_clean_when_each_requirement_has_a_trace(tmp_path: Path) -> None:
    s = ready(tmp_path)
    traced = [implementation("view-llr-1", "/project/a.cs"), implementation("view-llr-1")]
    store_run(tmp_path / "evidence-store", exports={"implementation": traced})
    collected(tmp_path, s)
    trace = traces.unimplemented(s, tmp_path, FR)
    assert table(trace, "requirements") == [] and not trace.flagged
    assert trace.statement.endswith("0 requirements have no implementation.")


@pytest.mark.parametrize(
    ("report", "word"), [(traces.unimplemented, "implemented"), (traces.test_trace, "verified")]
)
def test_a_release_with_no_loaded_run_lists_nothing_and_says_so(
    tmp_path: Path, report: Any, word: str
) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root, build="501", branch="refs/pull/36/merge")
    collected(tmp_path, s)
    trace = report(s, tmp_path, FR)
    assert trace.tables == [] and trace.flagged
    assert trace.statement == (
        f"No build of {FR} has been loaded, so the report lists nothing."
        f" An unread release is not {'an' if word[0] == 'i' else 'a'} {word} one."
    )


@pytest.mark.parametrize("report", [traces.unimplemented, traces.test_trace])
def test_a_release_report_names_the_load_that_has_not_run(tmp_path: Path, report: Any) -> None:
    s = ready(tmp_path)
    with pytest.raises(moment.NoLoad, match="No collect load has run; run cm pipeline collect"):
        report(s, tmp_path, FR)
    collected(tmp_path, s)
    with pytest.raises(history.NoTag, match="Tag v9 is not in the store"):
        report(s, tmp_path, "v9")


def test_the_test_trace_gives_each_requirement_its_state_and_its_tests(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    collected(tmp_path, s)
    trace = traces.test_trace(s, tmp_path, FR)
    assert [t.name for t in trace.tables] == ["requirements", "tests", "no-requirement", "totals"]
    rows = table(trace, "requirements")
    assert list(rows[0]) == traces.REQUIREMENT_COLUMNS
    assert [(r["Requirement"], r["Type"], r["State"], r["By hand"]) for r in rows] == [
        ("view-hlr-1", "HLR", "unverified", ""),
        ("view-llr-1", "LLR", "verified", ""),
        ("view-llr-1", "LLR", "verified", ""),
        ("view-llr-2", "LLR", "failing", ""),
        ("view-llr-3", "LLR", "unverified", "yes"),
    ]
    assert rows[1] == {
        "Requirement": "view-llr-1",
        "Type": "LLR",
        "State": "verified",
        "By hand": "",
        "Test case": "view-tc-1",
        "Procedure": "view-tp-1",
        "Sub-case": "view-tc-1-sc1",
        "Result": "PASS",
        "Build": "503",
    }
    assert rows[0]["Test case"] == "" and rows[0]["Build"] == ""
    assert table(trace, "tests")[2] == {
        "Test case": "view-tc-2",
        "Procedure": "view-tp-2",
        "Sub-case": "view-tc-2-sc1",
        "Verifies": "view-llr-2",
        "Result": "FAIL",
        "Status": "RUN",
        "Type": "RBUT",
        "Environment": "DTE",
        "Result time": "2026-10-11T11:00:00Z",
        "Build": "503",
    }
    assert table(trace, "no-requirement") == [
        {"Procedure": "Fixture.LooseResult", "Test case": "", "Result": "FAIL", "Build": "503"},
        {"Procedure": "loose-tp-9", "Test case": "", "Result": "PASS", "Build": "503"},
    ]
    assert table(trace, "totals")[0] == {
        "Build": "503",
        "Type": "ALL",
        "Name": "ALL",
        "Tests": 4,
        "Passes": 3,
        "Failures": 1,
        "Disabled": 0,
    }
    assert trace.flagged and trace.statement == (
        f"{FR}, builds read: 503. 1 requirements verified, 1 failing, 2 unverified,"
        " and 2 tests ran with no requirement."
    )


def test_the_latest_builds_link_counts_and_one_test_can_verify_two_requirements(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root)
    later = {
        "verification": [
            verification("view-hlr-1", "view-tc-3", "view-tp-3", "view-tc-3-sc1", "PASS", "HLR"),
            verification("VIEW-LLR-2", "view-tc-2", "view-tp-2", "view-tc-2-sc1", "PASS"),
            verification("view-llr-3", "view-tc-3", "view-tp-3", "view-tc-3-sc1", "PASS"),
        ],
        "test-results-summary": [total("ALL", 5, 5, 0)],
    }
    store_run(root, build="505", exports=later)
    collected(tmp_path, s)
    trace = traces.test_trace(s, tmp_path, FR)
    states = {r["Requirement"]: (r["State"], r["Build"]) for r in table(trace, "requirements")}
    assert states == {
        "view-hlr-1": ("verified", "505"),
        "view-llr-1": ("verified", "503"),
        "view-llr-2": ("verified", "505"),
        "view-llr-3": ("verified", "505"),
    }
    shared = next(t for t in table(trace, "tests") if t["Test case"] == "view-tc-3")
    assert shared["Verifies"] == "view-hlr-1, view-llr-3"
    assert [(t["Build"], t["Name"], t["Tests"]) for t in table(trace, "totals")] == [
        ("505", "ALL", 5),
        ("503", "RBUT_TESTS", 4),
    ]
    assert not trace.flagged and "4 requirements verified, 0 failing, 0 unverified" in (
        trace.statement
    )


def test_a_requirement_only_the_implementation_rows_name_is_unverified(tmp_path: Path) -> None:
    s = ready(tmp_path)
    exports = {
        "verification": EXPORTS["verification"][1:3],
        "implementation": [implementation("view-llr-7")],
    }
    store_run(tmp_path / "evidence-store", exports=exports)
    collected(tmp_path, s)
    trace = traces.test_trace(s, tmp_path, FR)
    assert [(r["Requirement"], r["Type"], r["State"]) for r in table(trace, "requirements")] == [
        ("view-llr-1", "LLR", "verified"),
        ("view-llr-1", "LLR", "verified"),
        ("view-llr-7", "", "unverified"),
    ]
    assert trace.flagged
