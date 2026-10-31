import os
from pathlib import Path

import pytest

from cmkit import settings


def write_workspace(folder: Path, body: str) -> Path:
    path = folder / "settings.toml"
    path.write_text(body)
    return path


FULL = """
[workspace]
name = "Demo"
network = "north"

[work_tracking]
collection = "http://server/DefaultCollection"
project = "Demo-Project"
token_variable = "DEMO_TOKEN"
approved_state = "Committed"

[output]
folder = "out"
"""

MINIMAL = """
[workspace]
name = "Demo"
network = "south"
"""


def test_reads_name_network_collection_and_project(tmp_path: Path) -> None:
    write_workspace(tmp_path, FULL)
    s = settings.load(tmp_path)
    assert s.name == "Demo"
    assert s.network == "north"
    assert s.collection == "http://server/DefaultCollection"
    assert s.project == "Demo-Project"
    assert s.token_variable == "DEMO_TOKEN"
    assert s.approved_state == "Committed"
    assert s.output_folder == tmp_path / "out"


def test_defaults_token_variable_approved_state_and_output_folder(tmp_path: Path) -> None:
    write_workspace(tmp_path, MINIMAL)
    s = settings.load(tmp_path)
    assert s.token_variable == "CM_TOKEN"
    assert s.approved_state == "Approved"
    assert s.output_folder == tmp_path / "output"
    assert s.collection is None
    assert s.project is None


def test_missing_file_raises_no_settings_file_naming_the_path(tmp_path: Path) -> None:
    with pytest.raises(settings.NoSettingsFile) as caught:
        settings.load(tmp_path)
    assert str(tmp_path / "settings.toml") in str(caught.value)


def test_missing_required_setting_raises_setting_missing_naming_it(tmp_path: Path) -> None:
    write_workspace(tmp_path, '[workspace]\nname = "Demo"\n')
    with pytest.raises(settings.SettingMissing) as caught:
        settings.load(tmp_path)
    assert "workspace.network" in str(caught.value)


def test_work_tracking_required_raises_when_absent(tmp_path: Path) -> None:
    write_workspace(tmp_path, MINIMAL)
    s = settings.load(tmp_path)
    with pytest.raises(settings.SettingMissing) as caught:
        s.require_work_tracking()
    assert "work_tracking.collection" in str(caught.value)


def test_folder_from_option_then_environment_then_current(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    monkeypatch.chdir(tmp_path)
    assert settings.workspace_folder(None) == tmp_path
    monkeypatch.setenv("CM_WORKSPACE", str(tmp_path / "env"))
    assert settings.workspace_folder(None) == tmp_path / "env"
    assert settings.workspace_folder(str(tmp_path / "opt")) == tmp_path / "opt"
    assert os.environ["CM_WORKSPACE"] == str(tmp_path / "env")


INTAKE = """
[workspace]
name = "Demo"
network = "north"

[intake]
export_type = "CR"
number_field = "Number"
reference_field = "Parent"
feature_type = "Epic"

[intake.fields]
"Number" = "Custom.Number"
"Kind" = "Custom.Kind"

[code]
repository = "Demo-Repo"
integration_branch = "develop"
"""


def test_intake_and_code_sections_are_read_with_their_defaults(tmp_path: Path) -> None:
    write_workspace(tmp_path, INTAKE)
    s = settings.load(tmp_path)
    assert s.export_type == "CR"
    assert s.number_field == "Number"
    assert s.reference_field == "Parent"
    assert s.feature_type == "Epic"
    assert s.field_map == {"Number": "Custom.Number", "Kind": "Custom.Kind"}
    assert s.repository == "Demo-Repo"
    assert s.integration_branch == "develop"
    write_workspace(tmp_path, MINIMAL)
    d = settings.load(tmp_path)
    assert d.export_type == "" and d.number_field == "" and d.reference_field == ""
    assert d.feature_type == "Feature"
    assert d.field_map == {}
    assert d.repository is None
    assert d.integration_branch == ""


def test_a_file_that_is_not_valid_toml_raises_bad_settings_file_naming_the_path(
    tmp_path: Path,
) -> None:
    write_workspace(tmp_path, '[workspace\nname = "Demo"\n')
    with pytest.raises(settings.BadSettingsFile) as caught:
        settings.load(tmp_path)
    assert str(tmp_path / "settings.toml") in str(caught.value)
    assert "is not valid TOML" in str(caught.value)


def _load(tmp_path: Path, text: str) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(text)
    return settings.load(tmp_path)


BASE = '[workspace]\nname = "Demo"\nnetwork = "office"\n'


def test_the_unit_test_audit_lines_take_their_defaults_where_absent(tmp_path: Path) -> None:
    s = _load(tmp_path, BASE + '[code]\nrepository = "Example"\nintegration_branch = "develop"\n')
    assert (s.team_lead_group, s.project_lead_group, s.unit_test_evidence) == (
        "Team Leads",
        "Project Leads",
        "unit test",
    )


def test_the_unit_test_audit_lines_read_the_values_the_settings_file_gives(tmp_path: Path) -> None:
    s = _load(
        tmp_path,
        BASE
        + '[code]\nrepository = "Example"\nintegration_branch = "develop"\n'
        + 'team_lead_group = "Leads"\nproject_lead_group = "Managers"\n'
        + 'unit_test_evidence = "tested"\n',
    )
    assert (s.team_lead_group, s.project_lead_group, s.unit_test_evidence) == (
        "Leads",
        "Managers",
        "tested",
    )


def test_the_tag_groups_are_the_build_engineers_and_configuration_management_where_absent(
    tmp_path: Path,
) -> None:
    s = _load(tmp_path, BASE + '[code]\nrepository = "Example"\n')
    assert s.tag_groups == ["Build Engineers", "Configuration Management"]


def test_the_tag_groups_are_the_names_the_line_gives(tmp_path: Path) -> None:
    s = _load(tmp_path, BASE + '[code]\nrepository = "Example"\ntag_groups = ["Release Team"]\n')
    assert s.tag_groups == ["Release Team"]


def test_a_tag_groups_line_that_is_no_list_of_names_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings.BadSettingsFile, match="code.tag_groups has to be a list"):
        _load(tmp_path, BASE + '[code]\nrepository = "Example"\ntag_groups = "Release Team"\n')


