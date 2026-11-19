from pathlib import Path

from cmkit import settings as settings_module
from cmkit.record import manual

SETTINGS = (
    '[workspace]\nname = "Demo"\nnetwork = "office"\n'
    '[code]\ndefault = "App"\n'
    '[code.repositories.App]\nintegration_branch = "develop"\nrelease_branch = "release"\n'
    'clone = "C:/projects/App"\nbuild = "App build"\n'
    '[code.repositories.Tools]\nintegration_branch = "trunk"\n'
    'clone = "C:/projects/Tools"\nbuild = "Tools build"\n'
)

PAGE = (
    "# Manual\n\nPowerShell:\n\n```powershell\n"
    "git -C <clone-folder> switch <integration-branch>\n"
    "cm pipeline create --repository <repository> --name <pipeline> --release <release-branch>\n"
    "```\n"
)


def _built(tmp_path: Path) -> tuple[manual.Report, Path]:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "settings.toml").write_text(SETTINGS)
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "core" / "docs").mkdir(parents=True)
    (docs / "Manual.md").write_text(PAGE)
    report = manual.build(settings_module.load(workspace), docs)
    return report, workspace / "output" / "manual"


def test_the_filled_copy_has_the_default_repositorys_values(tmp_path: Path) -> None:
    _, out = _built(tmp_path)
    filled = (out / "Manual.md").read_text()
    assert "git -C C:/projects/App switch develop" in filled
    assert 'cm pipeline create --repository App --name "App build" --release release' in filled


def test_each_other_repository_has_a_whole_copy_with_its_own_values(tmp_path: Path) -> None:
    _, out = _built(tmp_path)
    filled = (out / "repositories" / "Tools" / "Manual.md").read_text()
    assert "git -C C:/projects/Tools switch trunk" in filled
    assert 'cm pipeline create --repository Tools --name "Tools build"' in filled
    assert not (out / "repositories" / "App").exists()


def test_the_report_names_the_folder_of_each_repositorys_copy(tmp_path: Path) -> None:
    report, out = _built(tmp_path)
    shown = manual.text(report)
    assert f"Each repository's copy: Tools in {out / 'repositories' / 'Tools'}" in shown
    assert "Folder: " + str(out) in shown


def test_a_second_build_with_one_repository_removes_the_copies_of_the_others(
    tmp_path: Path,
) -> None:
    _, out = _built(tmp_path)
    workspace = tmp_path / "workspace"
    (workspace / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "office"\n'
        '[code.repositories.App]\nintegration_branch = "develop"\n'
    )
    report = manual.build(settings_module.load(workspace), tmp_path / "docs")
    assert not (out / "repositories").exists()
    assert "Each repository's copy" not in manual.text(report)


RECORDS = (
    "# Governance\n\nPowerShell:\n\n```powershell\n"
    "cm governance control <day> --by <name>\n"
    "cm governance decisions\n"
    "cm governance decisions --repository <repository>\n"
    "cm record load code\n"
    "```\n\nGit Bash:\n\n```bash\ncm change list | head\n```\n"
)


def _copies(tmp_path: Path, name: str = "Tools") -> tuple[str, str]:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    lines = SETTINGS.replace("[code.repositories.Tools]", f'[code.repositories."{name}"]')
    (workspace / "settings.toml").write_text(lines)
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "core" / "docs").mkdir(parents=True)
    (docs / "Manual.md").write_text(RECORDS)
    manual.build(settings_module.load(workspace), docs)
    out = workspace / "output" / "manual"
    other = out / "repositories" / name / "Manual.md"
    return (out / "Manual.md").read_text(), other.read_text()


def test_a_repositorys_copy_gives_its_name_to_each_command_that_records_for_one_repository(
    tmp_path: Path,
) -> None:
    default, other = _copies(tmp_path)
    assert "cm governance control --repository Tools <day> --by <name>" in other
    assert "cm governance decisions --repository Tools\n" in other
    assert other.count("cm governance decisions --repository Tools\n") == 2
    assert "cm change list --repository Tools | head" in other
    assert "cm record load code --repository" not in other
    assert "--repository Tools" not in default and "--repository App" not in default.replace(
        "cm governance decisions --repository App", ""
    )


def test_a_repository_name_with_a_space_is_given_as_one_quoted_word(tmp_path: Path) -> None:
    _, other = _copies(tmp_path, "Tool Set")
    assert 'cm governance decisions --repository "Tool Set"\n' in other


def test_each_command_the_copy_gives_a_repository_to_takes_the_option() -> None:
    import argparse

    from cmkit import cli

    takes = set()

    def walk(parser: argparse.ArgumentParser, path: tuple[str, ...]) -> None:
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                for name, sub in action.choices.items():
                    walk(sub, (*path, name))
            elif "--repository" in action.option_strings:
                takes.add(path)

    walk(cli._parser(), ())
    assert manual.REPOSITORY_COMMANDS <= takes
