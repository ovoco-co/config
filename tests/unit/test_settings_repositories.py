from pathlib import Path

import pytest

from cmkit import settings

BASE = '[workspace]\nname = "Demo"\nnetwork = "office"\n'

FOUR = (
    BASE
    + '[code]\ndefault = "Tools"\n'
    + '\n[code.repositories.Workspace]\nintegration_branch = "DevMaster"\n'
    + 'release_branch = "main"\nclone = "C:/projects/Workspace"\nbuild = "Workspace build"\n'
    + '\n[code.repositories.History]\nintegration_branch = "line-a"\n'
    + '\n[code.repositories.Tools]\nintegration_branch = "trunk"\nrelease_branch = "release"\n'
    + 'clone = "C:/projects/Tools"\nbuild = "Tools build"\n'
    + '\n[code.repositories.Docs]\nintegration_branch = "develop"\nbuild = "Docs build"\n'
)


def _load(folder: Path, body: str) -> settings.Settings:
    (folder / "settings.toml").write_text(body)
    return settings.load(folder)


def test_each_listed_repository_is_read_with_the_default_first_then_the_files_order(
    tmp_path: Path,
) -> None:
    assert _load(tmp_path, FOUR).repositories() == [
        ("Tools", "trunk"),
        ("Workspace", "DevMaster"),
        ("History", "line-a"),
        ("Docs", "develop"),
    ]


def test_the_default_repository_gives_the_lines_a_command_reads_without_repository(
    tmp_path: Path,
) -> None:
    s = _load(tmp_path, FOUR)
    assert (s.repository, s.integration_branch, s.release_branch, s.code_clone) == (
        "Tools",
        "trunk",
        "release",
        "C:/projects/Tools",
    )


def test_as_code_gives_each_repository_its_own_release_branch_and_clone(tmp_path: Path) -> None:
    s = _load(tmp_path, FOUR)
    found = [
        (r.repository, r.integration_branch, r.release_branch, r.code_clone)
        for r in (s.as_code("workspace"), s.as_code("History"), s.as_code("TOOLS"))
    ]
    assert found == [
        ("Workspace", "DevMaster", "main", "C:/projects/Workspace"),
        ("History", "line-a", "", ""),
        ("Tools", "trunk", "release", "C:/projects/Tools"),
    ]


def test_as_code_twice_gives_back_the_first_repositorys_own_lines(tmp_path: Path) -> None:
    s = _load(tmp_path, FOUR).as_code("Workspace").as_code("Tools")
    assert (s.repository, s.release_branch, s.code_clone) == (
        "Tools",
        "release",
        "C:/projects/Tools",
    )


def test_each_repositorys_build_line_names_its_pipeline_and_a_table_with_none_names_none(
    tmp_path: Path,
) -> None:
    p = _load(tmp_path, FOUR).require_policies()
    found = [p.build_of(name) for name in ("Tools", "workspace", "Docs", "History")]
    assert found == ["Tools build", "Workspace build", "Docs build", ""]


def test_the_build_lines_and_the_policies_section_read_together(tmp_path: Path) -> None:
    body = FOUR + "\n[policies]\nminimum_approver_count = 2\n"
    p = _load(tmp_path, body).require_policies()
    assert (p.minimum_approver_count, p.build, p.build_of("Docs")) == (
        2,
        "Tools build",
        "Docs build",
    )


def test_one_listed_repository_is_the_default_with_no_default_line(tmp_path: Path) -> None:
    body = BASE + '[code.repositories.Workspace]\nintegration_branch = "DevMaster"\n'
    s = _load(tmp_path, body)
    assert (s.repository, s.integration_branch, s.repositories()) == (
        "Workspace",
        "DevMaster",
        [("Workspace", "DevMaster")],
    )


def test_two_repositories_with_no_default_line_are_refused_naming_them(tmp_path: Path) -> None:
    body = FOUR.replace('default = "Tools"\n', "")
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file lists the repositories Workspace, History, Tools, and Docs and no"
        " code.default; name the one a command reads when --repository is left out$",
    ):
        _load(tmp_path, body)


def test_a_default_that_names_no_listed_repository_is_refused(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file code.default names Nope, which code.repositories does not list$",
    ):
        _load(tmp_path, FOUR.replace('default = "Tools"', 'default = "Nope"'))