def test_the_integration_branch_is_the_workspaces_to_name(tmp_path: Path) -> None:
    s = _load(tmp_path, BASE + '[code]\nrepository = "Example"\n')
    with pytest.raises(settings.SettingMissing, match="code.integration_branch"):
        s.require_repository()
    s = _load(tmp_path, BASE + '[code]\nrepository = "Example"\nintegration_branch = "develop"\n')
    assert s.require_repository() == "Example"


@pytest.mark.parametrize("line", ["export_type", "number_field", "reference_field"])
def test_the_export_fields_are_the_workspaces_to_name(tmp_path: Path, line: str) -> None:
    lines = {"export_type": "CR", "number_field": "Number", "reference_field": "Parent"}
    del lines[line]
    text = BASE + "[intake]\n" + "".join(f'{k} = "{v}"\n' for k, v in lines.items())
    with pytest.raises(settings.SettingMissing, match=f"intake.{line}"):
        _load(tmp_path, text).require_intake()


def test_require_intake_passes_with_the_three_lines(tmp_path: Path) -> None:
    text = (
        BASE + '[intake]\nexport_type = "CR"\nnumber_field = "Number"\nreference_field = "Parent"\n'
    )
    _load(tmp_path, text).require_intake()


WAREHOUSE = BASE + '[warehouse]\nserver = "db-host"\ncm_database = "CM"\n'


def test_a_warehouse_section_with_the_server_and_cm_database_takes_the_defaults(
    tmp_path: Path,
) -> None:
    s = _load(tmp_path, WAREHOUSE)
    assert (s.warehouse_server, s.warehouse_cm_database) == ("db-host", "CM")
    assert s.warehouse_port == 1433
    assert s.warehouse_authentication == "sql"
    assert s.warehouse_password_variable == "CM_WAREHOUSE_PASSWORD"
    assert s.warehouse_database == "CM"
    assert s.warehouse_schema == "wh"


def test_each_warehouse_line_stated_overrides_its_default(tmp_path: Path) -> None:
    text = WAREHOUSE + (
        'port = 14335\nauthentication = "sql"\nuser = "loader"\n'
        'password_variable = "WH_SECRET"\ndatabase = "Warehouse"\nschema = "facts"\n'
    )
    s = _load(tmp_path, text)
    assert s.warehouse_port == 14335
    assert s.warehouse_authentication == "sql"
    assert s.warehouse_user == "loader"
    assert s.warehouse_password_variable == "WH_SECRET"
    assert (s.warehouse_database, s.warehouse_schema) == ("Warehouse", "facts")


@pytest.mark.parametrize("way", ["sql", "windows"])
def test_the_two_ways_of_signing_in_to_the_warehouse_are_accepted(tmp_path: Path, way: str) -> None:
    assert (
        _load(tmp_path, WAREHOUSE + f'authentication = "{way}"\n').warehouse_authentication == way
    )


