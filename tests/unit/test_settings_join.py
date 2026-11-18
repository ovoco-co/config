from pathlib import Path

import pytest

from cmkit import settings

FIXTURES = Path(__file__).parent.parent / "fixtures" / "settings_joined"
APP = (FIXTURES / "settings.toml").read_text()
LOCAL = (FIXTURES / "cm-local.toml").read_text()
DATA_VIEWER = (FIXTURES / "cm-repository.toml").read_text()


def _reader(files: dict[str, str | None]) -> settings.Reader:
    def read(project: str, repository: str, branch: str) -> str | None:
        return files.get(repository)

    return read


def _workspace(tmp_path: Path, app: str = APP, local: str | None = LOCAL) -> Path:
    (tmp_path / "settings.toml").write_text(app)
    if local is not None:
        (tmp_path / "cm-local.toml").write_text(local)
    return tmp_path


def _joined(
    tmp_path: Path,
    files: dict[str, str | None] | None = None,
    app: str = APP,
    local: str | None = LOCAL,
    repository: str | None = None,
) -> settings.Settings:
    folder = _workspace(tmp_path, app, local)
    found: dict[str, str | None] = files if files is not None else {"Data-Viewer": DATA_VIEWER}
    return settings.load_joined(folder, _reader(found), repository)


def test_a_file_with_a_repositories_section_is_the_apps_file() -> None:
    assert settings.is_app_file(APP)


def test_a_single_settings_file_is_not_the_apps_file() -> None:
    assert not settings.is_app_file('[workspace]\nname = "A"\nnetwork = "b"\n')


def test_a_listed_repository_with_no_project_is_refused_naming_it(tmp_path: Path) -> None:
    app = APP.replace(
        'project = "CM-System"\nintegration_branch = "Data-Viewer-Dev"',
        ('integration_branch = "Data-Viewer-Dev"'),
    )
    with pytest.raises(settings.BadSettingsFile, match="repositories.Data-Viewer.project"):
        _joined(tmp_path, app=app)


def test_a_listed_repository_with_no_integration_branch_is_refused(tmp_path: Path) -> None:
    app = APP.replace('integration_branch = "Data-Viewer-Dev"\n', "")
    with pytest.raises(
        settings.BadSettingsFile, match="repositories.Data-Viewer.integration_branch"
    ):
        _joined(tmp_path, app=app)


def test_the_apps_file_names_its_settings_repository(tmp_path: Path) -> None:
    assert _joined(tmp_path).settings_repository == "CM-Settings"


def test_an_apps_file_with_no_settings_repository_is_refused(tmp_path: Path) -> None:
    app = APP.replace('[settings]\nrepository = "CM-Settings"\n', "")
    with pytest.raises(settings.SettingMissing, match="settings.repository"):
        _joined(tmp_path, app=app)


def test_refuse_full_copy_is_false_where_left_out(tmp_path: Path) -> None:
    assert _joined(tmp_path).refuse_full_copy is False


def test_a_repository_line_in_the_apps_file_is_refused_naming_its_file(tmp_path: Path) -> None:
    app = APP.replace("[svd]\n", '[atc]\nrequirements = "req"\n\n[svd]\n')
    with pytest.raises(
        settings.BadSettingsFile,
        match="atc.requirements belongs in cm-repository.toml, not settings.toml",
    ):
        _joined(tmp_path, app=app)


def test_a_local_line_in_the_apps_file_is_refused_naming_its_file(tmp_path: Path) -> None:
    app = APP.replace("[svd]\n", '[manual]\nkit-env = "C:/x"\n\n[svd]\n')
    with pytest.raises(
        settings.BadSettingsFile, match="manual.kit-env belongs in cm-local.toml, not settings.toml"
    ):
        _joined(tmp_path, app=app)


def test_the_code_repositories_section_in_the_apps_file_is_refused(tmp_path: Path) -> None:
    app = APP + '\n[code.repositories.Other]\nintegration_branch = "x"\n'
    with pytest.raises(settings.BadSettingsFile, match="code.repositories belongs in"):
        _joined(tmp_path, app=app)


def test_an_app_line_in_a_repository_file_is_refused_naming_the_repository(
    tmp_path: Path,
) -> None:
    body = DATA_VIEWER + '\n[work_tracking]\napproved_state = "Done"\n'
    with pytest.raises(
        settings.BadSettingsFile,
        match="work_tracking.approved_state belongs in settings.toml, not cm-repository.toml"
        " of Data-Viewer",
    ):
        _joined(tmp_path, {"Data-Viewer": body})


