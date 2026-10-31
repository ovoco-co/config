from cmkit.pipeline import evidence

IDENTITY = {
    "atc_version": "6.13.0",
    "branch": "refs/heads/DevMaster",
    "build_id": "999",
    "commit_hash": "4b4f1332",
    "pipeline_id": 120,
    "project": "Demo",
    "team": "rf",
    "timestamp": "",
    "included_labels": [],
    "is_protected_branch": True,
}
COVERAGE = {
    **IDENTITY,
    "export_type": "CODE_COVERAGE_SUMMARY",
    "code_coverage_details": {"covered_statements": 40, "total_statements": 50},
    "missing": 0.2,
    "total": 0.8,
}
TRACEABILITY = {
    **IDENTITY,
    "export_type": "TRACEABILITY_SUMMARY",
    "name": "Demo",
    "orphan_count": 3,
    "hlrs": {"total": 12, "that_dont": {"have_test_cases": 2}},
    "estimate_flag": False,
}
VOLATILITY = {
    **IDENTITY,
    "export_type": "CALCULATE_ARTIFACT_VOLATILITY_SUMMARY",
    "requirement_changes": {"added": 1, "removed": 0, "modified": 4},
}


def test_each_numeric_field_of_a_summary_is_a_measure_by_kind_and_path() -> None:
    found = evidence.measures(
        {
            "code-coverage-summary": [COVERAGE],
            "traceability-summary": [TRACEABILITY],
            "test-results-summary": [{**IDENTITY, "test_count": 9}],
        }
    )
    assert found == [
        ("code-coverage-summary", "", "code_coverage_details.covered_statements", 40.0),
        ("code-coverage-summary", "", "code_coverage_details.total_statements", 50.0),
        ("code-coverage-summary", "", "missing", 0.2),
        ("code-coverage-summary", "", "total", 0.8),
        ("traceability-summary", "", "estimate_flag", 0.0),
        ("traceability-summary", "", "hlrs.that_dont.have_test_cases", 2.0),
        ("traceability-summary", "", "hlrs.total", 12.0),
        ("traceability-summary", "", "orphan_count", 3.0),
    ]


def test_a_record_naming_another_part_than_the_project_keeps_it_and_none_reads_none() -> None:
    kind = "calculate-artifact-volatility-summary"
    assert evidence.measures({kind: [VOLATILITY]}) == [
        (kind, "", "requirement_changes.added", 1.0),
        (kind, "", "requirement_changes.modified", 4.0),
        (kind, "", "requirement_changes.removed", 0.0),
    ]
    assert evidence.measures({}) == []


def test_each_gate_of_the_gate_results_is_a_part_with_its_threshold_value_and_verdict() -> None:
    gate = {
        **IDENTITY,
        "atc_version": "6.13.0+local.2",
        "export_type": "QUALITY_GATES",
        "setting": "",
    }
    records = [
        {
            **gate,
            "name": "TESTS_PASSING_PERCENT ALL",
            "gate_type": "TESTS_PASSING_PERCENT",
            "setting": "ALL",
            "threshold": 50.0,
            "measured": 62.5,
            "passed": True,
        },
        {
            **gate,
            "name": "ORPHAN_ARTIFACT_COUNT",
            "gate_type": "ORPHAN_ARTIFACT_COUNT",
            "threshold": 0.0,
            "measured": 3.0,
            "passed": False,
        },
    ]
    assert evidence.measures({"quality-gates": records}) == [
        ("quality-gates", "ORPHAN_ARTIFACT_COUNT", "measured", 3.0),
        ("quality-gates", "ORPHAN_ARTIFACT_COUNT", "passed", 0.0),
        ("quality-gates", "ORPHAN_ARTIFACT_COUNT", "threshold", 0.0),
        ("quality-gates", "TESTS_PASSING_PERCENT ALL", "measured", 62.5),
        ("quality-gates", "TESTS_PASSING_PERCENT ALL", "passed", 1.0),
        ("quality-gates", "TESTS_PASSING_PERCENT ALL", "threshold", 50.0),
    ]