def test_another_way_of_signing_in_to_the_warehouse_is_refused_naming_the_line(
    tmp_path: Path,
) -> None:
    with pytest.raises(settings.BadSettingsFile, match="warehouse.authentication"):
        _load(tmp_path, WAREHOUSE + 'authentication = "kerberos"\n')


def test_an_ntlm_sign_in_to_the_warehouse_is_refused_as_a_way_the_kit_does_not_know(
    tmp_path: Path,
) -> None:
    with pytest.raises(settings.BadSettingsFile, match="has to be sql or windows, not ntlm"):
        _load(tmp_path, WAREHOUSE + 'authentication = "ntlm"\n')


def test_a_domain_line_in_the_warehouse_section_is_refused_naming_it(tmp_path: Path) -> None:
    with pytest.raises(settings.BadSettingsFile, match="warehouse.domain"):
        _load(tmp_path, WAREHOUSE + 'domain = "EXAMPLE"\n')


def test_a_line_the_warehouse_section_does_not_have_is_refused_naming_it(tmp_path: Path) -> None:
    with pytest.raises(settings.BadSettingsFile, match="warehouse.host"):
        _load(tmp_path, WAREHOUSE + 'host = "db-host"\n')


@pytest.mark.parametrize("line", ["server", "cm_database"])
def test_the_warehouse_commands_need_the_server_and_the_cm_database(
    tmp_path: Path, line: str
) -> None:
    lines = {"server": "db-host", "cm_database": "CM"}
    del lines[line]
    text = BASE + "[warehouse]\n" + "".join(f'{k} = "{v}"\n' for k, v in lines.items())
    with pytest.raises(settings.SettingMissing, match=f"warehouse.{line}"):
        _load(tmp_path, text).require_warehouse()


def test_a_sql_sign_in_is_refused_without_a_user(tmp_path: Path) -> None:
    with pytest.raises(settings.SettingMissing, match="warehouse.user"):
        _load(tmp_path, WAREHOUSE + 'authentication = "sql"\n').require_warehouse()


def test_a_windows_sign_in_needs_no_user(tmp_path: Path) -> None:
    _load(tmp_path, WAREHOUSE + 'authentication = "windows"\n').require_warehouse()


@pytest.mark.parametrize("port", ['"1433"', "0", "65536", "true"])
def test_a_warehouse_port_that_is_not_a_port_number_is_refused(tmp_path: Path, port: str) -> None:
    with pytest.raises(settings.BadSettingsFile, match="warehouse.port"):
        _load(tmp_path, WAREHOUSE + f"port = {port}\n")


@pytest.mark.parametrize("port", [1, 65535])
def test_the_lowest_and_highest_port_numbers_are_accepted(tmp_path: Path, port: int) -> None:
    assert _load(tmp_path, WAREHOUSE + f"port = {port}\n").warehouse_port == port


def test_parse_of_a_files_text_gives_what_load_gives(tmp_path: Path) -> None:
    path = write_workspace(tmp_path, FULL)
    assert settings.parse(FULL, path) == settings.load(tmp_path)


def test_parse_names_the_path_it_was_given_in_its_message(tmp_path: Path) -> None:
    path = tmp_path / "settings.toml"
    with pytest.raises(settings.BadSettingsFile, match=f"Settings file {path} is not valid TOML"):
        settings.parse("[workspace\n", path)


START = {"name": "Demo", "network": "east"}
TRACKED = {**START, "collection": "http://server/DefaultCollection", "project": "Demo-Project"}
CODED = {**TRACKED, "repository": "Demo-Repo", "integration_branch": "DevMaster"}


def test_start_text_with_the_name_and_network_alone_gives_the_workspace_section_alone() -> None:
    assert settings.start_text(START) == '[workspace]\nname = "Demo"\nnetwork = "east"\n'


def test_start_text_adds_work_tracking_with_the_token_variable_only_where_given() -> None:
    text = settings.start_text(TRACKED)
    assert "[work_tracking]\n" in text
    assert 'collection = "http://server/DefaultCollection"\nproject = "Demo-Project"\n' in text
    assert "token_variable" not in text
    given = settings.start_text({**TRACKED, "token_variable": "ADO_PAT"})
    assert 'project = "Demo-Project"\ntoken_variable = "ADO_PAT"\n' in given
    assert "[code]" not in given


def test_start_text_adds_code_with_the_repository_and_integration_branch() -> None:
    text = settings.start_text(CODED)
    assert text.endswith('[code]\nrepository = "Demo-Repo"\nintegration_branch = "DevMaster"\n')


