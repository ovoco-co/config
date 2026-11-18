import subprocess
import tomllib
from dataclasses import replace
from pathlib import Path

from cmkit import settings_check
from tests.unit.test_settings_join import APP, DATA_VIEWER

APP_DATA = tomllib.loads(
    APP.replace(
        "[svd]\n",
        '[atc]\nminimum_gates = ["TESTS_PASSING_PERCENT", "CODE_COVERAGE_PERCENT"]\n\n[svd]\n',
    )
)
GATES = """version: 1
quality_gates:
  - gate_type: TESTS_PASSING_PERCENT
    threshold: 50.0
  - gate_type: CODE_COVERAGE_PERCENT
    threshold: 10.0
reports:
  - gate_type: NOT_A_GATE
"""
ROUTE = DATA_VIEWER.replace("Data-Viewer-Dev", "Route-Planner-Dev")


def _facts(**changes: object) -> settings_check.Facts:
    base = settings_check.Facts(
        files={"Data-Viewer": DATA_VIEWER, "Route-Planner": ROUTE},
        unread={},
        atc_configs={"Data-Viewer": GATES, "Route-Planner": GATES},
        unlisted=[],
        group_matches={"Configuration Management": ["[CM-System]\\Configuration Management"]},
        people={"[CM-System]\\Configuration Management": 2},
        builds={},
        pipeline_tags={"Data-Viewer": "settings-2", "Route-Planner": "settings-2"},
        newest_tag="settings-2",
    )
    return replace(base, **changes)  # type: ignore[arg-type]


def _clean_app() -> dict[str, object]:
    app = {k: (dict(v) if isinstance(v, dict) else v) for k, v in APP_DATA.items()}
    app["repositories"] = {
        "Data-Viewer": {"project": "CM-System", "integration_branch": "Data-Viewer-Dev"},
        "Route-Planner": {"project": "CM-System", "integration_branch": "Route-Planner-Dev"},
    }
    return app


def _kinds(faults: list[settings_check.Fault]) -> list[tuple[str, str]]:
    return [(f.repository, f.kind) for f in faults if not f.expected]


def test_a_clean_app_reads_no_fault() -> None:
    assert settings_check.faults(_clean_app(), _facts(), "2026-11-15") == []


def test_a_repository_with_no_file_and_no_lines_reads_no_file() -> None:
    faults = settings_check.faults(
        _clean_app(), _facts(files={"Data-Viewer": DATA_VIEWER}), "2026-11-15"
    )
    assert _kinds(faults) == [("Route-Planner", "No file")]


def test_a_repository_with_inline_lines_and_no_file_reads_old_layout() -> None:
    app = _clean_app()
    app["repositories"]["Route-Planner"]["release_branch"] = "main"  # type: ignore[index]
    faults = settings_check.faults(app, _facts(files={"Data-Viewer": DATA_VIEWER}), "2026-11-15")
    assert _kinds(faults) == [("Route-Planner", "Old layout")]


def test_a_repository_whose_file_was_not_read_reads_not_checked() -> None:
    facts = _facts(files={"Data-Viewer": DATA_VIEWER}, unread={"Route-Planner": "refused (401)"})
    faults = settings_check.faults(_clean_app(), facts, "2026-11-15")
    assert _kinds(faults) == [("Route-Planner", "Not checked")]
    assert faults[0].detail == "refused (401)"


def test_an_app_line_in_a_repository_file_reads_wrong_file_naming_the_line() -> None:
    body = ROUTE + '\n[work_tracking]\napproved_state = "Done"\n'
    faults = settings_check.faults(
        _clean_app(),
        _facts(files={"Data-Viewer": DATA_VIEWER, "Route-Planner": body}),
        "2026-11-15",
    )
    assert _kinds(faults) == [("Route-Planner", "Wrong file")]
    assert faults[0].line == "work_tracking.approved_state"


def test_a_retired_platform_section_in_a_repository_file_reads_retired_section() -> None:
    body = ROUTE + '\n[platform]\ndata_folder = "cmdb"\n'
    faults = settings_check.faults(
        _clean_app(),
        _facts(files={"Data-Viewer": DATA_VIEWER, "Route-Planner": body}),
        "2026-11-15",
    )
    assert _kinds(faults) == [("Route-Planner", "Retired section")]
    assert faults[0].line == "platform"
    assert "take it out" in faults[0].detail


