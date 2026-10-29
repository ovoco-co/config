import json
from pathlib import Path
from typing import Any

import pytest

from cmkit import settings as settings_module
from cmkit.pipeline import atc, evidence
from cmkit.record import store
from tests.unit import atc_store
from tests.unit.atc_store import ATC_SECTION, BUNDLE, FILES, TAGGED, run_folder, store_run
from tests.unit.status_store import WORKSPACE, loaded

SPECIFICATIONS = {"SPEC-110": ["spec110", "s110"], "SPEC-205": ["spec205"], "SPEC-1": ["spec1"]}
FOLDERS = ["/project", "/agent/_work/4/s"]
WHERE = "Example-Project/Example-Project/22/503"


def ready(tmp_path: Path, tags: bool = False) -> settings_module.Settings:
    (tmp_path / "evidence-store").mkdir()
    return loaded(tmp_path, tags=tags, workspace=WORKSPACE + ATC_SECTION)


def read(tmp_path: Path, build: str = "503") -> evidence.Evidence:
    found = evidence.read(run_folder(tmp_path, build), TAGGED, SPECIFICATIONS, FOLDERS)
    assert found is not None
    return found


def test_the_trace_lines_of_the_atc_section_are_read(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + ATC_SECTION)
    s = settings_module.load(tmp_path)
    assert s.atc_requirement_field == "Custom.Requirements"
    assert s.atc_sources_folders == ["/project", "/agent/_work/4/s"]
    assert s.atc_specifications == {"SPEC-110": ["spec110", "s110"], "SPEC-205": ["spec205"]}
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    bare = settings_module.load(tmp_path)
    assert (bare.atc_requirement_field, bare.atc_sources_folders, bare.atc_specifications) == (
        "",
        [],
        {},
    )


@pytest.mark.parametrize(
    ("lines", "named"),
    [
        ('[atc]\nsources_folders = "/project"\n', "atc.sources_folders has to be a list"),
        ('[atc]\nspecifications = "SPEC"\n', "atc.specifications has to be a section"),
        ('[atc.specifications]\n"SPEC-110" = "spec110"\n', "atc.specifications.SPEC-110 has to be"),
        ('[atc.specifications]\n"SPEC-110" = ["<prefix>"]\n', "still has its angle brackets"),
        ("[atc]\nrequirement_field = 7\n", "atc.requirement_field has to be text"),
    ],
)
def test_a_trace_line_in_the_wrong_form_is_refused(tmp_path: Path, lines: str, named: str) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + lines)
    with pytest.raises(settings_module.BadSettingsFile, match=named):
        settings_module.load(tmp_path)


def test_an_export_files_kind_is_the_part_of_its_name_after_the_team() -> None:
    assert evidence.kind(FILES["verification"], "crew") == "verification"
    assert evidence.kind(FILES["design-elements-trace"], "crew") == "design-elements-trace"
    assert evidence.kind(
        "atc/TRACE_METRICS/RBUT/crew-test-results-summary.export.json", "crew"
    ) == ("test-results-summary")
    assert evidence.kind(FILES["authorship-summary"], "crew") == "authorship-summary"
    assert evidence.kind("atc/x/other-design-elements.export.json", "crew") == (
        "other-design-elements"
    )


def test_a_parent_belongs_to_the_specification_with_the_longest_prefix_it_starts_with() -> None:
    of = evidence.specification
    assert of("spec110-3-2-1", SPECIFICATIONS) == "SPEC-110"
    assert of("SPEC110 3.2", SPECIFICATIONS) == "SPEC-110"
    assert of("s110.4", SPECIFICATIONS) == "SPEC-110"
    assert of("spec205", SPECIFICATIONS) == "SPEC-205"
    assert of("spec1-2", SPECIFICATIONS) == "SPEC-1"
    assert of("spec1100-1", SPECIFICATIONS) == ""
    assert of("view-hlr-1", SPECIFICATIONS) == ""
    assert of("spec110-1", {}) == ""


