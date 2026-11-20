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


def test_the_fill_writes_one_manual_and_no_copy_for_each_repository(tmp_path: Path) -> None:
    report, out = _built(tmp_path)
    assert not (out / "repositories").exists()
    assert sorted(p.name for p in out.iterdir()) == ["Manual.md"]
    assert "Each repository's copy" not in manual.text(report)
    assert "Folder: " + str(out) in manual.text(report)


def test_a_fill_removes_the_copies_an_earlier_version_wrote(tmp_path: Path) -> None:
    _, out = _built(tmp_path)
    earlier = out / "repositories" / "Tools" / "Manual.md"
    earlier.parent.mkdir(parents=True)
    earlier.write_text("# Manual\n")
    manual.build(settings_module.load(tmp_path / "workspace"), tmp_path / "docs")
    assert not (out / "repositories").exists()
    assert (out / "Manual.md").is_file()
