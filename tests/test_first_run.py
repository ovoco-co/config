"""The first run in an empty folder: start writes the settings and the store, and the reads work."""

import tomllib
from pathlib import Path

import pytest

from cmkit import cli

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


def test_start_writes_settings_and_store(isolated: Path) -> None:
    assert cli.main(START) == 0
    settings = tomllib.loads((isolated / "settings.toml").read_text(encoding="utf-8"))
    assert settings["work_tracking"]["collection"] == "https://ado.example/DefaultCollection"
    assert settings["work_tracking"]["token_variable"] == "CM_TOKEN"
    assert settings["code"]["repositories"]["app"]["integration_branch"] == "develop"
    assert (isolated / "record.db").is_file()
    assert (isolated / "workspace.toml").is_file()


def test_status_counts_an_empty_store(isolated: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(START)
    capsys.readouterr()
    assert cli.main(["record", "status"]) == 0
    assert "work_item" in capsys.readouterr().out


def test_change_list_says_what_it_needs_first(capsys: pytest.CaptureFixture[str]) -> None:
    # the commits are in the CM database now, so the first thing a new workspace lacks is the
    # setting that names it (Phase 7 gives that setting a clearer section of its own)
    cli.main(START)
    capsys.readouterr()
    assert cli.main(["change", "list"]) == 2
    assert "warehouse.server" in capsys.readouterr().err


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
    assert cli.main(["--workspace", str(isolated), "record", "status"]) == 0
    assert not (elsewhere / "record.db").exists()


def test_start_ends_with_the_next_steps(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(START) == 0
    out = capsys.readouterr().out
    assert "Next: set CM_TOKEN" in out
    assert "cm record load work-items" in out
    assert "manual" not in out


def test_a_manual_section_is_refused(isolated: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (isolated / "settings.toml").write_text(
        'format = 1\n[workspace]\nname = "x"\nnetwork = "local"\n[manual]\nkit-env = "C:/x"\n',
        encoding="utf-8",
    )
    assert cli.main(["record", "create"]) == 2
    assert "manual" in capsys.readouterr().err


def test_a_new_store_needs_no_upgrade(capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(["record", "start"])
    capsys.readouterr()
    assert cli.main(["workspace", "upgrade", "--dry-run"]) == 0
    assert "format 1, the latest; nothing to upgrade" in capsys.readouterr().out
