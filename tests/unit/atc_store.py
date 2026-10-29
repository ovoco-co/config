"""A stored ATC run in the form of the real files, for the evidence and trace tests."""

import json
from pathlib import Path
from typing import Any

TAGGED = "6bc31dc50936ecd629d93dbb7c12f95e36e46f80"
EARLIER = "3d27766f8846120a03a9ce46436221b5a494bec5"
BUNDLE = "crew-warehouse-export-bundle.export.json"
FILES = {
    "verification": "atc/TRACE_METRICS/crew-verification.ver.tm.export.json",
    "design-elements-trace": "atc/TRACE_METRICS/crew-design-elements-trace.sdd.tm.export.json",
    "test-results-summary": "atc/TRACE_METRICS/crew-test-results-summary.export.json",
    "implementation": "atc/TRACE_METRICS/crew-implementation.imp.tm.export.json",
    "authorship": "atc/AUTHORSHIP/crew-authorship.export.json",
    "requirements": "atc/TRACE_METRICS/crew-requirements.export.json",
    "artifact-graph": "atc/TRACE_METRICS/crew-artifact-graph.graph.tm.export.json",
    "authorship-summary": "atc/AUTHORSHIP/crew-authorship-summary.export.json",
}
ATC_SECTION = (
    '[atc]\nevidence_store = "evidence-store"\nrequirement_field = "Custom.Requirements"\n'
    'sources_folders = ["/project", "/agent/_work/4/s"]\n'
    '[atc.specifications]\n"SPEC-110" = ["spec110", "s110"]\n"SPEC-205" = ["spec205"]\n'
)


def verification(
    requirement: str = "",
    test_case: str = "",
    procedure: str = "",
    sub_case: str = "",
    result: str = "UNSPECIFIED",
    level: str = "LLR",
    by_hand: bool = False,
    design_element: str = "",
    name: str = "",
    found: bool = True,
) -> dict[str, Any]:
    """Return one record of the verification export; found is whether ATC has the requirement."""
    ran = result != "UNSPECIFIED"
    return {
        "export_type": "VERIFICATION",
        "flags": {"has_requirement": bool(requirement) and found, "has_test_case": bool(test_case)},
        "requirement_id": requirement,
        "requirement_type": level if requirement else "UNSPECIFIED",
        "design_element_id": design_element,
        "test_case_id": test_case,
        "test_procedure_id": procedure,
        "sub_case_id": sub_case,
        "manual_verification": {"verification_id": "VER-1", "pass_fail": "PASS"}
        if by_hand
        else None,
        "test_result": {
            "class_name": "Fixture" if name else "",
            "name": name,
            "result": result,
            "status": "RUN" if ran else "UNSPECIFIED",
            "test_type": "RBUT" if procedure or name else "UNSPECIFIED",
            "environment": "DTE" if ran else "",
            "time": "0.002s" if ran else "",
            "timestamp": "2026-10-11T11:00:00Z" if ran else "",
            "failures": [],
        },
    }


def design(requirement: str, element: str, status: str = "POPULATED") -> dict[str, Any]:
    """Return one record of the design elements trace export."""
    return {
        "export_type": "DESIGN_ELEMENTS_TRACE",
        "requirement_id": requirement,
        "design_element_id": element,
        "status": status,
        "source_path": "/project/design_elements/view.sdd.md",
    }


def total(name: str, tests: int, passes: int, failures: int) -> dict[str, Any]:
    """Return one record of a test results summary export."""
    return {
        "export_type": "TEST_RESULTS_SUMMARY",
        "test_type": name.removesuffix("_TESTS"),
        "name": name,
        "test_count": tests,
        "passes": passes,
        "failures": failures,
        "disabled": 0,
        "test_time_elapsed_sec": 0.25,
    }


def implementation(
    requirement: str = "",
    path: str = "",
    function: str = "",
    lines: tuple[int, int] = (0, 0),
    element: str = "",
    reason: str = "",
    status: str = "",
    children: list[str] | None = None,
) -> dict[str, Any]:
    """Return one record of the implementation export."""
    return {
        "export_type": "IMPLEMENTATION",
        "requirement_id": requirement,
        "design_element_id": element,
        "child_requirement_ids": children or [],
        "source_path": path,
        "implementation_path": path,
        "implementation_file": path.rsplit("/", 1)[-1],
        "source_function": function,
        "source_start_line": lines[0],
        "implementation_start_line": lines[0],
        "implementation_stop_line": lines[1],
        "missing_function_justification": reason,
        "status": status or ("POPULATED" if path else "UNPOPULATED"),
    }


def authorship(artifact: str, kind: str, author: str) -> dict[str, Any]:
    """Return one record of the authorship export."""
    return {
        "export_type": "AUTHORSHIP",
        "artifact_id": artifact,
        "artifact_type": kind,
        "author_name": author,
        "author_email": "someone@example.test",
        "commit_timestamp": "2026-10-01T09:10:45UTC",
    }


