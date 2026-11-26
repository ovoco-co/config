from pathlib import Path
from typing import Any

import pytest

from cmkit import settings as settings_module
from cmkit.api import moment
from cmkit.atc import atc
from cmkit.release import history
from cmkit.status import parents, traces
from tests.unit.atc_store import (
    ATC_SECTION,
    EARLIER,
    requirement,
    store_run,
    verification,
)
from tests.unit.status_store import ER, FR, WORKSPACE, loaded


def ready(tmp_path: Path, section: str = ATC_SECTION) -> settings_module.Settings:
    (tmp_path / "evidence-store").mkdir()
    return loaded(tmp_path, workspace=WORKSPACE + section)


def collected(tmp_path: Path, s: settings_module.Settings) -> None:
    atc.collect(s, tmp_path, "2026-10-11T13:00:00Z", dry_run=False)


def table(trace: traces.Trace, name: str) -> list[dict[str, Any]]:
    return next(t.rows for t in trace.tables if t.name == name)


def test_the_paragraph_is_the_parent_without_its_prefix_and_one_dividing_character() -> None:
    assert parents.paragraph("spec110-3-2-1", ["spec110", "s110"]) == "3-2-1"
    assert parents.paragraph("S110.4", ["spec110", "s110"]) == "4"
    assert parents.paragraph("SPEC110 3.2", ["spec110"]) == "3.2"
    assert parents.paragraph("spec110", ["spec110"]) == ""
    assert parents.paragraph("spec110-", ["spec110"]) == ""


def test_parents_puts_each_requirement_on_its_specifications_table(tmp_path: Path) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root)
    older = {"requirements": [requirement("old-llr-1", ["spec205-9"])]}
    store_run(root, build="502", commit=EARLIER, exports=older)
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path)
    assert [(t.name, t.title) for t in trace.tables] == [
        ("SPEC-110", "SPEC-110"),
        ("SPEC-205", "SPEC-205"),
        ("lacking", "Requirements Lacking A Parent Paragraph"),
        ("no-specification", "Parents That Name No Listed Specification"),
    ]
    assert trace.tables[0].columns == ["Requirement", "Paragraph", "Parent", "Verification method"]
    assert table(trace, "SPEC-110") == [
        {
            "Requirement": "view-hlr-1",
            "Paragraph": "3-2-1",
            "Parent": "spec110-3-2-1",
            "Verification method": "TEST",
        },
        {
            "Requirement": "view-llr-2",
            "Paragraph": "4",
            "Parent": "S110.4",
            "Verification method": "INSPECTION",
        },
    ]
    assert table(trace, "SPEC-205") == []
    assert table(trace, "lacking") == [
        {"Requirement": "view-hlr-1", "Reason": "names SPEC-205 and no paragraph"},
        {"Requirement": "view-llr-3", "Reason": "states no parent"},
    ]
    assert trace.flagged and trace.as_of == "2026-10-11T13:00:00Z"
    assert trace.statement == (
        "Run of build 503 of Example-Project on DevMaster, stored 2026-10-11T12:00:23Z:"
        " 2 requirements with a parent paragraph, 2 lacking one."
    )


def test_parents_is_clean_when_each_requirement_names_a_paragraph(tmp_path: Path) -> None:
    s = ready(tmp_path)
    exports = {
        "requirements": [
            requirement("sys-1", level="SYSTEM"),
            requirement("view-hlr-1", ["spec205-2"]),
            requirement("view-llr-1", ["view-hlr-1"]),
        ]
    }
    store_run(tmp_path / "evidence-store", branch="refs/heads/release/2", exports=exports)
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path)
    assert table(trace, "SPEC-205")[0]["Paragraph"] == "2" and table(trace, "lacking") == []
    assert not trace.flagged and "of Example-Project on release/2" in trace.statement


def test_parents_reads_the_latest_build_of_a_branch_of_the_settings_files_repository(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    late = "2026-10-12T09:00:00Z"
    one = {"requirements": [requirement("view-hlr-1", ["spec205-2"])]}
    other = {"requirements": [requirement("other-llr-1")]}
    store_run(root, build="502", commit=EARLIER, stored_at=late)
    store_run(root, build="504", exports=one, repository="example-project")
    store_run(root, build="505", branch="refs/pull/36/merge", exports=other, stored_at=late)
    store_run(root, build="506", exports=other, stored_at=late, repository="Other-Repository")
    store_run(root, build="507", bundle=False, stored_at=late)
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path)
    assert trace.statement == (
        "Run of build 504 of example-project on DevMaster, stored 2026-10-11T12:00:24Z:"
        " 1 requirements with a parent paragraph, 0 lacking one."
    )
    assert [row["Requirement"] for row in table(trace, "SPEC-205")] == ["view-hlr-1"]
    assert not trace.flagged


def test_parents_says_when_the_latest_build_has_no_requirements(tmp_path: Path) -> None:
    s = ready(tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root)
    store_run(root, build="504", exports={"verification": [verification("view-hlr-1", "tc-1")]})
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path)
    assert trace.tables == [] and trace.flagged
    assert trace.statement == (
        "Run of build 504 of Example-Project on DevMaster, stored 2026-10-11T12:00:24Z,"
        " has no requirements, so the report lists nothing."
    )