@pytest.mark.parametrize(
    "values", [START, TRACKED, {**TRACKED, "token_variable": "ADO_PAT"}, CODED]
)
def test_parse_of_start_text_gives_back_each_value_given(
    tmp_path: Path, values: dict[str, str]
) -> None:
    read = settings.parse(settings.start_text(values), tmp_path / "settings.toml")
    for line, value in values.items():
        assert getattr(read, line) == value


def test_start_text_keeps_a_quotation_mark_and_a_backslash_as_typed(tmp_path: Path) -> None:
    values = {**TRACKED, "project": 'A "quoted" \\ project'}
    read = settings.parse(settings.start_text(values), tmp_path / "settings.toml")
    assert read.project == 'A "quoted" \\ project'


def test_write_start_writes_utf8_with_no_byte_order_mark_and_newline_ends(tmp_path: Path) -> None:
    text = settings.start_text({**START, "name": "Démo"})
    path = settings.write_start(tmp_path, text)
    assert path == tmp_path / "settings.toml"
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" not in raw
    assert raw.decode("utf-8") == text


def test_write_start_refuses_where_the_settings_file_exists(tmp_path: Path) -> None:
    write_workspace(tmp_path, MINIMAL)
    with pytest.raises(settings.SettingsFileExists, match="settings.toml"):
        settings.write_start(tmp_path, settings.start_text(START))
    assert (tmp_path / "settings.toml").read_text() == MINIMAL


def test_the_document_section_names_the_current_contract(tmp_path: Path) -> None:
    write_workspace(tmp_path, MINIMAL + '\n[document]\ncontract = " FAKE-26D2047 "\n')
    assert settings.load(tmp_path).document_contract == "FAKE-26D2047"
    write_workspace(tmp_path, MINIMAL)
    assert settings.load(tmp_path).document_contract == ""
    write_workspace(tmp_path, MINIMAL + '\n[document]\norder = "1"\n')
    with pytest.raises(settings.BadSettingsFile, match="no line document.order"):
        settings.load(tmp_path)


CODE = BASE + '[code]\nrepository = "Workspace"\nintegration_branch = "DevMaster"\n'


def test_with_no_further_repositories_the_repositories_are_the_code_sections_alone(
    tmp_path: Path,
) -> None:
    assert _load(tmp_path, CODE).repositories() == [("Workspace", "DevMaster")]


def test_the_repositories_are_the_code_sections_first_then_each_further_one_in_the_files_order(
    tmp_path: Path,
) -> None:
    more = CODE + '\n[code.repositories]\n"History" = "line-a"\n"Tools" = "main"\n'
    assert _load(tmp_path, more).repositories() == [
        ("Workspace", "DevMaster"),
        ("History", "line-a"),
        ("Tools", "main"),
    ]


def test_a_further_repository_on_the_code_sections_branch_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    twice = CODE + '\n[code.repositories]\n"History" = "DevMaster"\n'
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file names the integration branch DevMaster twice; "
        "give each repository a branch of its own$",
    ):
        _load(tmp_path, twice)


def test_two_further_repositories_on_one_branch_are_refused_naming_it(tmp_path: Path) -> None:
    twice = CODE + '\n[code.repositories]\n"History" = "line-a"\n"Tools" = "line-a"\n'
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file names the integration branch line-a twice; "
        "give each repository a branch of its own$",
    ):
        _load(tmp_path, twice)


def test_a_further_repository_with_the_code_sections_name_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    twice = CODE + '\n[code.repositories]\n"Workspace" = "line-a"\n'
    with pytest.raises(
        settings.BadSettingsFile, match="^Settings file names the repository Workspace twice$"
    ):
        _load(tmp_path, twice)


def test_a_repository_named_again_in_other_capitals_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    twice = CODE + '\n[code.repositories]\n"workspace" = "line-a"\n'
    with pytest.raises(
        settings.BadSettingsFile, match="^Settings file names the repository workspace twice$"
    ):
        _load(tmp_path, twice)


def test_two_further_repositories_differing_in_capitals_are_refused_naming_the_second(
    tmp_path: Path,
) -> None:
    twice = CODE + '\n[code.repositories]\n"History" = "line-a"\n"history" = "line-b"\n'
    with pytest.raises(
        settings.BadSettingsFile, match="^Settings file names the repository history twice$"
    ):
        _load(tmp_path, twice)


def test_branch_of_finds_a_repository_in_other_capitals_and_none_for_one_unnamed(
    tmp_path: Path,
) -> None:
    s = _load(tmp_path, CODE + '\n[code.repositories]\n"History" = "line-a"\n')
    found = [s.branch_of(name) for name in ("WORKSPACE", "history", "History", "Tools")]
    assert found == ["DevMaster", "line-a", "line-a", None]