def test_a_source_path_is_kept_below_the_first_sources_folder_it_starts_with() -> None:
    assert evidence.relative("/project/source_code/View.cs", FOLDERS) == (
        "source_code/View.cs",
        True,
    )
    assert evidence.relative("/agent/_work/4/s/src/Home.cs", FOLDERS) == ("src/Home.cs", True)
    assert evidence.relative("C:\\agent\\s\\src\\A.cs", ["C:/agent/s/"]) == ("src/A.cs", True)
    assert evidence.relative("C:\\agent\\s\\src\\A.cs", ["C:\\agent\\s"]) == ("src/A.cs", True)
    assert evidence.relative("C:/agent/s/src/A.cs", ["C:\\agent\\s\\"]) == ("src/A.cs", True)
    assert evidence.relative("C:\\Agent\\s\\A.cs", ["c:/agent/s"]) == ("C:\\Agent\\s\\A.cs", False)
    assert evidence.relative("/projects/View.cs", FOLDERS) == ("/projects/View.cs", False)
    assert evidence.relative("/elsewhere/Other.cs", []) == ("/elsewhere/Other.cs", False)
    assert evidence.relative("src/Already.cs", FOLDERS) == ("src/Already.cs", True)


def test_a_design_record_reads_traced_orphan_unpopulated_or_derived() -> None:
    assert evidence.relation("view-hlr-1", "POPULATED") == "traced"
    assert evidence.relation("gone-hlr-9", "ORPHAN") == "orphan"
    assert evidence.relation("", "UNPOPULATED") == "unpopulated"
    assert evidence.relation("", "POPULATED") == "derived"


def test_a_runs_exports_become_rows_of_each_kind(tmp_path: Path) -> None:
    store_run(tmp_path)
    found = read(tmp_path)
    assert found.written() == {
        "verification links": 8,
        "design links": 4,
        "test result totals": 2,
        "source traces": 3,
        "implementations": 4,
        "authorship": 2,
        "requirement parents": 6,
        "measures": 0,
    }
    assert found.verification[1] == (
        2,
        "view-llr-1",
        "view-tc-1",
        "view-tp-1",
        "view-tc-1-sc1",
        0,
        "PASS",
        "RUN",
        "RBUT",
        "DTE",
        "2026-10-11T11:00:00Z",
        "LLR",
    )
    assert found.verification[4][1:6] == ("view-llr-3", "", "", "", 1)
    assert found.verification[6][3] == "Fixture.LooseResult"
    assert found.design == [
        (1, "view-hlr-1", "view-des-1", "traced"),
        (2, "", "view-des-2", "unpopulated"),
        (3, "", "view-des-3", "derived"),
        (4, "gone-hlr-9", "view-des-4", "orphan"),
    ]
    assert found.totals[0] == ("ALL", "ALL", 4, 3, 1, 0, "0.25")
    assert found.traces == [
        (2, "view-llr-1", "", "source_code/View.cs", "Zoom", 197, 210, "POPULATED", TAGGED),
        (3, "view-llr-2", "", "src/Home.cs", "Home", 20, 22, "POPULATED", TAGGED),
        (6, "view-llr-1", "", "/elsewhere/Other.cs", "Pan", 5, 9, "POPULATED", TAGGED),
    ]
    assert found.implementations == [
        ("view-hlr-1", "unimplemented", ""),
        ("view-llr-1", "implemented", ""),
        ("view-llr-2", "implemented", ""),
        ("view-llr-3", "unimplemented", "Drawn by the platform"),
    ]
    assert found.authorship[0] == (
        1,
        "view-llr-1",
        "REQUIREMENTS",
        "Riley",
        "2026-10-01T09:10:45UTC",
        TAGGED,
    )
    assert found.parents == [
        ("sys-1", "", "SYSTEM", "TEST", ""),
        ("view-hlr-1", "spec110-3-2-1", "HLR", "TEST", "SPEC-110"),
        ("view-hlr-1", "spec205", "HLR", "TEST", "SPEC-205"),
        ("view-llr-1", "view-hlr-1", "LLR", "TEST", ""),
        ("view-llr-2", "S110.4", "LLR", "INSPECTION", "SPEC-110"),
        ("view-llr-3", "", "LLR", "TEST", ""),
    ]


