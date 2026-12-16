"""The settings files: the folders they may name, the settings branch, and known differences."""

from pathlib import Path

import pytest

from cmkit import settings
from cmkit.configuration import check


@pytest.mark.parametrize("folder", ["output", "reports/daily", "a/b/c", "out.d"])
def test_a_folder_under_the_workspace_is_accepted(folder: str) -> None:
    assert settings.under_workspace(folder)


@pytest.mark.parametrize(
    "folder", ["/evil", "\\evil", "C:/x", "C:\\x", "D:x", "../x", "a/../../x", "\\\\server\\share"]
)
def test_a_folder_outside_the_workspace_is_refused(folder: str) -> None:
    assert not settings.under_workspace(folder)


def test_output_line_refuses_a_root_folder() -> None:
    with pytest.raises(settings.BadSettingsFile):
        settings.output_line({"output": {"folder": "/evil"}})


def test_output_line_gives_a_folder_under_the_workspace() -> None:
    assert settings.output_line({"output": {"folder": " reports "}}) == "reports"


def _app(**lines: object) -> dict[str, object]:
    return {
        "settings": {"repository": "cfg", **lines},
        "repositories": {"cfg": {"project": "P", "integration_branch": "develop"}},
    }


def test_the_settings_branch_is_the_settings_repository_s_integration_branch() -> None:
    assert settings.settings_branch(_app()) == "develop"


def test_a_branch_line_that_agrees_is_the_settings_branch() -> None:
    assert settings.settings_branch(_app(branch="develop")) == "develop"


def test_the_settings_branch_is_main_where_the_app_lists_no_settings_repository() -> None:
    assert settings.settings_branch({"settings": {"repository": "cfg"}}) == "main"


def _listing(ends: str) -> dict[str, object]:
    item = {"repository": "r", "line": "l", "reason": "why", "approval": "who", "ends": ends}
    return {"settings": {"known_differences": [item]}}


@pytest.mark.parametrize("ends", ["20261201", "2026-W49-2", "2026-12", "12/01/2026"])
def test_a_known_difference_must_end_on_a_written_out_day(ends: str) -> None:
    with pytest.raises(check.BadListing):
        check._differences(_listing(ends))


def _fault() -> check.Fault:
    return check.Fault("r", "Kind", "l", "detail")


def test_a_known_difference_marks_its_fault_expected_until_its_day() -> None:
    listed = check._differences(_listing("2026-12-15"))
    assert check._marked(_fault(), listed, "2026-12-15").expected


def test_an_ended_known_difference_marks_nothing() -> None:
    listed = check._differences(_listing("2026-12-01"))
    assert not check._marked(_fault(), listed, "2026-12-15").expected


def test_minimum_gates_given_as_text_is_refused() -> None:
    with pytest.raises(check.BadListing, match="minimum_gates"):
        check._gates({"minimum_gates": "unit_tests"}, "atc")


def test_minimum_gates_read_as_a_list_of_names() -> None:
    assert check._gates({"minimum_gates": ["unit", " lint "]}, "atc") == ["unit", "lint"]


def test_a_repository_file_whose_repository_line_is_text_names_no_build() -> None:
    assert check._build_name('format = 1\nrepository = "x"\n', {}) == ""


def _projects(lines: object) -> dict[str, object]:
    return {
        "settings": {"repository": "cfg"},
        "repositories": {"app": {"project": "Alpha", "integration_branch": "main"}},
        "projects": {"Alpha": lines},
    }


@pytest.mark.parametrize("lines", ["x", {"intake": "x"}])
def test_a_project_entry_that_is_no_table_is_a_settings_fault(lines: object) -> None:
    with pytest.raises(settings.BadSettingsFile, match="projects.Alpha"):
        settings.split._project_tables(_projects(lines))


def test_the_split_layout_s_repositories_are_listed_for_the_workspace_guard(
    isolated: Path,
) -> None:
    (isolated / "settings.toml").write_text(
        "format = 2\n"
        '[workspace]\nname = "w"\nnetwork = "local"\n'
        '[work_tracking]\ncollection = "https://ado.example/DC"\n'
        'token_variable = "CM_TOKEN"\n'
        '[settings]\nrepository = "cfg"\n'
        '[repositories.cfg]\nproject = "Alpha"\nintegration_branch = "main"\n'
        '[repositories.App]\nproject = "Alpha"\nintegration_branch = "develop"\n',
        encoding="utf-8",
    )
    listed = settings.listed_repositories(isolated)
    assert listed[("alpha", "app")] == "App"