def test_a_repository_name_is_matched_folding_the_letters_a_to_z_alone(tmp_path: Path) -> None:
    s = _load(tmp_path, CODE + '\n[code.repositories]\n"ärger" = "line-a"\n')
    assert [s.branch_of(name) for name in ("ÄRGER", "äRGER")] == [None, "line-a"]


MORE = CODE + '\n[code.repositories]\n"History" = "line-a"\n"Tools" = "main"\n'


def test_as_code_with_no_name_or_the_code_sections_returns_the_settings_as_they_are(
    tmp_path: Path,
) -> None:
    s = _load(tmp_path, MORE)
    assert s.as_code(None) is s
    assert s.as_code("WORKSPACE") is s


def test_as_code_puts_a_further_repository_in_the_code_sections_place(tmp_path: Path) -> None:
    s = _load(tmp_path, MORE).as_code("history")
    assert (s.repository, s.integration_branch) == ("History", "line-a")
    assert s.repositories() == [
        ("History", "line-a"),
        ("Workspace", "DevMaster"),
        ("Tools", "main"),
    ]


def test_as_code_refuses_a_repository_the_settings_file_does_not_name(tmp_path: Path) -> None:
    with pytest.raises(
        settings.SettingMissing,
        match="^Settings file names no repository Nope; give code.repository or a name under"
        " code.repositories$",
    ):
        _load(tmp_path, MORE).as_code("Nope")


def test_chosen_is_the_option_then_the_builds_repository_then_none() -> None:
    build = {"TF_BUILD": "True", "BUILD_REPOSITORY_NAME": "History"}
    assert settings.chosen("Tools", build) == "Tools"
    assert settings.chosen(None, build) == "History"
    assert settings.chosen(None, {"BUILD_REPOSITORY_NAME": "History"}) is None
    assert settings.chosen(None, {"TF_BUILD": "True"}) is None


BUILDS = MORE + '\n[policies]\nbuild = "Workspace build"\n\n[policies.builds]\n'


def test_policies_builds_name_a_further_repositorys_pipeline_and_build_is_the_rest(
    tmp_path: Path,
) -> None:
    p = _load(tmp_path, BUILDS + '"history" = "History build"\n').require_policies()
    assert p.builds == {"History": "History build"}
    found = [p.build_of(name) for name in ("HISTORY", "Tools", "Workspace")]
    assert found == ["History build", "Workspace build", "Workspace build"]


def test_policies_builds_refuse_a_repository_the_code_section_does_not_name(
    tmp_path: Path,
) -> None:
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file policies.builds names the repository Nope, which neither code"
        " section names$",
    ):
        _load(tmp_path, BUILDS + '"Nope" = "Nope build"\n')


def test_policies_builds_refuse_a_pipeline_not_in_quotation_marks_or_with_angle_brackets(
    tmp_path: Path,
) -> None:
    with pytest.raises(settings.BadSettingsFile, match="policies.builds has to"):
        _load(tmp_path, BUILDS + '"History" = 3\n')
    with pytest.raises(settings.BadSettingsFile, match="angle brackets"):
        _load(tmp_path, BUILDS + '"History" = "<pipeline>"\n')


def test_warehouse_rebuildable_is_true_or_false_and_false_when_left_out(tmp_path: Path) -> None:
    assert _load(tmp_path, WAREHOUSE).warehouse_rebuildable is False
    assert _load(tmp_path, WAREHOUSE + "rebuildable = true\n").warehouse_rebuildable is True
    with pytest.raises(settings.BadSettingsFile, match="warehouse.rebuildable"):
        _load(tmp_path, WAREHOUSE + 'rebuildable = "yes"\n')


def test_warehouse_rebuild_user_and_its_password_variable_are_read(tmp_path: Path) -> None:
    s = _load(tmp_path, WAREHOUSE)
    assert (s.warehouse_rebuild_user, s.warehouse_rebuild_password_variable) == (
        "",
        "CM_WAREHOUSE_REBUILD_PASSWORD",
    )
    s = _load(tmp_path, WAREHOUSE + 'rebuild_user = "rebuilder"\nrebuild_password_variable = "R"\n')
    assert (s.warehouse_rebuild_user, s.warehouse_rebuild_password_variable) == ("rebuilder", "R")


POLICIES = BASE + '[policies]\nbuild = "pull request build"\n'


def test_a_settings_file_with_no_policies_section_states_no_policies(tmp_path: Path) -> None:
    assert _load(tmp_path, BASE).policies is None


