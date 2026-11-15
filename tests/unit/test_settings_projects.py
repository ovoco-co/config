"""The project tables of the app's settings."""

from pathlib import Path

import pytest

from cmkit import settings
from tests.unit.test_settings_join import APP, _joined

PROTO = (
    APP
    + """
[repositories."Proto"]
project = "Proto"
integration_branch = "DevMaster"

[intake]
export_type = "Change Request"
number_field = "Formal Number"

[projects.Proto.work_tracking.increments]
"Sprint 1" = "Proto\\\\Sprint 1"

[projects.Proto.intake]
export_type = "Change Request (CR)"

[projects.Proto.atc]
requirement_field = "Custom.RequirementIDs"
"""
)


def test_a_repository_takes_its_projects_lines_over_the_apps(tmp_path: Path) -> None:
    found = _joined(tmp_path, app=PROTO, repository="Proto")
    assert found.project == "Proto"
    assert found.export_type == "Change Request (CR)"
    assert found.number_field == "Formal Number"
    assert found.atc_requirement_field == "Custom.RequirementIDs"
    assert found.increments == {"Sprint 1": "Proto\\Sprint 1"}


def test_a_repository_of_a_project_with_no_table_keeps_the_apps_lines(tmp_path: Path) -> None:
    found = _joined(tmp_path, app=PROTO, repository="Data-Viewer")
    assert found.project == "CM-System"
    assert found.export_type == "Change Request"
    assert found.increments == {"CM-System\\PI 1": "PI 1"}


def test_each_repository_names_its_project(tmp_path: Path) -> None:
    found = _joined(tmp_path, app=PROTO)
    assert found.project_of("Proto") == "Proto"
    assert found.project_of("data-viewer") == "CM-System"
    assert found.projects() == ["CM-System", "Proto"]
    assert found.repositories_in("Proto") == ["Proto"]


def test_a_single_settings_file_names_its_one_project_for_each_repository(
    tmp_path: Path,
) -> None:
    from tests.unit.status_store import WORKSPACE

    (tmp_path / "settings.toml").write_text(WORKSPACE)
    found = settings.load(tmp_path)
    assert found.projects() == [found.project]
    assert found.project_of(str(found.repository)) == found.project


def test_a_project_table_may_set_the_projects_reviewers_and_release_types(tmp_path: Path) -> None:
    app = (
        PROTO
        + '\n[[projects.Proto.policies.required_reviewers]]\ngroup = "[Proto]\\\\Team Leads"\n'
        + '\n[projects.Proto.release.types]\nEarlier = "Release-RoundTrip-.*"\n'
    )
    proto = _joined(tmp_path, app=app, repository="Proto")
    viewer = _joined(tmp_path, app=app, repository="Data-Viewer")
    assert proto.policies is not None and viewer.policies is not None
    assert [r.group for r in proto.policies.required_reviewers] == ["[Proto]\\Team Leads"]
    assert [r.group for r in viewer.policies.required_reviewers] == ["Configuration Management"]
    assert "Earlier" in proto.release_types and "Earlier" not in viewer.release_types


def test_a_line_of_the_server_or_the_warehouse_in_a_project_table_is_refused(
    tmp_path: Path,
) -> None:
    app = PROTO + '\n[projects.Proto.warehouse]\nserver = "other"\n'
    with pytest.raises(
        settings.BadSettingsFile,
        match=r"^projects\.Proto\.warehouse\.server is the app's alone; a project table takes"
        r" the lines of the project's process and rules$",
    ):
        _joined(tmp_path, app=app)


def test_a_repository_line_in_a_project_table_is_refused_naming_its_file(tmp_path: Path) -> None:
    app = PROTO.replace(
        'requirement_field = "Custom.RequirementIDs"',
        'requirement_field = "Custom.RequirementIDs"\nrequirements = "C:/x"',
    )
    with pytest.raises(
        settings.BadSettingsFile,
        match=r"^atc\.requirements belongs in cm-repository\.toml, not settings\.toml$",
    ):
        _joined(tmp_path, app=app)


def test_a_project_table_for_a_project_no_repository_is_in_is_refused(tmp_path: Path) -> None:
    app = PROTO + '\n[projects.Elsewhere.intake]\nexport_type = "X"\n'
    with pytest.raises(
        settings.BadSettingsFile,
        match=r"^projects\.Elsewhere names a project no repository of the repositories section"
        r" is in$",
    ):
        _joined(tmp_path, app=app)


def test_show_gives_a_repository_its_projects_lines_in_place_of_the_apps(tmp_path: Path) -> None:
    found = _joined(tmp_path, app=PROTO)
    shown = {s.line: s.value for s in found.shown["Proto"]}
    assert shown["intake.export_type"] == "Change Request (CR)"
    assert shown["intake.number_field"] == "Formal Number"
    assert not any(line.startswith("projects.") for line in shown)
    viewer = {s.line: s.value for s in found.shown["Data-Viewer"]}
    assert viewer["intake.export_type"] == "Change Request"


def test_the_settings_repositorys_project_is_the_default_repositorys_where_left_out(
    tmp_path: Path,
) -> None:
    assert _joined(tmp_path, app=PROTO, repository="Proto").settings_project == "CM-System"
    named = PROTO.replace(
        '[settings]\nrepository = "CM-Settings"',
        '[settings]\nrepository = "CM-Settings"\nproject = "Proto"',
    )
    assert _joined(tmp_path, app=named).settings_project == "Proto"