def test_a_runs_evidence_has_the_counts_the_report_gives(tmp_path: Path) -> None:
    store_run(tmp_path)
    found = read(tmp_path)
    assert found.verified == {
        "verified": 3,
        "requirements with no test case": 2,
        "tests with no requirement": 2,
        "records with no requirement and no test": 1,
    }
    assert found.designed == {"traced": 1, "orphan": 1, "unpopulated": 1, "derived": 1}
    assert found.design_only == 1
    assert found.outside == 1
    assert found.not_loaded == ["artifact-graph", "authorship-summary"]
    assert found.not_relative == 1
    assert found.without_field == []


def test_an_export_with_no_row_that_has_a_field_the_kit_reads_is_named(tmp_path: Path) -> None:
    lacking = [{"export_type": "DESIGN_ELEMENTS_TRACE", "design_element_id": "view-des-1"}]
    store_run(tmp_path, exports={"design-elements-trace": lacking})
    found = read(tmp_path)
    assert found.without_field == [
        "design-elements-trace: requirement_id",
        "design-elements-trace: status",
    ]
    assert found.design == [(1, "", "view-des-1", "unpopulated")]


def test_a_run_with_no_bundle_file_has_no_evidence_to_read(tmp_path: Path) -> None:
    store_run(tmp_path, bundle=False)
    assert evidence.read(run_folder(tmp_path, "503"), TAGGED, {}, []) is None


def refusal(tmp_path: Path) -> str:
    with pytest.raises(evidence.Refused) as caught:
        evidence.read(run_folder(tmp_path, "503"), TAGGED, SPECIFICATIONS, FOLDERS)
    return str(caught.value)


def test_a_bundle_of_a_format_version_the_kit_does_not_know_is_refused(tmp_path: Path) -> None:
    store_run(tmp_path, version="2")
    assert refusal(tmp_path) == "bundle format version 2 is not one the kit reads"


def test_a_bundle_that_states_no_format_version_is_refused(tmp_path: Path) -> None:
    store_run(tmp_path, version=None)
    assert refusal(tmp_path) == "bundle format version none is not one the kit reads"


def test_a_bundle_that_names_an_export_file_that_is_absent_is_refused(tmp_path: Path) -> None:
    out = store_run(tmp_path)
    (out / FILES["authorship"]).unlink()
    assert refusal(tmp_path) == f"no export file {FILES['authorship']}"


@pytest.mark.parametrize("body", ['{"records": []}', "[1, 2]", "not json"])
def test_an_export_that_is_not_a_list_of_records_is_refused(tmp_path: Path, body: str) -> None:
    out = store_run(tmp_path)
    (out / FILES["verification"]).write_text(body)
    assert refusal(tmp_path) == f"{FILES['verification']} is not a list of records"


def test_exports_that_disagree_about_their_run_are_refused_with_the_fields(tmp_path: Path) -> None:
    out = store_run(tmp_path)
    path = out / FILES["authorship"]
    records = json.loads(path.read_text())
    records[0].update({"branch": "other", "commit_hash": "f" * 40, "pipeline_id": 23})
    path.write_text(json.dumps(records))
    assert refusal(tmp_path) == "the exports disagree on the branch, the pipeline, the commit"
    records[0].update({"build_id": "9", "project": "p", "team": "t", "atc_version": "7"})
    path.write_text(json.dumps(records))
    assert refusal(tmp_path) == (
        "the exports disagree on the branch, the build, the pipeline, the commit, the project,"
        " the team, the ATC version"
    )


def test_a_bundle_whose_exports_have_no_record_is_refused(tmp_path: Path) -> None:
    store_run(tmp_path, exports={"verification": [], "authorship": []})
    assert refusal(tmp_path) == "no export has a record"


def test_an_implementation_record_that_names_nothing_is_refused(tmp_path: Path) -> None:
    store_run(tmp_path, exports={"implementation": [atc_store.implementation()]})
    assert refusal(tmp_path) == (
        "an implementation record names neither a requirement nor a design element"
    )


def test_a_run_folder_with_two_bundle_files_is_refused(tmp_path: Path) -> None:
    out = store_run(tmp_path)
    (out / "atc" / f"other-{BUNDLE}").write_text("[]")
    assert refusal(tmp_path).startswith("more than one bundle file: ")