def test_a_reviewer_in_a_repository_file_is_refused_as_an_app_line(tmp_path: Path) -> None:
    body = DATA_VIEWER + '\n[[policies.required_reviewers]]\ngroup = "Team Leads"\n'
    with pytest.raises(settings.BadSettingsFile, match="policies.required_reviewers belongs in"):
        _joined(tmp_path, {"Data-Viewer": body})


def test_an_unknown_line_in_a_repository_file_is_refused(tmp_path: Path) -> None:
    body = DATA_VIEWER.replace("[repository]\n", '[repository]\ncolour = "blue"\n')
    with pytest.raises(
        settings.BadSettingsFile, match="cm-repository.toml of Data-Viewer has no line"
    ):
        _joined(tmp_path, {"Data-Viewer": body})


def test_an_app_line_in_the_local_file_is_refused(tmp_path: Path) -> None:
    local = LOCAL + '\n[work_tracking]\napproved_state = "Done"\n'
    with pytest.raises(
        settings.BadSettingsFile,
        match="work_tracking.approved_state belongs in settings.toml, not cm-local.toml",
    ):
        _joined(tmp_path, local=local)


def test_a_branch_policy_with_a_line_missing_is_refused_naming_branch_and_line(
    tmp_path: Path,
) -> None:
    body = DATA_VIEWER.replace('owner = "The developer"\n', "")
    with pytest.raises(settings.BadSettingsFile, match="feature/\\*.*owner"):
        _joined(tmp_path, {"Data-Viewer": body})


def test_a_branch_policy_left_as_the_draft_text_is_refused_naming_the_branch(
    tmp_path: Path,
) -> None:
    body = DATA_VIEWER.replace('"One change."', '"<to be written by the team>"')
    with pytest.raises(settings.BadSettingsFile, match="feature/\\*.*to be written"):
        _joined(tmp_path, {"Data-Viewer": body})


def test_a_file_with_no_policy_for_its_integration_branch_is_refused(tmp_path: Path) -> None:
    body = DATA_VIEWER.replace('[branch_policies."Data-Viewer-Dev"]', '[branch_policies."other"]')
    with pytest.raises(settings.BadSettingsFile, match="no policy for its integration branch"):
        _joined(tmp_path, {"Data-Viewer": body})


def test_a_file_with_no_policy_for_its_release_branches_is_refused(tmp_path: Path) -> None:
    body = DATA_VIEWER.replace('[branch_policies."release/*"]', '[branch_policies."hotfix/*"]')
    with pytest.raises(settings.BadSettingsFile, match="no policy for its release branch"):
        _joined(tmp_path, {"Data-Viewer": body})


def test_a_file_with_no_policy_for_feature_branches_is_refused(tmp_path: Path) -> None:
    start = DATA_VIEWER.index('[branch_policies."feature/*"]')
    with pytest.raises(settings.BadSettingsFile, match="no policy for its feature branches"):
        _joined(tmp_path, {"Data-Viewer": DATA_VIEWER[:start]})


def test_a_policy_list_line_that_is_not_a_list_is_refused(tmp_path: Path) -> None:
    body = DATA_VIEWER.replace('takes_from = ["feature/*"]', 'takes_from = "feature/*"')
    with pytest.raises(settings.BadSettingsFile, match="takes_from has to be a list"):
        _joined(tmp_path, {"Data-Viewer": body})


def test_the_joined_settings_give_each_repository_its_integration_branch_from_the_list(
    tmp_path: Path,
) -> None:
    found = _joined(tmp_path)
    assert found.repositories() == [
        ("Data-Viewer", "Data-Viewer-Dev"),
        ("Route-Planner", "Route-Planner-Dev"),
    ]


def test_the_joined_settings_take_a_repositorys_lines_from_its_file(tmp_path: Path) -> None:
    found = _joined(tmp_path)
    lines = found.repository_lines["Data-Viewer"]
    assert lines.approvers == ("Data-Viewer Leads",)
    assert lines.release_branches == ("release/*",)
    assert lines.protected_branches == ("test",)
    assert lines.area == "CM-System\\Data-Viewer"
    assert found.policies is not None
    assert found.policies.build_of("Data-Viewer") == "Data-Viewer build"