def test_the_policies_lines_take_the_values_the_kit_relies_on_where_absent(
    tmp_path: Path,
) -> None:
    p = _load(tmp_path, POLICIES).policies
    assert p == settings.Policies(build="pull request build")
    assert (
        p.minimum_approver_count,
        p.creator_vote_counts,
        p.reset_on_source_push,
        p.block_last_pusher_vote,
        p.merge_strategy,
        p.required_reviewers,
    ) == (1, False, True, True, {}, [])


def test_the_policies_lines_read_the_values_the_settings_file_gives(tmp_path: Path) -> None:
    p = _load(
        tmp_path,
        POLICIES
        + "minimum_approver_count = 2\ncreator_vote_counts = true\n"
        + "reset_on_source_push = false\nblock_last_pusher_vote = false\n"
        + "allow_squash = true\nallow_rebase = false\n"
        + '[[policies.required_reviewers]]\ngroup = "Team Leads"\n'
        + '[[policies.required_reviewers]]\ngroup = "Database Administrators"\n'
        + 'filename_patterns = ["/database/*"]\n',
    ).policies
    assert p is not None
    assert (p.minimum_approver_count, p.creator_vote_counts) == (2, True)
    assert (p.reset_on_source_push, p.block_last_pusher_vote) == (False, False)
    assert p.merge_strategy == {"allowSquash": True, "allowRebase": False}
    assert p.required_reviewers == [
        settings.RequiredReviewer("Team Leads"),
        settings.RequiredReviewer("Database Administrators", ("/database/*",)),
    ]


@pytest.mark.parametrize(
    ("lines", "named"),
    [
        ("reviewers = 1\n", "policies.reviewers"),
        ("minimum_approver_count = true\n", "policies.minimum_approver_count"),
        ("creator_vote_counts = 1\n", "policies.creator_vote_counts"),
        ('allow_squash = "yes"\n', "policies.allow_squash"),
        ("[[policies.required_reviewers]]\nfilename_patterns = []\n", "group"),
        ('[[policies.required_reviewers]]\ngroup = "A"\nteam = "B"\n', "team"),
    ],
)
def test_a_policies_line_the_kit_does_not_know_or_of_the_wrong_kind_is_refused(
    tmp_path: Path, lines: str, named: str
) -> None:
    with pytest.raises(settings.BadSettingsFile, match=named):
        _load(tmp_path, POLICIES + lines)


def test_the_policies_are_required_by_the_check_with_their_build(tmp_path: Path) -> None:
    with pytest.raises(settings.SettingMissing, match="names no policies section"):
        _load(tmp_path, BASE).require_policies()
    with pytest.raises(settings.SettingMissing, match="names no policies.build"):
        _load(tmp_path, BASE + "[policies]\nallow_squash = true\n").require_policies()
    assert _load(tmp_path, POLICIES).require_policies().build == "pull request build"


def test_a_policies_value_left_with_its_angle_brackets_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings.BadSettingsFile, match="policies.build still has its angle"):
        _load(tmp_path, BASE + '[policies]\nbuild = "<pipeline>"\n')
    with pytest.raises(settings.BadSettingsFile, match="required_reviewers still has its angle"):
        _load(tmp_path, POLICIES + '[[policies.required_reviewers]]\ngroup = "<group>"\n')


@pytest.mark.parametrize(
    ("text", "named"),
    [
        ("policies = 1\n" + BASE, "policies has to be a section"),
        (BASE + "[policies]\nbuild = 3\n", "policies.build has to be text"),
        (
            BASE + '[policies]\nbuild = "b"\nrequired_reviewers = ["Leads"]\n',
            "has to be written as",
        ),
        (
            BASE + '[policies]\nbuild = "b"\n[[policies.required_reviewers]]\ngroup = "A"\n'
            'filename_patterns = "/db/*"\n',
            "filename_patterns has to be a list",
        ),
    ],
)
def test_a_policies_value_of_the_wrong_shape_is_refused_naming_it(
    tmp_path: Path, text: str, named: str
) -> None:
    with pytest.raises(settings.BadSettingsFile, match=named):
        _load(tmp_path, text)


def test_the_design_document_field_reads_the_value_given_and_is_empty_where_absent(
    tmp_path: Path,
) -> None:
    assert _load(tmp_path, BASE).design_document_field == ""
    tracking = '[work_tracking]\ndesign_document_field = "Custom.DesignDocument"\n'
    assert _load(tmp_path, BASE + tracking).design_document_field == "Custom.DesignDocument"