@pytest.mark.parametrize("body", ["[]", '{"schema_version": "1"}', "[1]", "not json", "[{}, {}]"])
def test_a_bundle_file_that_is_not_a_list_with_one_record_is_refused(
    tmp_path: Path, body: str
) -> None:
    out = store_run(tmp_path)
    (out / BUNDLE).write_text(body)
    assert refusal(tmp_path) == f"demo/503/exports/{BUNDLE} is not a bundle file"


def test_a_bundle_whose_list_of_exports_is_no_list_is_refused(tmp_path: Path) -> None:
    out = store_run(tmp_path)
    (out / BUNDLE).write_text('[{"schema_version": "1", "export_file_paths": "all"}]')
    assert refusal(tmp_path) == f"demo/503/exports/{BUNDLE} is not a bundle file"


def rows(folder: Path, table: str) -> list[Any]:
    with store.connect(folder) as db:
        return db.execute(f"SELECT * FROM {table} ORDER BY 1, 2").fetchall()


def test_collect_writes_a_runs_evidence_once(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    first = atc.collect(s, tmp_path, "T1", dry_run=False)
    assert (first.new, first.refused, first.without) == (1, [], [])
    assert [e.folder for e in first.evidence] == [WHERE]
    assert first.evidence[0].written["verification links"] == 8 and not first.flagged()
    counts = store.status(tmp_path)
    assert {name: counts[name] for name in counts if name.startswith("atc_")} == {
        "atc_run": 1,
        "atc_evidence": 1,
        "atc_verification": 8,
        "atc_design": 4,
        "atc_test_total": 2,
        "atc_source_trace": 3,
        "atc_implementation": 4,
        "atc_authorship": 2,
        "atc_requirement_parent": 6,
        "atc_measure": 0,
    }
    assert rows(tmp_path, "atc_evidence") == [(WHERE, "T1")]
    assert rows(tmp_path, "atc_design")[0] == (WHERE, 1, "view-hlr-1", "view-des-1", "traced")
    again = atc.collect(s, tmp_path, "T2", dry_run=False)
    assert (again.new, again.already, again.evidence) == (0, 1, [])
    assert store.status(tmp_path) == {**counts, "load_run": counts["load_run"] + 1}


def test_collect_names_a_run_with_no_bundle_file_and_keeps_its_run_record(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store", bundle=False)
    report = atc.collect(s, tmp_path, "T", dry_run=False)
    assert (report.new, report.without, report.evidence) == (1, [WHERE], [])
    assert not report.flagged() and store.status(tmp_path)["atc_evidence"] == 0
    assert atc.collect(s, tmp_path, "T", dry_run=False).without == [WHERE]


def test_collect_loads_the_evidence_of_a_run_whose_record_an_earlier_collect_read(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO atc_run (folder, commit_hash, branch, build_id) VALUES (?,?,?,?)",
            (WHERE, TAGGED, "DevMaster", "503"),
        )
    report = atc.collect(s, tmp_path, "T", dry_run=False)
    assert (report.new, report.already, len(report.evidence)) == (0, 1, 1)
    assert store.status(tmp_path)["atc_verification"] == 8


def test_a_refused_run_writes_no_evidence_and_the_other_runs_load(tmp_path: Path) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root, build="502", version="9")
    store_run(root)
    report = atc.collect(s, tmp_path, "T", dry_run=False)
    bad = WHERE.replace("503", "502")
    assert report.refused == [f"{bad}: bundle format version 9 is not one the kit reads"]
    assert report.new == 2 and [e.folder for e in report.evidence] == [WHERE] and report.flagged()
    assert {r[0] for r in rows(tmp_path, "atc_verification")} == {WHERE}
    assert rows(tmp_path, "atc_evidence") == [(WHERE, "T")]
    assert atc.collect(s, tmp_path, "T", dry_run=False).refused == report.refused


def test_collect_counts_the_rows_whose_commit_the_store_lacks(tmp_path: Path) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root)
    store_run(root, build="504", commit="e" * 40)
    report = atc.collect(s, tmp_path, "T", dry_run=False)
    by = {e.folder[-3:]: e.no_commit for e in report.evidence}
    assert by == {"503": 0, "504": 5}


