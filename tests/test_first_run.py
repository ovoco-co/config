"""The first run in an empty folder: start writes the settings and the pin, and the reads work."""

import tomllib
from pathlib import Path

import pytest

from cmkit import cli, settings

START = [
    "record",
    "start",
    "--collection",
    "https://ado.example/DefaultCollection",
    "--project",
    "Example Project",
    "--token-variable",
    "CM_TOKEN",
    "--repository",
    "app=develop",
]


def test_start_dry_run_writes_nothing(isolated: Path) -> None:
    assert cli.main([*START, "--dry-run"]) == 0
    assert list(isolated.iterdir()) == []


def test_start_writes_settings_and_the_pin(isolated: Path) -> None:
    assert cli.main(START) == 0
    settings = tomllib.loads((isolated / "settings.toml").read_text(encoding="utf-8"))
    assert settings["work_tracking"]["collection"] == "https://ado.example/DefaultCollection"
    assert settings["work_tracking"]["token_variable"] == "CM_TOKEN"
    assert settings["settings"]["repository"] == "app"
    assert settings["repositories"]["app"] == {
        "project": "Example Project",
        "integration_branch": "develop",
    }
    assert (isolated / "workspace.toml").is_file()
    assert not (isolated / "record.db").exists()


def test_a_command_says_what_it_needs_first(capsys: pytest.CaptureFixture[str]) -> None:
    # every command reads each repository's file from the server, so the first thing a new
    # workspace lacks is the token
    cli.main(START)
    capsys.readouterr()
    assert cli.main(["change", "list"]) == 2
    said = capsys.readouterr().err
    assert "CM_TOKEN is not set" in said and "cm-repository.toml" in said


def test_load_without_a_token_names_where_it_looked(capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(START)
    capsys.readouterr()
    assert cli.main(["record", "load", "work-items", "--dry-run"]) == 2
    assert "CM_TOKEN is not set" in capsys.readouterr().err


def test_workspace_option_reads_another_folder(
    isolated: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    cli.main(START)
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    assert cli.main(["--workspace", str(isolated), "workspace", "upgrade", "--dry-run"]) == 0
    assert not (elsewhere / "workspace.toml").exists()


def test_start_ends_with_the_next_steps(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(START) == 0
    out = capsys.readouterr().out
    assert "Next: cm database settings --server <server>" in out
    assert "Then: set CM_TOKEN" in out
    assert "cm record load work-items" in out
    assert "manual" not in out


def test_start_with_no_repository_says_to_name_one(
    isolated: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["record", "start", "--name", "tutorial"]) == 2
    assert "Name a repository: --repository <name>=<integration-branch>" in capsys.readouterr().err
    assert not (isolated / "settings.toml").exists()
    assert cli.main(START) == 0
    capsys.readouterr()
    assert cli.main(["record", "start"]) == 2
    assert "is already started; give its repository again" in capsys.readouterr().err


def test_a_section_the_kit_has_not_is_refused(isolated: Path) -> None:
    body = (
        'format = 2\n[workspace]\nname = "x"\nnetwork = "local"\n[manual]\nkit-env = "C:/x"\n'
        '[settings]\nrepository = "app"\n'
        '[repositories.app]\nproject = "P"\nintegration_branch = "develop"\n'
    )
    with pytest.raises(settings.BadSettingsFile, match="no section manual"):
        settings.parse_app(body, isolated / "settings.toml")


def test_a_new_workspace_needs_no_upgrade(capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(START)
    capsys.readouterr()
    assert cli.main(["workspace", "upgrade", "--dry-run"]) == 0
    assert "nothing to upgrade" in capsys.readouterr().out