def test_the_joined_settings_take_the_clone_from_the_local_file(tmp_path: Path) -> None:
    found = _joined(tmp_path)
    assert found.code_clone == "C:/cm/projects/Data-Viewer"


def test_the_project_is_the_chosen_repositorys_project(tmp_path: Path) -> None:
    assert _joined(tmp_path).project == "CM-System"


def test_a_repositorys_svd_lines_replace_the_apps_default_line_by_line(tmp_path: Path) -> None:
    found = _joined(tmp_path)
    assert found.svd_system == "Data Viewer"
    assert found.svd_sections_folder == "svd"
    assert found.svd_prepared_by == "Configuration Management"


def test_the_requirements_folder_comes_from_the_repository_file(tmp_path: Path) -> None:
    assert _joined(tmp_path).atc_requirements == "requirements"


def test_the_certificate_and_manual_lines_come_from_the_local_file(tmp_path: Path) -> None:
    found = _joined(tmp_path)
    assert found.warehouse_certificate.endswith("server.cer")
    assert found.manual == {"kit-env": "C:/cm/env/kit-env"}


def test_a_repository_with_no_file_keeps_its_inline_lines(tmp_path: Path) -> None:
    found = _joined(tmp_path)
    lines = found.repository_lines["Route-Planner"]
    assert lines.release_branch == "main"
    assert found.policies is not None
    assert found.policies.build_of("Route-Planner") == "Route-Planner build"


def test_a_repository_file_wins_over_inline_lines(tmp_path: Path) -> None:
    rp = (
        DATA_VIEWER.replace("Data-Viewer-Dev", "Route-Planner-Dev")
        .replace('release_branches = ["release/*"]\n', "")
        .replace("[repository]\n", '[repository]\nrelease_branch = "release/*"\n')
    )
    found = _joined(tmp_path, {"Data-Viewer": DATA_VIEWER, "Route-Planner": rp})
    assert found.repository_lines["Route-Planner"].release_branch == "release/*"


def test_inline_lines_are_refused_once_the_app_refuses_full_copies(tmp_path: Path) -> None:
    app = APP.replace(
        'repository = "CM-Settings"', 'repository = "CM-Settings"\nrefuse_full_copy = true'
    )
    with pytest.raises(settings.BadSettingsFile, match="Route-Planner has no cm-repository.toml"):
        _joined(tmp_path, app=app)


def test_a_chosen_repository_gives_its_own_svd_and_project(tmp_path: Path) -> None:
    found = _joined(tmp_path, repository="Route-Planner")
    assert found.repository == "Route-Planner"
    assert found.svd_system == "Default System"


def test_the_joined_layout_is_marked_and_keeps_the_branch_policies(tmp_path: Path) -> None:
    found = _joined(tmp_path)
    assert found.layout == "joined"
    policy = found.branch_policies["Data-Viewer"]["feature/*"]
    assert policy.owner == "The developer"
    assert policy.takes_from == ("Data-Viewer-Dev",)


def test_each_joined_line_names_the_file_it_came_from(tmp_path: Path) -> None:
    found = _joined(tmp_path)
    shown = {line.line: line for line in found.shown["Data-Viewer"]}
    assert shown["repository.approvers"].file == "cm-repository.toml"
    assert shown["repository.approvers"].value == '["Data-Viewer Leads"]'
    assert shown["svd.title"].file == "settings.toml"
    assert shown["svd.system"].file == "cm-repository.toml"
    assert shown["svd.system"].value == "Data Viewer"
    assert "Default System" not in [line.value for line in found.shown["Data-Viewer"]]
    assert shown["clones.Data-Viewer"].file == "cm-local.toml"
    assert shown["repositories.Data-Viewer.integration_branch"].file == "settings.toml"
    assert "branch_policies.feature/*.owner" not in shown
    route = {line.line: line for line in found.shown["Route-Planner"]}
    assert route["repositories.Route-Planner.release_branch"].file == "settings.toml"
    assert "clones.Data-Viewer" not in route


def test_a_single_files_lines_are_each_shown_from_the_settings_file(tmp_path: Path) -> None:
    found = settings.parse(
        '[workspace]\nname = "A"\nnetwork = "b"\n\n'
        '[code.repositories.R]\nintegration_branch = "m"\n',
        tmp_path / "settings.toml",
    )
    shown = {line.line: line for line in found.shown["*"]}
    assert shown["workspace.name"].value == "A"
    assert shown["code.repositories.R.integration_branch"].file == "settings.toml"


