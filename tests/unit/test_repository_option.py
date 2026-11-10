from pathlib import Path

import pytest

from cmkit import cli

SETTINGS = (
    '[workspace]\nname = "Demo"\nnetwork = "office"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Demo-Project"\n'
    '[code]\ndefault = "App"\n'
    '[code.repositories.App]\nintegration_branch = "develop"\n'
    '[code.repositories.Tools]\nintegration_branch = "trunk"\n'
)

COMMANDS = [
    ["record", "load", "files"],
    ["status", "reviews"],
    ["status", "lines"],
    ["intake", "create"],
]


@pytest.mark.parametrize("command", COMMANDS)
def test_a_command_that_reads_one_repository_refuses_a_repository_the_file_does_not_list(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: list[str]
) -> None:
    (tmp_path / "settings.toml").write_text(SETTINGS)
    code = cli.main(["--workspace", str(tmp_path), *command, "--repository", "Nope"])
    _, err = capsys.readouterr()
    assert code != 0
    assert "Settings file names no repository Nope" in err


@pytest.mark.parametrize("loader", ["work-items", "code", "tags"])
def test_the_loaders_that_read_each_repository_refuse_the_repository_option(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], loader: str
) -> None:
    (tmp_path / "settings.toml").write_text(SETTINGS)
    code = cli.main(["--workspace", str(tmp_path), "record", "load", loader, "--repository", "App"])
    _, err = capsys.readouterr()
    assert code != 0
    assert "--repository is for the files load; the other loads read each repository" in err