def test_a_default_in_other_capitals_is_the_repository_as_its_table_spells_it(
    tmp_path: Path,
) -> None:
    s = _load(tmp_path, FOUR.replace('default = "Tools"', 'default = "tools"'))
    assert s.repository == "Tools"


def test_a_repository_table_with_no_integration_branch_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file names no code.repositories.History.integration_branch$",
    ):
        _load(tmp_path, FOUR.replace('integration_branch = "line-a"\n', 'clone = "C:/h"\n'))


def test_a_line_a_repository_table_does_not_have_is_refused_naming_it(tmp_path: Path) -> None:
    body = FOUR.replace(
        'integration_branch = "line-a"\n', 'integration_branch = "line-a"\nbranch = "x"\n'
    )
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file has no line code.repositories.History.branch$",
    ):
        _load(tmp_path, body)


def test_two_repositories_on_one_branch_are_refused_naming_it(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file names the integration branch trunk twice; "
        "give each repository a branch of its own$",
    ):
        _load(tmp_path, FOUR.replace('"line-a"', '"trunk"'))


def test_a_repository_named_again_in_other_capitals_is_refused_naming_it(tmp_path: Path) -> None:
    body = FOUR + '\n[code.repositories.history]\nintegration_branch = "line-b"\n'
    with pytest.raises(
        settings.BadSettingsFile, match="^Settings file names the repository history twice$"
    ):
        _load(tmp_path, body)


@pytest.mark.parametrize(
    "line", ['repository = "Workspace"', 'integration_branch = "DevMaster"', 'clone = "C:/w"']
)
def test_a_repository_table_beside_the_code_sections_own_repository_lines_is_refused(
    tmp_path: Path, line: str
) -> None:
    body = FOUR.replace('default = "Tools"\n', f'default = "Tools"\n{line}\n')
    with pytest.raises(
        settings.BadSettingsFile,
        match=f"^Settings file code.{line.split()[0]} is for a file that lists no repository"
        " tables; give each repository's lines in its table under code.repositories$",
    ):
        _load(tmp_path, body)


def test_a_policies_build_line_beside_the_repository_tables_is_refused(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file policies.build is for a file that lists no repository tables;"
        " give each repository's pipeline on the build line of its table under"
        " code.repositories$",
    ):
        _load(tmp_path, FOUR + '\n[policies]\nbuild = "Workspace build"\n')


def test_a_name_and_branch_line_beside_the_repository_tables_is_refused(tmp_path: Path) -> None:
    body = FOUR.replace(
        "\n[code.repositories.Workspace]",
        '\n[code.repositories]\n"Old" = "old"\n\n[code.repositories.Workspace]',
    )
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file code.repositories.Old has to be a table of the repository's"
        " lines, written \\[code.repositories.Old\\]$",
    ):
        _load(tmp_path, body)


def test_a_default_line_with_no_repository_tables_is_refused(tmp_path: Path) -> None:
    body = (
        BASE + '[code]\ndefault = "Workspace"\nrepository = "Workspace"\nintegration_branch = "D"\n'
    )
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file code.default names the default among the tables under"
        " code.repositories, and the file lists none$",
    ):
        _load(tmp_path, body)


def test_a_repository_tables_value_with_angle_brackets_is_refused(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile,
        match="^Settings file code.repositories.History.integration_branch still has its angle"
        " brackets; type your own value$",
    ):
        _load(tmp_path, FOUR.replace('"line-a"', '"<integration-branch>"'))


def test_a_default_repository_with_no_build_line_is_named_when_the_policies_are_read(
    tmp_path: Path,
) -> None:
    body = FOUR.replace(
        'clone = "C:/projects/Tools"\nbuild = "Tools build"\n', 'clone = "C:/projects/Tools"\n'
    )
    with pytest.raises(
        settings.SettingMissing,
        match="^Settings file names no code.repositories.Tools.build; name the pipeline that"
        " validates the repository's pull requests$",
    ):
        _load(tmp_path, body).require_policies()


def test_a_file_with_no_policies_names_the_section_to_add(tmp_path: Path) -> None:
    body = BASE + '[code.repositories.App]\nintegration_branch = "develop"\n'
    with pytest.raises(
        settings.SettingMissing,
        match="^Settings file names no policies section; state the policies the branch has to"
        " have. See Policies Section on Settings File$",
    ):
        _load(tmp_path, body).require_policies()
