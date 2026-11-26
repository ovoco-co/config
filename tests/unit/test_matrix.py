from pathlib import Path
from typing import Any

import pytest

from cmkit import settings as settings_module
from cmkit.api import moment
from cmkit.atc import atc
from cmkit.record import load_work_items
from cmkit.release import history
from cmkit.status import matrix, traces
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.atc_store import ATC_SECTION, EARLIER, design, requirement, store_run, verification
from tests.unit.status_store import ER, FR, WORKSPACE, loaded

NAMED = {217: "view-llr-1; VIEW-LLR-2", 221: "view-hlr-1, view-llr-1"}
CATEGORY = '[intake]\ncategory_field = "Change Type"\n'


def ready(tmp_path: Path, named: dict[int, str] | None = None) -> settings_module.Settings:
    (tmp_path / "evidence-store").mkdir()
    s = loaded(tmp_path, tags=True, workspace=WORKSPACE + ATC_SECTION + CATEGORY)
    reader = FakeReader()
    for item in reader.items:
        if int(item["id"]) in (NAMED if named is None else named):
            item["fields"]["Custom.Requirements"] = (NAMED if named is None else named)[item["id"]]
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO change_request (number, title, type, feature_id, fields)"
            " VALUES (?,?,?,?,?)",
            ("CR-7", "Zoom", "Change Request", 217, '{"Change Type": "ER", "Priority": "2"}'),
        )
    return s


def collected(tmp_path: Path, s: settings_module.Settings) -> None:
    atc.collect(s, tmp_path, "2026-10-11T13:00:00Z", dry_run=False)


def table(trace: traces.Trace, name: str) -> list[dict[str, Any]]:
    return next(t.rows for t in trace.tables if t.name == name)


