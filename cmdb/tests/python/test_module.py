"""The cmdb module of cm: cm cmdb and the cmdb command give the same result for each command."""

import contextlib
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmdbkit import cli

COMMANDS = [
    ["resume"],
    ["records", "check"],
    ["--json", "records", "check"],
    ["model", "check"],
    ["model", "mapping"],
    ["records", "measures"],
    ["tables", "script"],
]


@pytest.fixture
def workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Path:
    """A CMDB workspace that cmdb start made, with no server reachable."""
    for name in ("CMDB_WORKSPACE", "CMDB_PASSWORD", "CM_WORKSPACE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("COLUMNS", "100")
    folder = tmp_path / "cmdb-workspace"
    assert cli.main(["start", str(folder)]) == 0
    capsys.readouterr()
    return folder


@pytest.mark.parametrize("words", COMMANDS, ids=[" ".join(c) for c in COMMANDS])
def test_cm_cmdb_and_cmdb_give_the_same_output_and_exit_code(
    words: list[str], workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli as cm

    alias = cli.main(["--workspace", str(workspace), *words])
    alias_out, alias_err = capsys.readouterr()
    module = cm.main(["cmdb", "--workspace", str(workspace), *words])
    module_out, module_err = capsys.readouterr()
    assert (module, module_out, module_err) == (alias, alias_out, alias_err)


def _helps() -> list[list[str]]:
    nouns = cli.parser()._subparsers._group_actions[0].choices  # type: ignore[union-attr]
    found = []
    for noun, parser in nouns.items():
        found.append([noun])
        for action in parser._actions:
            if action.__class__.__name__ == "_SubParsersAction":
                found += [[noun, verb] for verb in action.choices]
    return found


@pytest.mark.parametrize("words", _helps(), ids=lambda w: " ".join(w) or "(module)")
def test_each_noun_and_verb_has_the_same_help_in_cm_cmdb(
    words: list[str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli as cm

    monkeypatch.setenv("COLUMNS", "100")
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    with contextlib.suppress(SystemExit):
        cli.main([*words, "--help"])
    alias = capsys.readouterr().out
    with contextlib.suppress(SystemExit):
        cm.main(["cmdb", *words, "--help"])
    module = capsys.readouterr().out.replace("cm cmdb", "cmdb")
    # argparse indents a wrapped usage line under the program's name, which is longer in cm
    assert " ".join(module.split()) == " ".join(alias.split())


def test_cm_cmdb_help_lists_each_noun_with_its_help(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli as cm

    monkeypatch.setenv("COLUMNS", "100")
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    with contextlib.suppress(SystemExit):
        cm.main(["cmdb", "--help"])
    shown = " ".join(capsys.readouterr().out.split())
    nouns = cli.parser()._subparsers._group_actions[0]  # type: ignore[union-attr]
    for action in nouns._choices_actions:
        assert f"{action.dest} {' '.join((action.help or '').split())}" in shown


HOLD = (
    "import sys, time\n"
    "from pathlib import Path\n"
    "from kitcore.lock import WorkspaceLock\n"
    "with WorkspaceLock(Path(sys.argv[1]), shared=sys.argv[2] == 'shared'):\n"
    "    print('held', flush=True)\n"
    "    time.sleep(60)\n"
)


@contextlib.contextmanager
def held(path: Path, shared: bool = False) -> Iterator[None]:
    """Hold the lock file from another run, as a second command would, until the block ends."""
    mode = "shared" if shared else "alone"
    run = subprocess.Popen(
        [sys.executable, "-c", HOLD, str(path), mode], stdout=subprocess.PIPE, text=True
    )
    try:
        assert run.stdout is not None and run.stdout.readline().strip() == "held"
        yield
    finally:
        run.kill()
        run.wait()


def _lock(workspace: Path) -> Path:
    from cmkit import workspace as cm_workspace

    return cm_workspace.lock_file(workspace)


def test_a_writing_cm_cmdb_command_waits_then_gives_the_lock_message(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli as cm

    monkeypatch.setattr(cm, "LOCK_WAIT", 0.3)
    with held(_lock(workspace)):
        assert cm.main(["cmdb", "--workspace", str(workspace), "model", "upgrade"]) == 2
    err = capsys.readouterr().err
    assert "is in use by another run" in err and str(workspace) in err


def test_a_reading_cm_cmdb_command_shares_the_lock_with_another_reader(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit import cli as cm

    monkeypatch.setattr(cm, "LOCK_WAIT", 0.3)
    with held(_lock(workspace), shared=True):
        assert cm.main(["cmdb", "--workspace", str(workspace), "records", "check"]) == 0


def test_a_reading_cm_cmdb_command_waits_for_a_writer(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli as cm

    monkeypatch.setattr(cm, "LOCK_WAIT", 0.3)
    with held(_lock(workspace)):
        assert cm.main(["cmdb", "--workspace", str(workspace), "records", "check"]) == 2
    assert "is in use by another run" in capsys.readouterr().err


def test_the_cmdb_alias_takes_the_same_lock(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmdbkit import commands

    assert commands.lock_file(workspace) == _lock(workspace)
    monkeypatch.setattr(cli, "LOCK_WAIT", 0.3)
    with held(_lock(workspace)):
        assert cli.main(["--workspace", str(workspace), "model", "upgrade"]) == 2
    assert "is in use by another run" in capsys.readouterr().err


def test_cm_cmdb_start_locks_no_folder_that_is_no_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli as cm

    for name in ("CMDB_WORKSPACE", "CM_WORKSPACE"):
        monkeypatch.delenv(name, raising=False)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert cm.main(["cmdb", "start", str(tmp_path / "new")]) == 0
    assert list(elsewhere.iterdir()) == []


def test_a_writing_cm_cmdb_command_waits_for_a_reader(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli as cm

    monkeypatch.setattr(cm, "LOCK_WAIT", 0.3)
    with held(_lock(workspace), shared=True):
        assert cm.main(["cmdb", "--workspace", str(workspace), "model", "upgrade"]) == 2
    assert "is in use by another run" in capsys.readouterr().err