def test_a_dry_run_of_the_collect_gives_the_counts_and_writes_nothing(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    before = store.status(tmp_path)
    report = atc.collect(s, tmp_path, "T", dry_run=True)
    assert report.evidence[0].written["source traces"] == 3 and report.dry_run
    assert store.status(tmp_path) == before


def test_the_collects_text_gives_each_count_for_a_run(tmp_path: Path) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root)
    store_run(root, build="501", bundle=False)
    store_run(root, build="502", exports={"verification": []})
    text = atc.text(atc.collect(s, tmp_path, "T", dry_run=False))
    assert text.splitlines() == [
        "Collect ATC runs, T",
        "Read: 3",
        "New: 3",
        "Already loaded: 0",
        "Skipped: none",
        "No bundle file: Example-Project/Example-Project/22/501",
        "Refused: Example-Project/Example-Project/22/502: no export has a record",
        f"Evidence of {WHERE}",
        "  Written: verification links 8, design links 4, test result totals 2, source traces 3,"
        " implementations 4, authorship 2, requirement parents 6, measures 0",
        "  Verification: verified 3, requirements with no test case 2,"
        " tests with no requirement 2, records with no requirement and no test 1",
        "  Design: traced 1, orphan 1, unpopulated 1, derived 1",
        "  Implementation records with a design element and no requirement: 1",
        "  Parents that name no listed specification: 1",
        "  Requirements that name no parent: 2",
        "  Export kinds not loaded: artifact-graph, authorship-summary",
        "  Exports with no row that has a field the kit reads: none",
        "  Rows whose commit the store does not have: 0",
        "  Source paths not made relative: 1",
    ]


def test_a_runs_evidence_counts_the_requirements_that_name_no_parent(tmp_path: Path) -> None:
    store_run(tmp_path)
    assert read(tmp_path).no_parent == 2
    store_run(tmp_path, build="504", exports={"requirements": [atc_store.requirement("a", ["b"])]})
    assert read(tmp_path, "504").no_parent == 0


def bare(tmp_path: Path) -> settings_module.Settings:
    """Return the settings of a settings file with the evidence store line and no other."""
    (tmp_path / "evidence-store").mkdir()
    return loaded(tmp_path, workspace=WORKSPACE + '[atc]\nevidence_store = "evidence-store"\n')


def test_a_reload_reads_a_stored_runs_evidence_again_with_the_settings_as_they_stand(
    tmp_path: Path,
) -> None:
    s = bare(tmp_path)
    store_run(tmp_path / "evidence-store")
    first = atc.collect(s, tmp_path, "T1", dry_run=False)
    assert (first.evidence[0].not_relative, first.evidence[0].outside) == (3, 4)
    counts = store.status(tmp_path)
    (tmp_path / "settings.toml").write_text(WORKSPACE + ATC_SECTION)
    s = settings_module.load(tmp_path)
    plain = atc.collect(s, tmp_path, "T2", dry_run=False)
    assert (plain.again, plain.evidence, plain.reload) == (0, [], False)
    again = atc.collect(s, tmp_path, "T3", dry_run=False, reload=True)
    assert (again.new, again.already, again.again, again.reload) == (0, 1, 1, True)
    assert (again.evidence[0].not_relative, again.evidence[0].outside) == (1, 1)
    assert store.status(tmp_path) == {**counts, "load_run": counts["load_run"] + 2}
    assert rows(tmp_path, "atc_evidence") == [(WHERE, "T3")]
    assert [r[4] for r in rows(tmp_path, "atc_source_trace")] == [
        "source_code/View.cs",
        "src/Home.cs",
        "/elsewhere/Other.cs",
    ]


def test_a_dry_run_of_a_reload_gives_the_counts_and_writes_nothing(tmp_path: Path) -> None:
    s = bare(tmp_path)
    store_run(tmp_path / "evidence-store")
    atc.collect(s, tmp_path, "T1", dry_run=False)
    before = store.status(tmp_path), rows(tmp_path, "atc_source_trace")
    (tmp_path / "settings.toml").write_text(WORKSPACE + ATC_SECTION)
    report = atc.collect(settings_module.load(tmp_path), tmp_path, "T2", dry_run=True, reload=True)
    assert (report.again, report.evidence[0].not_relative) == (1, 1)
    assert (store.status(tmp_path), rows(tmp_path, "atc_source_trace")) == before
    assert rows(tmp_path, "atc_evidence") == [(WHERE, "T1")]


