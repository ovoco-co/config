"""Every command the parser offers parses its own help and exits cleanly."""

import argparse

import pytest

from cmkit import cli


def _commands(parser: argparse.ArgumentParser, words: list[str]) -> list[list[str]]:
    """Return the words of each command under the parser, leaves and branches alike."""
    found = [words] if words else []
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, child in action.choices.items():
                found += _commands(child, [*words, name])
    return found


COMMANDS = _commands(cli._parser(), [])


def test_every_module_is_listed() -> None:
    modules = {words[0] for words in COMMANDS}
    assert {"record", "change", "pipeline", "release", "warehouse", "status"} <= modules


@pytest.mark.parametrize("words", COMMANDS, ids=" ".join)
def test_help_parses(words: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        cli.main([*words, "--help"])
    assert stopped.value.code == 0
    assert "usage: cm" in capsys.readouterr().out


def test_no_command_prints_help_and_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main([]) == 2
    assert "cm needs a command" in capsys.readouterr().err


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.main(["--version"])
    assert capsys.readouterr().out.startswith("cm ")