def test_parents_with_no_specification_in_the_settings_file_lists_those_with_no_parent(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path, '[atc]\nevidence_store = "evidence-store"\n')
    store_run(tmp_path / "evidence-store")
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path)
    assert [t.name for t in trace.tables] == ["lacking", "no-specification"]
    assert table(trace, "lacking") == [{"Requirement": "view-llr-3", "Reason": "states no parent"}]


def test_parents_says_when_no_build_of_the_repositorys_branches_is_loaded(tmp_path: Path) -> None:
    s = ready(tmp_path)
    with pytest.raises(moment.NoLoad, match="No collect load has run; run cm pipeline collect"):
        parents.parents(s, tmp_path)
    root = tmp_path / "evidence-store"
    store_run(root, bundle=False)
    store_run(root, build="505", branch="refs/pull/36/merge")
    store_run(root, build="506", repository="Other-Repository")
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path)
    assert trace.tables == [] and trace.flagged
    assert trace.statement == (
        "No build of a branch of Example-Project has been loaded, so the report lists nothing."
    )


def test_parents_lists_the_parents_that_name_no_listed_specification(tmp_path: Path) -> None:
    s = ready(tmp_path)
    exports = {
        "requirements": [
            requirement("view-hlr-1", ["spec205-2", "SRS-4.1"]),
            requirement("view-llr-1", ["VIEW-HLR-1"]),
            requirement("view-llr-2", ["gone-hlr-9"]),
        ]
    }
    store_run(tmp_path / "evidence-store", exports=exports)
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path)
    assert [(t.name, t.title) for t in trace.tables][-1] == (
        "no-specification",
        "Parents That Name No Listed Specification",
    )
    assert trace.tables[-1].columns == ["Requirement", "Parent", "Parent is a requirement"]
    assert table(trace, "no-specification") == [
        {"Requirement": "view-hlr-1", "Parent": "SRS-4.1", "Parent is a requirement": ""},
        {"Requirement": "view-llr-1", "Parent": "VIEW-HLR-1", "Parent is a requirement": "yes"},
        {"Requirement": "view-llr-2", "Parent": "gone-hlr-9", "Parent is a requirement": ""},
    ]
    assert table(trace, "lacking") == [] and not trace.flagged


def test_parents_of_a_release_reads_the_latest_run_of_the_commit_its_tag_marks(
    tmp_path: Path,
) -> None:
    (tmp_path / "evidence-store").mkdir()
    s = loaded(tmp_path, tags=True, workspace=WORKSPACE + ATC_SECTION)
    root = tmp_path / "evidence-store"
    old = {"requirements": [requirement("old-llr-1", ["spec205-9"])]}
    first = {"requirements": [requirement("first-llr-1", ["spec205-1"])]}
    later = {"requirements": [requirement("later-llr-1", ["spec205-7"])]}
    store_run(root, build="98", exports=first)
    store_run(root)
    store_run(root, build="501", branch="refs/pull/36/merge", exports=later)
    store_run(root, build="502", commit=EARLIER, exports=old)
    store_run(root, build="509", commit="f" * 40, exports=later)
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path, FR)
    assert trace.statement == (
        f"{FR}, run of build 503 of Example-Project on DevMaster, stored 2026-10-11T12:00:23Z:"
        " 2 requirements with a parent paragraph, 2 lacking one."
    )
    assert trace.load == "tags and collect loads" and trace.flagged
    assert [row["Requirement"] for row in table(trace, "SPEC-110")] == ["view-hlr-1", "view-llr-2"]
    earlier = parents.parents(s, tmp_path, ER)
    assert [row["Requirement"] for row in table(earlier, "SPEC-205")] == ["old-llr-1"]
    assert earlier.statement.startswith(f"{ER}, run of build 502 of ") and not earlier.flagged
    assert "Run of build 509 of" in parents.parents(s, tmp_path).statement


def test_parents_of_a_release_says_when_no_build_of_it_is_loaded(tmp_path: Path) -> None:
    (tmp_path / "evidence-store").mkdir()
    s = loaded(tmp_path, tags=True, workspace=WORKSPACE + ATC_SECTION)
    store_run(tmp_path / "evidence-store")
    collected(tmp_path, s)
    trace = parents.parents(s, tmp_path, ER)
    assert trace.tables == [] and trace.flagged
    assert trace.statement == f"No build of {ER} has been loaded, so the report lists nothing."
    with pytest.raises(history.NoTag, match="Tag v9 is not in the store"):
        parents.parents(s, tmp_path, "v9")


def test_parents_reads_a_run_of_a_repository_named_with_a_capital_beyond_a_to_z(
    tmp_path: Path,
) -> None:
    s = loaded(
        tmp_path,
        workspace=WORKSPACE.replace('repository = "Example-Project"', 'repository = "Ärger"')
        + ATC_SECTION,
    )
    root = tmp_path / "evidence-store"
    one = {"requirements": [requirement("view-hlr-1", ["spec205-2"])]}
    store_run(root, build="504", exports=one, repository="Ärger")
    collected(tmp_path, s)
    assert parents.parents(s, tmp_path).statement.startswith("Run of build 504 of Ärger on ")