def requirement(
    name: str, parents: list[str] | None = None, level: str = "LLR", method: str = "TEST"
) -> dict[str, Any]:
    """Return one record of the requirements export."""
    return {
        "export_type": "REQUIREMENT",
        "requirement_id": name,
        "requirement_type": level,
        "parent_requirement_ids": parents or [],
        "verification_method": method,
    }


EXPORTS: dict[str, list[dict[str, Any]]] = {
    "verification": [
        verification("view-hlr-1", level="HLR"),
        verification("view-llr-1", "view-tc-1", "view-tp-1", "view-tc-1-sc1", "PASS"),
        verification("view-llr-1", "view-tc-1", "view-tp-1", "view-tc-1-sc2", "PASS"),
        verification("view-llr-2", "view-tc-2", "view-tp-2", "view-tc-2-sc1", "FAIL"),
        verification("view-llr-3", by_hand=True),
        verification(procedure="loose-tp-9", result="PASS"),
        verification(name="LooseResult", result="FAIL"),
        verification(design_element="view-des-1"),
    ],
    "design-elements-trace": [
        design("view-hlr-1", "view-des-1"),
        design("", "view-des-2", "UNPOPULATED"),
        design("", "view-des-3"),
        design("gone-hlr-9", "view-des-4", "ORPHAN"),
    ],
    "test-results-summary": [total("ALL", 4, 3, 1), total("RBUT_TESTS", 4, 3, 1)],
    "implementation": [
        implementation("view-hlr-1"),
        implementation("view-llr-1", "/project/source_code/View.cs", "Zoom", (197, 210)),
        implementation("view-llr-2", "/agent/_work/4/s/src/Home.cs", "Home", (20, 22)),
        implementation("view-llr-2"),
        implementation("view-llr-3", reason="Drawn by the platform"),
        implementation("view-llr-1", "/elsewhere/Other.cs", "Pan", (5, 9)),
        implementation(element="view-des-1"),
    ],
    "authorship": [
        authorship("view-llr-1", "REQUIREMENTS", "Riley"),
        authorship("view-tc-1", "TEST_CASES", "Fen"),
    ],
    "requirements": [
        requirement("sys-1", level="SYSTEM"),
        requirement("view-hlr-1", ["spec110-3-2-1", "spec205"], "HLR"),
        requirement("view-llr-1", ["view-hlr-1"]),
        requirement("view-llr-2", ["S110.4"], method="INSPECTION"),
        requirement("view-llr-3"),
    ],
    "artifact-graph": [{"export_type": "ARTIFACT_GRAPH", "nodes": []}],
    "authorship-summary": [],
}


def facts(build: str, branch: str, commit: str) -> dict[str, Any]:
    """Return the facts each export record states about its run."""
    return {
        "atc_version": "6.13.0",
        "branch": branch,
        "build_id": build,
        "commit_hash": commit,
        "included_labels": [],
        "is_protected_branch": True,
        "pipeline_id": 22,
        "project": "demo",
        "team": "crew",
        "timestamp": "",
    }


def run_folder(root: Path, build: str, repository: str = "Example-Project") -> Path:
    """Return the folder of a run under the evidence store."""
    return root / repository / "Example-Project" / "22" / build


def store_run(
    root: Path,
    build: str = "503",
    branch: str = "DevMaster",
    commit: str = TAGGED,
    exports: dict[str, list[dict[str, Any]]] | None = None,
    bundle: bool = True,
    stored_at: str = "",
    version: Any = "1",
    repository: str = "Example-Project",
) -> Path:
    """Write a run record, and with it a bundle file and its exports; return the exports folder."""
    folder = run_folder(root, build, repository)
    out = folder / "demo" / build / "exports"
    out.mkdir(parents=True)
    body = {
        "record_version": 2,
        "stored_at": stored_at or f"2026-10-11T12:00:{int(build) % 60:02d}Z",
        "run": {
            "team_project": "Example-Project",
            "definition_id": 22,
            "build_id": build,
            "job_attempt": 1,
            "source_repository": repository,
            "branch": branch,
            "commit_hash": commit,
            "job_status": "Succeeded",
            "atc_version": "6.13.0",
        },
        "evidence": {"file_count": 0, "byte_count": 0, "files": []},
    }
    (folder / "run.json").write_text(json.dumps(body))
    if not bundle:
        return out
    stated = facts(build, branch, commit)
    chosen = EXPORTS if exports is None else exports
    for kind, records in chosen.items():
        path = out / FILES[kind]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps([{**stated, **record} for record in records]))
    listed = sorted(FILES[kind] for kind in chosen)
    record = {
        **stated,
        "export_type": "WAREHOUSE_EXPORT_BUNDLE",
        "schema_version": version,
        "run_id": f"demo/22/{build}",
        "export_file_paths": listed,
        "record_counts": {FILES[kind]: len(records) for kind, records in chosen.items()},
        "identity_disagreements": [],
        "unreadable_exports": [],
    }
    (out / BUNDLE).write_text(json.dumps([record]))
    return out