def test_a_retired_section_stops_no_load_of_the_repository_file() -> None:
    from cmkit import settings

    assert settings.repository_placement("Platform", {"platform": {"data_folder": "cmdb"}}) == []
    assert settings.retired_sections({"platform": {"data_folder": "cmdb"}}) == ["platform"]
    assert settings.retired_sections({"repository": {"build": ""}}) == []


def test_inline_lines_beside_a_file_read_wrong_file() -> None:
    app = _clean_app()
    app["repositories"]["Route-Planner"]["build"] = "x"  # type: ignore[index]
    faults = settings_check.faults(app, _facts(), "2026-11-15")
    assert _kinds(faults) == [("Route-Planner", "Wrong file")]
    assert faults[0].line == "repositories.Route-Planner.build"


def test_a_file_with_a_bad_policy_reads_bad_file() -> None:
    body = ROUTE.replace('owner = "The developer"\n', "")
    faults = settings_check.faults(
        _clean_app(),
        _facts(files={"Data-Viewer": DATA_VIEWER, "Route-Planner": body}),
        "2026-11-15",
    )
    assert _kinds(faults) == [("Route-Planner", "Bad file")]


def test_a_repository_the_app_does_not_list_reads_unexpected() -> None:
    faults = settings_check.faults(
        _clean_app(), _facts(unlisted=["Mission-Planning"]), "2026-11-15"
    )
    assert _kinds(faults) == [("Mission-Planning", "Unexpected repository")]


def test_a_repository_missing_a_minimum_gate_reads_fewer_gates() -> None:
    fewer = GATES.replace("  - gate_type: CODE_COVERAGE_PERCENT\n    threshold: 10.0\n", "")
    facts = _facts(atc_configs={"Data-Viewer": GATES, "Route-Planner": fewer})
    faults = settings_check.faults(_clean_app(), facts, "2026-11-15")
    assert _kinds(faults) == [("Route-Planner", "Fewer gates")]
    assert "CODE_COVERAGE_PERCENT" in faults[0].detail


def test_a_repository_with_no_atc_configuration_reads_fewer_gates() -> None:
    facts = _facts(atc_configs={"Data-Viewer": GATES, "Route-Planner": None})
    assert _kinds(settings_check.faults(_clean_app(), facts, "2026-11-15")) == [
        ("Route-Planner", "Fewer gates")
    ]


def test_a_repository_that_runs_no_atc_is_not_asked_for_gates() -> None:
    body = ROUTE.replace("runs = true", "runs = false")
    facts = _facts(
        files={"Data-Viewer": DATA_VIEWER, "Route-Planner": body},
        atc_configs={"Data-Viewer": GATES, "Route-Planner": None},
    )
    assert settings_check.faults(_clean_app(), facts, "2026-11-15") == []


def test_the_gate_types_are_read_from_the_quality_gates_section_alone() -> None:
    assert settings_check.gate_types(GATES) == ["TESTS_PASSING_PERCENT", "CODE_COVERAGE_PERCENT"]


def test_a_required_group_with_no_person_reads_empty_group() -> None:
    facts = _facts(people={"[CM-System]\\Configuration Management": 0})
    faults = settings_check.faults(_clean_app(), facts, "2026-11-15")
    assert _kinds(faults) == [("settings.toml", "Empty group")]
    assert faults[0].line == "Configuration Management"


def test_a_short_group_name_in_two_projects_reads_ambiguous_group() -> None:
    facts = _facts(
        group_matches={
            "Configuration Management": [
                "[CM-System]\\Configuration Management",
                "[Proto]\\Configuration Management",
            ]
        }
    )
    faults = settings_check.faults(_clean_app(), facts, "2026-11-15")
    assert _kinds(faults) == [("settings.toml", "Ambiguous group")]
    assert "[Proto]\\Configuration Management" in faults[0].detail


def test_a_group_named_in_full_is_not_ambiguous() -> None:
    app = _clean_app()
    app["policies"] = {"required_reviewers": [{"group": "[CM-System]\\Configuration Management"}]}
    facts = _facts(
        group_matches={
            "[CM-System]\\Configuration Management": ["[CM-System]\\Configuration Management"]
        }
    )
    assert settings_check.faults(app, facts, "2026-11-15") == []


