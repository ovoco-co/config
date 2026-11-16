from pathlib import Path

import pytest

from cmkit import cli
from tests.unit.test_settings_split import SINGLE


def test_split_dry_run_shows_the_files_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE)
    code = cli.main(["--workspace", str(tmp_path), "settings", "split", "--dry-run"])
    out = capsys.readouterr().out
    assert code == 0
    assert "settings.toml" in out and "cm-local.toml" in out
    assert "Data-Viewer/cm-repository.toml" in out
    assert "Pull requests:" in out
    assert not (tmp_path / "output").exists()


def test_split_writes_under_the_output_folder_and_keeps_the_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE)
    assert cli.main(["--workspace", str(tmp_path), "settings", "split"]) == 0
    folder = tmp_path / "output" / "settings-split"
    assert (folder / "settings.toml").is_file()
    assert (folder / "cm-local.toml").is_file()
    assert (folder / "Route-Planner" / "cm-repository.toml").is_file()
    assert (tmp_path / "settings.toml").read_text() == SINGLE
    first = (folder / "settings.toml").read_text()
    assert cli.main(["--workspace", str(tmp_path), "settings", "split"]) == 0
    assert (folder / "settings.toml").read_text() == first


def test_split_of_one_repository_writes_its_file_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE)
    code = cli.main(
        ["--workspace", str(tmp_path), "settings", "split", "--repository", "Data-Viewer"]
    )
    assert code == 0
    folder = tmp_path / "output" / "settings-split"
    assert (folder / "Data-Viewer" / "cm-repository.toml").is_file()
    assert not (folder / "Route-Planner").exists()


def test_split_of_the_apps_file_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "settings.toml").write_text('[repositories.A]\nproject = "P"\n')
    assert cli.main(["--workspace", str(tmp_path), "settings", "split"]) == 2
    assert "already the app's file" in capsys.readouterr().err


def test_show_of_a_single_file_names_its_layout(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE)
    code = cli.main(
        ["--workspace", str(tmp_path), "settings", "show", "--repository", "Data-Viewer"]
    )
    assert code == 0
    assert "Layout: single file" in capsys.readouterr().out


def test_show_of_a_repository_the_file_lacks_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE)
    code = cli.main(["--workspace", str(tmp_path), "settings", "show", "--repository", "Other"])
    assert code == 2


def test_check_of_a_single_settings_file_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE)
    assert cli.main(["--workspace", str(tmp_path), "settings", "check"]) == 2
    assert "app's settings file" in capsys.readouterr().err


def test_check_reads_the_server_and_shows_each_fault(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.unit.test_settings_check import FakeServer
    from tests.unit.test_settings_join import APP

    class Server(FakeServer):
        def __init__(self, collection: str, token: str) -> None:
            super().__init__()

    (tmp_path / "settings.toml").write_text(APP)
    monkeypatch.setenv("CM_TOKEN", "t")
    monkeypatch.setattr(cli, "SettingsClient", Server)
    code = cli.main(["--workspace", str(tmp_path), "settings", "check"])
    out = capsys.readouterr().out
    assert code == 1
    assert "Not checked" in out and "Unexpected repository" in out
    assert "Evidence:" in out


def test_template_with_compliance_prints_the_stage_with_the_evidence_store(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE)
    assert cli.main(["--workspace", str(tmp_path), "pipeline", "template", "--compliance"]) == 0
    out = capsys.readouterr().out
    assert "stages:" in out
    assert "evidenceRoot: C:\\cm\\evidence" in out


def test_split_writes_under_the_configured_output_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE + '\n[output]\nfolder = "reports"\n')
    assert cli.main(["--workspace", str(tmp_path), "settings", "split"]) == 0
    assert (tmp_path / "reports" / "settings-split" / "settings.toml").is_file()
    assert not (tmp_path / "output").exists()
