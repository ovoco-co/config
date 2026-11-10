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