def test_the_points_and_severity_fields_read_the_values_given_or_their_defaults(
    tmp_path: Path,
) -> None:
    found = _load(tmp_path, BASE)
    assert found.story_points_field == "Microsoft.VSTS.Scheduling.StoryPoints"
    assert found.severity_field == "Microsoft.VSTS.Common.Severity"
    tracking = (
        '[work_tracking]\nstory_points_field = "Custom.Points"\nseverity_field = "Custom.Sev"\n'
    )
    given = _load(tmp_path, BASE + tracking)
    assert (given.story_points_field, given.severity_field) == ("Custom.Points", "Custom.Sev")


def test_the_defect_types_read_the_list_given_or_the_bug(tmp_path: Path) -> None:
    assert _load(tmp_path, BASE).defect_types == ["Bug"]
    tracking = '[work_tracking]\ndefect_types = ["Bug", "Defect"]\n'
    assert _load(tmp_path, BASE + tracking).defect_types == ["Bug", "Defect"]


def test_the_planned_increment_field_and_the_increments_are_read_with_their_defaults(
    tmp_path: Path,
) -> None:
    found = _load(tmp_path, BASE)
    assert (found.planned_increment_field, found.increments) == (
        "Custom.PlannedProgramIncrement",
        {},
    )
    tracking = (
        '[work_tracking]\nplanned_increment_field = "Custom.PI"\n'
        '[work_tracking.increments]\n"PI-1" = "Demo\\\\PI 1"\n'
    )
    given = _load(tmp_path, BASE + tracking)
    assert given.planned_increment_field == "Custom.PI"
    assert given.increments == {"PI-1": "Demo\\PI 1"}


def test_the_problem_fields_read_the_names_given_or_their_defaults(tmp_path: Path) -> None:
    found = _load(tmp_path, BASE)
    assert (found.cause_field, found.board_priority_field, found.found_in_release_field) == (
        "Custom.Cause",
        "Custom.BoardPriority",
        "Custom.FoundInRelease",
    )
    tracking = (
        '[work_tracking]\ncause_field = "Custom.Why"\nboard_priority_field = "Custom.Rank"\n'
        'found_in_release_field = "Custom.Seen"\n'
    )
    given = _load(tmp_path, BASE + tracking)
    assert (given.cause_field, given.board_priority_field, given.found_in_release_field) == (
        "Custom.Why",
        "Custom.Rank",
        "Custom.Seen",
    )


def test_the_change_type_field_is_the_field_the_category_field_maps_to(tmp_path: Path) -> None:
    assert _load(tmp_path, BASE).change_type_field == ""
    intake = '[intake]\ncategory_field = "CR Type"\n[intake.fields]\n"CR Type" = "Custom.CRType"\n'
    assert _load(tmp_path, BASE + intake).change_type_field == "Custom.CRType"


def test_the_code_clone_reads_the_folder_given_and_is_empty_where_absent(tmp_path: Path) -> None:
    code = '[code]\nrepository = "Example"\nintegration_branch = "develop"\n'
    assert _load(tmp_path, BASE + code).code_clone == ""
    assert (
        _load(tmp_path, BASE + code + 'clone = "C:/work/example"\n').code_clone == "C:/work/example"
    )


TRACKED_FILES = (
    BASE
    + '[tracked_files]\nfolders = ["src", "db/"]\ngenerated = ["_sql.1.ada", "*.designer.cs"]\n'
    + '[tracked_files.languages]\n"Python" = [".py"]\n"SQL" = [".sql", ".ddl"]\n'
)


def test_the_tracked_files_section_reads_its_folders_patterns_and_languages(tmp_path: Path) -> None:
    assert _load(tmp_path, BASE).tracked_files is None
    tracked = _load(tmp_path, TRACKED_FILES).tracked_files
    assert tracked == settings.TrackedFiles(
        folders=("src", "db"),
        generated=("_sql.1.ada", "*.designer.cs"),
        languages={"Python": (".py",), "SQL": (".sql", ".ddl")},
    )


@pytest.mark.parametrize(
    ("text", "named"),
    [
        (BASE + '[tracked_files]\nfolders = "src"\n', "tracked_files.folders"),
        (BASE + "[tracked_files]\ngenerated = [1]\n", "tracked_files.generated"),
        (BASE + '[tracked_files.languages]\n"Python" = ".py"\n', "tracked_files.languages.Python"),
        (BASE + "[tracked_files]\nlanguage = []\n", "tracked_files.language"),
    ],
)
def test_a_tracked_files_value_of_the_wrong_kind_is_refused_naming_it(
    tmp_path: Path, text: str, named: str
) -> None:
    with pytest.raises(settings.BadSettingsFile, match=named):
        _load(tmp_path, text)