def test_a_reload_keeps_the_rows_of_a_run_whose_evidence_it_refuses(tmp_path: Path) -> None:
    s = ready(tmp_path)
    out = store_run(tmp_path / "evidence-store")
    atc.collect(s, tmp_path, "T1", dry_run=False)
    kept = rows(tmp_path, "atc_verification")
    (out / FILES["verification"]).unlink()
    report = atc.collect(s, tmp_path, "T2", dry_run=False, reload=True)
    assert report.refused == [f"{WHERE}: no export file {FILES['verification']}"]
    assert (report.again, report.evidence) == (0, []) and report.flagged()
    assert rows(tmp_path, "atc_verification") == kept
    assert rows(tmp_path, "atc_evidence") == [(WHERE, "T1")]


def test_a_reload_reads_a_run_new_to_the_store_once(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    report = atc.collect(s, tmp_path, "T1", dry_run=False, reload=True)
    assert (report.new, report.again, len(report.evidence)) == (1, 0, 1)
    assert store.status(tmp_path)["atc_verification"] == 8


def test_the_collects_text_counts_the_runs_a_reload_read_again(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    atc.collect(s, tmp_path, "T1", dry_run=False)
    text = atc.text(atc.collect(s, tmp_path, "T2", dry_run=False, reload=True))
    assert text.splitlines()[:6] == [
        "Collect ATC runs, T2",
        "Read: 1",
        "New: 0",
        "Already loaded: 1",
        "Read again: 1",
        "Skipped: none",
    ]
    assert f"Evidence of {WHERE}" in text


def test_the_collects_text_is_as_before_with_no_evidence(tmp_path: Path) -> None:
    s = ready(tmp_path)
    assert atc.text(atc.collect(s, tmp_path, "T", dry_run=True)).splitlines() == [
        "Collect ATC runs, T",
        "Dry run: nothing written",
        "Read: 0",
        "New: 0",
        "Already loaded: 0",
        "Skipped: none",
    ]


def test_a_requirement_with_code_beneath_it_is_implemented_as_atc_counts_it(
    tmp_path: Path,
) -> None:
    make = atc_store.implementation
    records = [
        make("top-1", children=["MID-1", "mid-2"]),
        make("mid-1", children=["low-1"]),
        make("mid-2", children=["low-2"]),
        make("low-1", "/project/a.cs", "A", (1, 2)),
        make("low-2"),
        make("loop-1", children=["loop-2"]),
        make("loop-2", children=["loop-1"]),
        make("gone-9", "/project/b.cs", "B", (3, 4), status="ORPHAN"),
    ]
    store_run(tmp_path, exports={"implementation": records})
    found = read(tmp_path)
    assert found.implementations == [
        ("top-1", "implemented", ""),
        ("mid-1", "implemented", ""),
        ("mid-2", "unimplemented", ""),
        ("low-1", "implemented", ""),
        ("low-2", "unimplemented", ""),
        ("loop-1", "unimplemented", ""),
        ("loop-2", "unimplemented", ""),
    ]
    assert [(row[1], row[7]) for row in found.traces] == [
        ("low-1", "POPULATED"),
        ("gone-9", "ORPHAN"),
    ]


def test_a_test_case_that_names_a_requirement_atc_did_not_find_names_none(tmp_path: Path) -> None:
    records = [
        atc_store.verification("gone-9", "view-tc-9", "view-tp-9", "s1", found=False),
        atc_store.verification("view-llr-1", "view-tc-1", "view-tp-1", "s1", "PASS"),
    ]
    store_run(tmp_path, exports={"verification": records})
    found = read(tmp_path)
    assert [row[1:3] for row in found.verification] == [
        ("", "view-tc-9"),
        ("view-llr-1", "view-tc-1"),
    ]
    assert found.verified["verified"] == 1 and found.verified["tests with no requirement"] == 1