def test_a_build_with_another_definition_or_stage_reads_changed_pipeline() -> None:
    facts = _facts(builds={"Data-Viewer": [(2211, "5", "none"), (2208, "4", "none")]})
    faults = settings_check.faults(_clean_app(), facts, "2026-11-15")
    assert _kinds(faults) == [("Data-Viewer", "Changed pipeline")]
    assert "2211" in faults[0].detail and "2208" in faults[0].detail


def test_two_builds_with_the_same_definition_and_stage_read_no_fault() -> None:
    facts = _facts(builds={"Data-Viewer": [(2211, "4", "none"), (2208, "4", "none")]})
    assert settings_check.faults(_clean_app(), facts, "2026-11-15") == []


def test_a_pipeline_on_an_earlier_settings_tag_reads_earlier_tag() -> None:
    facts = _facts(pipeline_tags={"Data-Viewer": "settings-1", "Route-Planner": "settings-2"})
    faults = settings_check.faults(_clean_app(), facts, "2026-11-15")
    assert _kinds(faults) == [("Data-Viewer", "Earlier tag")]


def test_a_listed_difference_before_its_end_day_reads_expected() -> None:
    app = _clean_app()
    app["settings"] = {
        "repository": "CM-Settings",
        "known_differences": [
            {
                "repository": "Data-Viewer",
                "line": "ref",
                "reason": "Waits for the release",
                "approval": "CR-12",
                "ends": "2026-12-01",
            }
        ],
    }
    facts = _facts(pipeline_tags={"Data-Viewer": "settings-1", "Route-Planner": "settings-2"})
    faults = settings_check.faults(app, facts, "2026-11-15")
    assert _kinds(faults) == []
    assert [f.kind for f in faults if f.expected] == ["Earlier tag"]
    assert settings_check.faults(app, facts, "2026-12-02")[0].expected is False


def test_a_listed_difference_with_a_part_missing_is_refused() -> None:
    app = _clean_app()
    app["settings"] = {
        "repository": "CM-Settings",
        "known_differences": [{"repository": "Data-Viewer", "line": "ref", "reason": "r"}],
    }
    try:
        settings_check.faults(app, _facts(), "2026-11-15")
    except settings_check.BadListing as error:
        assert "approval" in str(error)
    else:
        raise AssertionError("a listing with no approval was read")


def test_a_listed_difference_with_a_day_that_is_no_day_is_refused() -> None:
    app = _clean_app()
    app["settings"] = {
        "repository": "CM-Settings",
        "known_differences": [
            {"repository": "D", "line": "ref", "reason": "r", "approval": "a", "ends": "soon"}
        ],
    }
    try:
        settings_check.faults(app, _facts(), "2026-11-15")
    except settings_check.BadListing as error:
        assert "YYYY-MM-DD" in str(error)
    else:
        raise AssertionError("a listing with no day was read")


def test_the_exit_is_0_with_no_fault_or_only_expected_ones() -> None:
    expected = settings_check.Fault("D", "Earlier tag", "ref", "", True)
    assert settings_check.exit_code([]) == 0
    assert settings_check.exit_code([expected]) == 0
    assert settings_check.exit_code([replace(expected, expected=False)]) == 1


def test_the_text_lists_each_fault_under_its_columns() -> None:
    fault = settings_check.Fault(
        "Data-Viewer", "Earlier tag", "ref", "settings-1, newest settings-2"
    )
    text = settings_check.text([fault])
    assert "Repository" in text and "Fault" in text
    assert "Data-Viewer" in text and "Earlier tag" in text


def test_the_text_says_so_where_there_is_no_fault() -> None:
    assert settings_check.text([]) == "No fault: each repository's settings agree with the app's"


def test_the_pipeline_tag_is_read_from_the_settings_resource() -> None:
    pipeline = (
        "resources:\n  repositories:\n    - repository: settings\n"
        "      type: git\n      name: P/CM-Settings\n      ref: refs/tags/settings-2\n"
    )
    assert settings_check.pipeline_tag(pipeline) == "settings-2"
    assert settings_check.pipeline_tag("steps: []\n") is None


