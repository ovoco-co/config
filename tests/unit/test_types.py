import json

from cmkit.record import types


def test_three_types_each_field_typed_and_described_each_type_naming_its_loader() -> None:
    names = [t.name for t in types.RECORD_TYPES]
    assert names == [
        "work_item",
        "work_item_state",
        "change_request",
        "commit",
        "managed_repository",
        "pull_request",
        "pull_request_work_item",
        "pull_request_vote",
        "pull_request_commit",
        "gate_run",
        "tag",
        "tag_commit",
        "release_audit",
        "site_expected",
        "install",
        "document_revision",
        "document_review",
        "submission",
        "contract_deliverable",
        "transfer",
        "transfer_item",
        "commit_file",
        "commit_scan",
        "component_map",
        "interface",
        "excerpt_mark",
        "excerpt",
        "work_item_field",
        "service",
        "finding",
        "receipt",
        "receipt_item",
        "release_media",
        "release_scan",
        "release_decision",
        "design_object",
        "design_finding",
        "control_change",
        "control_commit",
        "converted_commit",
        "commit_acceptance",
        "closed_release",
        "closed_commit",
        "commit_flag",
        "gate_step",
        "acceptance",
        "atc_run",
        "atc_evidence",
        "atc_verification",
        "atc_design",
        "atc_test_total",
        "atc_source_trace",
        "atc_implementation",
        "atc_authorship",
        "atc_requirement_parent",
        "delivery_bundle",
        "work_item_state_category",
        "iteration",
        "load_run",
        "work_item_release",
        "pi_objective",
        "atc_measure",
        "problem_declaration",
        "declared_problem",
        "release_value",
        "release_sbom",
        "release_package",
        "release_sbom_file",
        "release_advisory",
        "account",
        "group_member",
    ]
    for t in types.RECORD_TYPES:
        assert t.loader
        assert t.description
        for f in t.fields:
            assert f.type in {"integer", "real", "text"}
            assert f.description
    assert types.by_name("work_item").key == ("id", "rev")


def test_markdown_has_one_section_per_type_with_a_field_table_and_the_loader() -> None:
    page = types.markdown()
    assert page.startswith("# Records\n")
    for t in types.RECORD_TYPES:
        assert f"Table `{t.name}`." in page
        assert f"Owned by {t.module} and written by" in page
    assert "| Field | Type | Description |" in page


def test_definitions_as_json_round_trip() -> None:
    data = json.loads(types.as_json())
    assert [d["name"] for d in data] == [
        "work_item",
        "work_item_state",
        "change_request",
        "commit",
        "managed_repository",
        "pull_request",
        "pull_request_work_item",
        "pull_request_vote",
        "pull_request_commit",
        "gate_run",
        "tag",
        "tag_commit",
        "release_audit",
        "site_expected",
        "install",
        "document_revision",
        "document_review",
        "submission",
        "contract_deliverable",
        "transfer",
        "transfer_item",
        "commit_file",
        "commit_scan",
        "component_map",
        "interface",
        "excerpt_mark",
        "excerpt",
        "work_item_field",
        "service",
        "finding",
        "receipt",
        "receipt_item",
        "release_media",
        "release_scan",
        "release_decision",
        "design_object",
        "design_finding",
        "control_change",
        "control_commit",
        "converted_commit",
        "commit_acceptance",
        "closed_release",
        "closed_commit",
        "commit_flag",
        "gate_step",
        "acceptance",
        "atc_run",
        "atc_evidence",
        "atc_verification",
        "atc_design",
        "atc_test_total",
        "atc_source_trace",
        "atc_implementation",
        "atc_authorship",
        "atc_requirement_parent",
        "delivery_bundle",
        "work_item_state_category",
        "iteration",
        "load_run",
        "work_item_release",
        "pi_objective",
        "atc_measure",
        "problem_declaration",
        "declared_problem",
        "release_value",
        "release_sbom",
        "release_package",
        "release_sbom_file",
        "release_advisory",
        "account",
        "group_member",
    ]
    assert data[0]["fields"][0] == {
        "name": "id",
        "type": "integer",
        "description": data[0]["fields"][0]["description"],
    }


def test_change_request_is_a_record_type_written_by_the_intake_loader() -> None:
    t = types.by_name("change_request")
    assert t.loader == "intake"
    assert t.key == ("number",)
    assert [f.name for f in t.fields] == [
        "number",
        "title",
        "type",
        "reference",
        "source_key",
        "feature_id",
        "converted",
        "fields",
        "category",
        "description",
        "requirement_id",
        "repository",
    ]


def test_the_five_code_record_types_are_written_by_the_code_loader() -> None:
    for name in (
        "commit",
        "pull_request",
        "pull_request_work_item",
        "pull_request_vote",
        "pull_request_commit",
    ):
        assert types.by_name(name).loader == "code"
    assert types.by_name("commit").key == ("repository", "id")
    assert types.by_name("pull_request").key == ("id",)
    assert types.by_name("pull_request_vote").key == ("pull_request_id", "reviewer")


def test_gate_run_is_written_by_the_pipeline_loader() -> None:
    t = types.by_name("gate_run")
    assert t.loader == "pipeline" and t.key == ("id",)
    assert [f.name for f in t.fields] == [
        "id",
        "commit_id",
        "status",
        "pull_request_id",
        "change_id",
        "ran_at",
        "evidence",
        "repository",
    ]


def test_each_record_type_has_one_owner_module() -> None:
    owners = {t.name: t.module for t in types.RECORD_TYPES}
    assert owners["change_request"] == "Intake"
    assert owners["gate_run"] == "Pipeline"
    assert owners["commit"] == "Record" and owners["work_item"] == "Record"
    assert owners["load_run"] == "Record"