@pytest.mark.parametrize(
    ("text", "named"),
    [
        (BASE + '[tracked_files]\nfolders = [""]\n', "tracked_files.folders has an empty folder"),
        (BASE + '[tracked_files.languages]\n"C#" = ["cs"]\n', 'extension "cs" has no dot'),
    ],
)
def test_a_tracked_files_value_the_report_could_never_match_is_refused(
    tmp_path: Path, text: str, named: str
) -> None:
    with pytest.raises(settings.BadSettingsFile, match=named):
        _load(tmp_path, text)


def test_a_tracked_folder_written_from_the_dot_is_read_from_the_top(tmp_path: Path) -> None:
    tracked = _load(tmp_path, BASE + '[tracked_files]\nfolders = ["./src", "/db"]\n').tracked_files
    assert tracked is not None and tracked.folders == ("src", "db")


def test_the_intake_categories_map_each_cr_type_to_er_or_dr(tmp_path: Path) -> None:
    assert _load(tmp_path, BASE).categories == {}
    lines = '[intake.categories]\n"ER Perfective" = "ER"\n"DR Preventative" = "dr"\n'
    assert _load(tmp_path, BASE + lines).categories == {
        "ER Perfective": "ER",
        "DR Preventative": "DR",
    }


def test_a_category_other_than_er_or_dr_is_refused_naming_the_line(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile, match='intake.categories."Study" has to be ER or DR'
    ):
        _load(tmp_path, BASE + '[intake.categories]\n"Study" = "Other"\n')


def test_a_manual_powershell_section_gives_the_values_for_powershell_blocks(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "office"\n'
        '[manual]\nkit-env = "/home/me/kit"\n[manual.powershell]\nkit-env = "C:\\\\kit"\n'
    )
    found = settings.load(tmp_path)
    assert found.manual == {"kit-env": "/home/me/kit"}
    assert found.manual_powershell == {"kit-env": "C:\\kit"}


def test_the_change_types_line_takes_feature_where_absent_and_the_types_it_names(
    tmp_path: Path,
) -> None:
    assert _load(tmp_path, BASE).change_types == ("Feature",)
    named = _load(
        tmp_path, BASE + '[work_tracking]\nchange_types = ["Feature", "Change Request"]\n'
    )
    assert named.change_types == ("Feature", "Change Request")


def test_the_release_leave_out_table_names_the_pages_a_kind_does_not_take(tmp_path: Path) -> None:
    s = _load(
        tmp_path,
        BASE
        + "[release.leave_out]\n"
        + 'Engineering = ["Record And Verify Media", "Build The Delivery Bundle"]\n',
    )
    assert s.release_leave_out == {
        "Engineering": ["Record And Verify Media", "Build The Delivery Bundle"]
    }


def test_the_blocking_levels_line_is_read(tmp_path: Path) -> None:
    s = _load(tmp_path, BASE + '[release]\nblocking_levels = ["error"]\n')
    assert s.release_blocking_levels == ["error"]


def test_the_approver_group_is_product_owners_where_the_line_is_absent(tmp_path: Path) -> None:
    s = _load(tmp_path, BASE)
    assert s.approver_group == "Product Owners"


def test_the_approver_group_reads_the_group_the_line_names(tmp_path: Path) -> None:
    s = _load(tmp_path, BASE + '[work_tracking]\napprover_group = "Feature Approvers"\n')
    assert s.approver_group == "Feature Approvers"


def test_a_further_repository_in_the_code_sections_place_has_no_release_branch(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n'
        '[code]\nrepository = "Main"\nintegration_branch = "DevMaster"\n'
        'release_branch = "main"\n[code.repositories]\n"Other" = "OtherMaster"\n'
    )
    found = settings.load(tmp_path)
    assert found.as_code("Other").release_branch == ""
    assert found.as_code("Main").release_branch == "main"


def test_the_svd_section_and_the_problem_fields(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n'
        '[svd]\nsections_folder = "svd"\nsystem = "PLN"\nmarkings = "CUI"\n'
        'prepared_for = "The customer"\nprepared_by = "The team, 1 Main St"\n'
        'distribution = "Distribution D"\nfields = ["LUM_Version", "SRS Rev"]\n'
        'tailored_out = ["3.4"]\n'
    )
    found = settings.load(tmp_path)
    assert (found.svd_sections_folder, found.svd_title, found.svd_system) == (
        "svd",
        "Software Version Description",
        "PLN",
    )
    assert (found.svd_fields, found.svd_tailored_out) == (["LUM_Version", "SRS Rev"], ["3.4"])
    assert (found.svd_markings, found.svd_distribution) == ("CUI", "Distribution D")
    assert (found.proposed_fix_field, found.workaround_field) == (
        "Microsoft.VSTS.CMMI.ProposedFix",
        "Custom.Workaround",
    )