def test_the_requirements_trace_has_a_row_for_each_change_and_requirement(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    collected(tmp_path, s)
    trace = matrix.requirements_trace(s, tmp_path, FR)
    assert [t.name for t in trace.tables] == ["trace"]
    assert trace.tables[0].columns == matrix.TRACE_COLUMNS
    commits = "1e86c051, 2e3a528b, 5efa8722, 8657b71b"
    assert table(trace, "trace") == [
        {
            "Change": 217,
            "Work items": "217, 221",
            "Requirement": "view-llr-1",
            "Design elements": "",
            "Pull requests": "34, 36",
            "Commits": commits,
        },
        {
            "Change": 217,
            "Work items": "217, 221",
            "Requirement": "view-llr-2",
            "Design elements": "",
            "Pull requests": "34, 36",
            "Commits": commits,
        },
        {
            "Change": 217,
            "Work items": "217, 221",
            "Requirement": "view-hlr-1",
            "Design elements": "view-des-1",
            "Pull requests": "34, 36",
            "Commits": commits,
        },
        {
            "Change": 218,
            "Work items": "218",
            "Requirement": "",
            "Design elements": "",
            "Pull requests": "43",
            "Commits": "16861101, 252eb124",
        },
    ]
    assert not trace.flagged and trace.statement == (
        f"{FR} since {ER}: 2 changes, 1 naming a requirement, 1 reaching a design element."
    )


def test_the_requirements_trace_shows_the_design_elements_of_the_latest_run(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root)
    later = {"design-elements-trace": [design("View-HLR-1", "view-des-7"), design("x", "y")]}
    store_run(root, build="507", branch="refs/pull/36/merge", commit=EARLIER, exports=later)
    store_run(
        root,
        build="508",
        commit=EARLIER,
        exports={"design-elements-trace": []} | {"requirements": [requirement("view-hlr-1")]},
    )
    collected(tmp_path, s)
    rows = table(matrix.requirements_trace(s, tmp_path, FR), "trace")
    assert rows[2]["Design elements"] == "view-des-7"


def test_a_requirement_reads_as_atc_spells_it_and_as_the_work_item_does_where_atc_has_none(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path, named={217: "VIEW-HLR-1; View-Llr-3; GONE-LLR-9; Gone-Hlr-9"})
    root = tmp_path / "evidence-store"
    store_run(root)
    later = {"requirements": [requirement("View-HLR-1", level="HLR")]}
    store_run(root, build="509", exports=later)
    collected(tmp_path, s)
    spelled = ["View-HLR-1", "view-llr-3", "GONE-LLR-9", "Gone-Hlr-9"]
    trace = table(matrix.requirements_trace(s, tmp_path, FR), "trace")
    assert [r["Requirement"] for r in trace][:4] == spelled
    found = matrix.matrix(s, tmp_path, FR)
    assert table(found, "matrix")[0]["Requirement trace"] == "; ".join(spelled)
    assert [r["Requirement"] for r in table(found, "unverified")] == spelled


def test_the_requirements_trace_names_each_part_with_no_rows(tmp_path: Path) -> None:
    s = ready(tmp_path, named={})
    collected(tmp_path, s)
    trace = matrix.requirements_trace(s, tmp_path, FR)
    assert [r["Requirement"] for r in table(trace, "trace")] == ["", ""]
    assert trace.statement == (
        f"{FR} since {ER}: 2 changes, 0 naming a requirement, 0 reaching a design element."
        " Parts of the trace with no rows for the release: requirements named on a work item,"
        " design traces."
    )
    assert not trace.flagged


def test_the_requirements_trace_of_a_release_that_installs_no_change_says_so(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    collected(tmp_path, s)
    trace = matrix.requirements_trace(s, tmp_path, "scratch")
    assert table(trace, "trace") == [] and trace.flagged
    assert trace.statement == (
        "scratch installs no change, so no change can be traced."
        " Parts of the trace with no rows for the release: changes,"
        " requirements named on a work item, design traces."
    )


def test_the_requirements_trace_says_when_the_settings_file_names_no_requirement_field(
    tmp_path: Path,
) -> None:
    ready(tmp_path)
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '[atc]\nevidence_store = "evidence-store"\n'
    )
    s = settings_module.load(tmp_path)
    collected(tmp_path, s)
    trace = matrix.requirements_trace(s, tmp_path, FR)
    assert [r["Requirement"] for r in table(trace, "trace")] == ["", ""]
    assert trace.statement.endswith(" The settings file names no atc.requirement_field.")


@pytest.mark.parametrize("report", [matrix.requirements_trace, matrix.matrix])
def test_a_change_report_names_the_load_or_the_tag_it_lacks(tmp_path: Path, report: Any) -> None:
    s = ready(tmp_path)
    with pytest.raises(moment.NoLoad, match="No collect load has run; run cm pipeline collect"):
        report(s, tmp_path, FR)
    collected(tmp_path, s)
    with pytest.raises(history.NoTag, match="Tag v9 is not in the store"):
        report(s, tmp_path, "v9")


def test_the_matrix_has_the_eleven_columns_for_each_change(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    collected(tmp_path, s)
    trace = matrix.matrix(s, tmp_path, FR)
    assert [t.name for t in trace.tables] == ["matrix", "unverified", "untraced", "unassigned"]
    rows = table(trace, "matrix")
    assert (
        list(rows[0])
        == matrix.MATRIX_COLUMNS
        == [
            "Change request",
            "Category",
            "Change",
            "Title",
            "Specification trace",
            "Requirement trace",
            "Requirements paper",
            "Design paper",
            "Code and unit test",
            "Test plan traces",
            "Verification method",
        ]
    )
    assert rows[0] == {
        "Change request": "CR-7",
        "Category": "ER",
        "Change": 217,
        "Title": rows[0]["Title"],
        "Specification trace": "SPEC-110 S110.4; SPEC-110 spec110-3-2-1; SPEC-205 spec205",
        "Requirement trace": "view-llr-1; view-llr-2; view-hlr-1",
        "Requirements paper": 217,
        "Design paper": "view-des-1",
        "Code and unit test": "217, pull request 34, 36",
        "Test plan traces": (
            "view-tc-1 view-tp-1 view-tc-1-sc1 PASS; view-tc-1 view-tp-1 view-tc-1-sc2 PASS;"
            " view-tc-2 view-tp-2 view-tc-2-sc1 FAIL"
        ),
        "Verification method": "TEST; INSPECTION",
    }
    assert rows[0]["Title"] and rows[1]["Change"] == 218
    assert (rows[1]["Change request"], rows[1]["Design paper"], rows[1]["Requirement trace"]) == (
        "",
        "none",
        "",
    )
    assert table(trace, "unverified") == [{"Requirement": "view-hlr-1", "Change": 217}]
    assert table(trace, "untraced") == [{"Change": 218}]
    assert table(trace, "unassigned") == []
    assert trace.flagged and trace.statement == (
        f"{FR} since {ER}: 2 changes. 1 requirements with no test case,"
        " 1 changes that name no requirement, 0 changes with no completed pull request."
    )


def test_the_matrix_reads_the_latest_run_that_has_rows_for_a_requirement(tmp_path: Path) -> None:
    s = ready(tmp_path, named={217: "view-hlr-1", 218: "view-llr-2"})
    root = tmp_path / "evidence-store"
    store_run(root)
    later = {
        "verification": [verification("view-hlr-1", "view-tc-8", "view-tp-8", "s1", "PASS")],
        "requirements": [requirement("view-hlr-1", ["spec205-7"], "HLR", "ANALYSIS")],
    }
    store_run(root, build="509", exports=later)
    collected(tmp_path, s)
    trace = matrix.matrix(s, tmp_path, FR)
    first, second = table(trace, "matrix")
    assert first["Specification trace"] == "SPEC-205 spec205-7"
    assert first["Test plan traces"] == "view-tc-8 view-tp-8 s1 PASS"
    assert first["Verification method"] == "ANALYSIS"
    assert second["Test plan traces"] == "view-tc-2 view-tp-2 view-tc-2-sc1 FAIL"
    assert [t.rows for t in trace.tables[1:]] == [[], [], []] and not trace.flagged


def test_a_change_with_no_completed_pull_request_is_listed_as_unassigned() -> None:
    change = matrix.Change(301, "Loose", requirements=["view-llr-1"])
    rows, lists = matrix.rows([change], {}, {}, {})
    assert rows[0]["Code and unit test"] == "" and rows[0]["Design paper"] == "none"
    assert lists == {
        "unverified": [{"Requirement": "view-llr-1", "Change": 301}],
        "untraced": [],
        "unassigned": [{"Change": 301}],
    }


def test_the_matrix_has_no_category_without_the_line_that_names_its_field(tmp_path: Path) -> None:
    ready(tmp_path)
    (tmp_path / "settings.toml").write_text(WORKSPACE + ATC_SECTION)
    s = settings_module.load(tmp_path)
    assert s.category_field == ""
    collected(tmp_path, s)
    first = table(matrix.matrix(s, tmp_path, FR), "matrix")[0]
    assert (first["Change request"], first["Category"]) == ("CR-7", "")


def test_a_change_requests_category_is_the_mapped_field_the_settings_file_names() -> None:
    assert matrix.category('{"Change Type": "ER"}', "Change Type") == "ER"
    assert matrix.category('{"Change Type": "ER"}', "") == ""
    assert matrix.category('{"Other": "x"}', "Change Type") == ""
    assert matrix.category("", "Change Type") == "" and matrix.category("[1]", "Change Type") == ""
    assert matrix.category("not json", "Change Type") == ""


def test_the_category_column_shows_the_recorded_category_and_the_cr_type_where_there_is_none(
    tmp_path: Path,
) -> None:
    ready(tmp_path)
    (tmp_path / "settings.toml").write_text(WORKSPACE + ATC_SECTION + CATEGORY)
    s = settings_module.load(tmp_path)
    collected(tmp_path, s)
    with store.connect(tmp_path) as db:
        db.execute(
            'UPDATE change_request SET fields = \'{"Change Type": "DR Preventative"}\''
            " WHERE number = 'CR-7'"
        )
        db.commit()
    assert table(matrix.matrix(s, tmp_path, FR), "matrix")[0]["Category"] == "DR Preventative"
    with store.connect(tmp_path) as db:
        db.execute("UPDATE change_request SET category = 'DR' WHERE number = 'CR-7'")
        db.commit()
    assert table(matrix.matrix(s, tmp_path, FR), "matrix")[0]["Category"] == "DR"