class FakeServer:
    """A server with two listed repositories, one unlisted, two groups, and two builds."""

    def __init__(self) -> None:
        self.files = {
            ("Data-Viewer", "/cm-repository.toml", "Data-Viewer-Dev"): DATA_VIEWER,
            ("Data-Viewer", "/atc_config.yaml", "Data-Viewer-Dev"): GATES,
            ("Data-Viewer", "/cm-pipeline.yml", "Data-Viewer-Dev"): "ref: refs/tags/settings-1\n",
            ("Extra", "/cm-repository.toml", "main"): ROUTE,
        }

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None:
        if repository_id == "Route-Planner":
            raise OSError("refused (401)")
        return self.files.get((repository_id, path, branch))

    def repository_list(self, project: str) -> list[tuple[str, str]]:
        return [
            ("Data-Viewer", "Data-Viewer-Dev"),
            ("Route-Planner", "Route-Planner-Dev"),
            ("CM-Settings", "main"),
            ("Extra", "main"),
            ("Bare", "main"),
        ]

    def groups_named(self, name: str) -> list[tuple[str, str]]:
        return [("[CM-System]\\Configuration Management", "g-1")]

    def people_in(self, group_id: str) -> int:
        return 3

    def build_definition(self, project: str, name: str) -> dict[str, object] | None:
        if name != "Data-Viewer build":
            return None
        return {"id": 386, "process": {"yamlFilename": "cm-pipeline.yml"}}

    def branch_builds(self, project: str, definition: int, branch: str) -> list[int]:
        return [2211, 2208, 2207]

    def gate_settings(self, project: str, build: int) -> dict[str, str] | None:
        return {
            2211: {"definition_version": "4", "compliance_tag": "none"},
            2208: {"definition_version": "4", "compliance_tag": "none"},
        }.get(build)


def test_the_facts_are_read_from_the_server_for_each_listed_repository() -> None:
    app = _clean_app()
    facts = settings_check.read_facts(app, FakeServer(), "settings-2")
    assert facts.files == {"Data-Viewer": DATA_VIEWER}
    assert facts.unread == {"Route-Planner": "refused (401)"}
    assert facts.atc_configs == {"Data-Viewer": GATES}
    assert facts.unlisted == ["Extra"]
    assert facts.group_matches == {
        "Configuration Management": ["[CM-System]\\Configuration Management"]
    }
    assert facts.people == {"[CM-System]\\Configuration Management": 3}
    assert facts.builds == {"Data-Viewer": [(2211, "4", "none"), (2208, "4", "none")]}
    assert facts.pipeline_tags == {"Data-Viewer": "settings-1"}
    assert facts.newest_tag == "settings-2"


def test_the_audit_of_the_facts_names_each_fault_it_found() -> None:
    app = _clean_app()
    facts = settings_check.read_facts(app, FakeServer(), "settings-2")
    kinds = _kinds(settings_check.faults(app, facts, "2026-11-15"))
    assert ("Route-Planner", "Not checked") in kinds
    assert ("Extra", "Unexpected repository") in kinds
    assert ("Data-Viewer", "Earlier tag") in kinds


def test_the_newest_tag_is_the_tag_made_last_in_the_clone(tmp_path: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-C", str(tmp_path), "-c", "user.name=a", "-c", "user.email=a@b", *args],
            check=True,
            capture_output=True,
        )

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "one")
    git("tag", "-a", "settings-9", "-m", "first")
    git("commit", "-q", "--allow-empty", "-m", "two")
    git("tag", "-a", "settings-10", "-m", "second")
    assert settings_check.newest_tag(tmp_path) == "settings-10"


def test_the_newest_tag_is_none_outside_a_clone(tmp_path: Path) -> None:
    assert settings_check.newest_tag(tmp_path) is None


def test_a_project_line_in_a_repository_file_reads_wrong_file_naming_the_apps_file() -> None:
    body = ROUTE + '\n[projects.Proto.intake]\nexport_type = "Change Request (CR)"\n'
    faults = settings_check.faults(
        _clean_app(),
        _facts(files={"Data-Viewer": DATA_VIEWER, "Route-Planner": body}),
        "2026-11-15",
    )
    assert _kinds(faults) == [("Route-Planner", "Wrong file")]
    assert faults[0].line == "projects.Proto"
    assert faults[0].detail.startswith("projects.Proto belongs in settings.toml")


def test_the_audit_reads_the_reviewer_groups_of_each_project_table() -> None:
    app = {
        "policies": {"required_reviewers": [{"group": "[CM-System]\\Team Leads"}]},
        "projects": {
            "Proto": {"policies": {"required_reviewers": [{"group": "[Proto]\\Team Leads"}]}}
        },
    }
    assert settings_check._reviewer_groups(app) == [
        "[CM-System]\\Team Leads",
        "[Proto]\\Team Leads",
    ]
