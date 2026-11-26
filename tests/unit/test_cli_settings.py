from pathlib import Path

import pytest

from cmkit import cli, settings_handlers
from tests.unit.settings_samples import SINGLE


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
    monkeypatch.setattr(settings_handlers, "SettingsClient", Server)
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
    assert "default: C:\\cm\\evidence" in out


def test_settings_split_is_no_command_any_more(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(SINGLE)
    with pytest.raises(SystemExit) as stopped:
        cli.main(["--workspace", str(tmp_path), "settings", "split"])
    assert stopped.value.code == 2
