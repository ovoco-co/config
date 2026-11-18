from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.errors import Failure
from tests.unit.test_settings_join import APP, DATA_VIEWER


class FakeClient:
    def __init__(self, collection: str, token: str) -> None:
        self.collection = collection
        self.token = token

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None:
        assert path == "/cm-repository.toml"
        return DATA_VIEWER if repository_id == "Data-Viewer" else None


def test_the_command_reads_the_joined_settings_through_the_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "settings.toml").write_text(APP)
    monkeypatch.setenv("CM_TOKEN", "t")
    monkeypatch.setattr(cli, "SettingsClient", FakeClient)
    found = cli.joined_settings(tmp_path, None)
    assert found.layout == "joined"
    assert found.repository_lines["Data-Viewer"].approvers == ("Data-Viewer Leads",)


def test_the_command_needs_the_token_for_the_joined_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "settings.toml").write_text(APP)
    monkeypatch.delenv("CM_TOKEN", raising=False)
    with pytest.raises(
        Failure,
        match=r"^Environment variable CM_TOKEN is not set\. The kit reads each repository's"
        r" cm-repository\.toml from the server, so each command needs a token with Code \(Read\)$",
    ):
        cli.joined_settings(tmp_path, None)


def test_a_single_settings_file_is_read_as_before(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "A"\nnetwork = "b"\n')
    assert cli.joined_settings(tmp_path, None).layout == "single"


def test_a_build_on_a_single_file_shows_the_warning_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "A"\nnetwork = "b"\n')
    monkeypatch.setenv("TF_BUILD", "True")
    monkeypatch.setattr(cli, "_WARNED", [])
    cli.joined_settings(tmp_path, None)
    cli.joined_settings(tmp_path, None)
    err = capsys.readouterr().err
    assert err.count("Settings Split on Workspaces") == 1
    assert "cm settings split" not in err


def test_settings_unread_from_the_server_is_a_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Refusing(FakeClient):
        def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None:
            raise settings.BadSettingsFile("no")

    (tmp_path / "settings.toml").write_text(APP)
    monkeypatch.setenv("CM_TOKEN", "t")
    monkeypatch.setattr(cli, "SettingsClient", Refusing)
    with pytest.raises(Failure, match="not read"):
        cli.joined_settings(tmp_path, None)