def test_a_read_that_fails_names_the_repository_and_the_reason(tmp_path: Path) -> None:
    def read(project: str, repository: str, branch: str) -> str | None:
        raise OSError("refused")

    folder = _workspace(tmp_path)
    with pytest.raises(
        settings.BadSettingsFile, match="cm-repository.toml of Data-Viewer not read: refused"
    ):
        settings.load_joined(folder, read)


def test_the_reader_is_asked_for_each_repositorys_integration_branch(tmp_path: Path) -> None:
    asked: list[tuple[str, str, str]] = []

    def read(project: str, repository: str, branch: str) -> str | None:
        asked.append((project, repository, branch))
        return DATA_VIEWER if repository == "Data-Viewer" else None

    settings.load_joined(_workspace(tmp_path), read)
    assert asked == [
        ("CM-System", "Data-Viewer", "Data-Viewer-Dev"),
        ("CM-System", "Route-Planner", "Route-Planner-Dev"),
    ]


def test_a_repository_with_no_file_and_no_lines_has_its_branch_alone(tmp_path: Path) -> None:
    found = _joined(tmp_path, {})
    assert found.repository_lines["Data-Viewer"].release_branch == ""


def test_load_of_the_apps_file_without_a_reader_says_the_server_is_needed(
    tmp_path: Path,
) -> None:
    with pytest.raises(settings.SettingMissing, match="cm-repository.toml"):
        settings.load(_workspace(tmp_path))


def test_the_joined_layout_works_with_no_local_file(tmp_path: Path) -> None:
    found = _joined(tmp_path, local=None)
    assert found.code_clone == ""


def test_the_build_warning_shows_for_a_single_file_in_a_build(tmp_path: Path) -> None:
    found = settings.parse('[workspace]\nname = "A"\nnetwork = "b"\n', tmp_path / "settings.toml")
    warning = settings.layout_warning(found, {"TF_BUILD": "True"})
    assert warning is not None
    assert "Settings Split on Workspaces" in warning
    assert "cm settings split" not in warning


def test_no_warning_outside_a_build(tmp_path: Path) -> None:
    found = settings.parse('[workspace]\nname = "A"\nnetwork = "b"\n', tmp_path / "settings.toml")
    assert settings.layout_warning(found, {}) is None


def test_no_warning_for_the_joined_layout_in_a_build(tmp_path: Path) -> None:
    assert settings.layout_warning(_joined(tmp_path), {"TF_BUILD": "True"}) is None


def test_app_server_gives_the_collection_and_token_variable_of_the_apps_file(
    tmp_path: Path,
) -> None:
    assert settings.app_server(_workspace(tmp_path)) == (
        "http://server/DefaultCollection",
        "CM_TOKEN",
    )


def test_app_server_is_none_for_a_single_settings_file(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "A"\nnetwork = "b"\n')
    assert settings.app_server(tmp_path) is None


def test_app_server_is_none_with_no_settings_file(tmp_path: Path) -> None:
    assert settings.app_server(tmp_path) is None


def test_app_server_refuses_an_apps_file_with_no_collection(tmp_path: Path) -> None:
    app = APP.replace('collection = "http://server/DefaultCollection"\n', "")
    with pytest.raises(settings.SettingMissing, match="work_tracking.collection"):
        settings.app_server(_workspace(tmp_path, app))


def test_the_settings_repositorys_branch_is_main_where_left_out(tmp_path: Path) -> None:
    assert _joined(tmp_path).settings_branch == "main"


def test_the_settings_repositorys_branch_can_be_named(tmp_path: Path) -> None:
    app = APP.replace('repository = "CM-Settings"', 'repository = "CM-Settings"\nbranch = "trunk"')
    assert _joined(tmp_path, app=app).settings_branch == "trunk"


def test_the_comment_limit_is_20_where_left_out(tmp_path: Path) -> None:
    assert _joined(tmp_path).comment_limit == 20


def test_a_comment_limit_under_1_is_refused(tmp_path: Path) -> None:
    app = APP.replace('repository = "CM-Settings"', 'repository = "CM-Settings"\ncomment_limit = 0')
    with pytest.raises(settings.BadSettingsFile, match="comment_limit"):
        _joined(tmp_path, app=app)
