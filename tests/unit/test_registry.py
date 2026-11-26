"""The module registry: each module brings its commands, and a handler is imported to run it."""

import argparse
import contextlib
import io
import json
import os
import re
import subprocess
import sys
from importlib.metadata import entry_points
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli, extensions, layers

NOUNS = (
    "record",
    "change",
    "release",
    "intake",
    "project",
    "pipeline",
    "governance",
    "install",
    "document",
    "excerpt",
    "transfer",
    "service",
    "warehouse",
    "status",
    "workspace",
    "settings",
)

COMMANDS = """
NAME = "{name}"
HELP = "a demonstration module"
CM_KIT = ">=0.1"
LAYER = 4


def add_verbs(verbs):
    verbs.add_parser("hello", help="say hello")
    return {{"hello": "{package}_work:hello"}}
"""

WORK = """
def hello(args):
    return 0, "hello from {package}"
"""


def installed(folder: Path, monkeypatch: pytest.MonkeyPatch, package: str, name: str) -> None:
    """Put a package on the path whose commands module names its handler as a string."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{package}.py").write_text(COMMANDS.format(name=name, package=package))
    (folder / f"{package}_work.py").write_text(WORK.format(package=package))
    info = folder / f"{package}-1.0.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {package}\nVersion: 1.0.0\n")
    (info / "entry_points.txt").write_text(f"[cm.modules]\n{name} = {package}\n")
    monkeypatch.syspath_prepend(str(folder))
    for module in (package, f"{package}_work"):
        monkeypatch.delitem(sys.modules, module, raising=False)


@pytest.fixture(autouse=True)
def fresh() -> object:
    yield
    extensions.load()


def test_the_help_lists_every_module(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    shown = capsys.readouterr().out
    assert [noun for noun in NOUNS if f"cm {noun} " not in shown] == []


def test_a_verb_s_handler_named_as_text_is_imported_only_when_it_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed(tmp_path, monkeypatch, "cmdemo", "demo")
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    assert "cm demo hello" in capsys.readouterr().out
    assert "cmdemo_work" not in sys.modules
    assert cli.main(["--workspace", str(tmp_path), "demo", "hello"]) == 0
    assert capsys.readouterr().out.strip() == "hello from cmdemo"


def test_two_packages_with_one_module_name_are_both_left_out_and_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed(tmp_path / "one", monkeypatch, "cmdemo", "demo")
    installed(tmp_path / "two", monkeypatch, "cmother", "demo")
    names = [module.name for module in extensions.load()]
    err = capsys.readouterr().err
    assert "demo" not in names
    assert "cmdemo" in err and "cmother" in err


def test_a_noun_no_module_gives_is_refused_with_the_modules_listed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as refused:
        cli.main(["no-such-module", "list"])
    err = capsys.readouterr().err
    assert refused.value.code == 2
    assert "no-such-module" in err and all(noun in err for noun in NOUNS)


def test_each_of_the_kit_s_modules_is_registered_with_its_layer() -> None:
    registered = {entry.name: entry for entry in entry_points(group=extensions.GROUP)}
    missing = [noun for noun in NOUNS if noun not in registered]
    assert missing == []
    wrong = [
        noun
        for noun in NOUNS
        if getattr(registered[noun].load(), "LAYER", None) != layers.LAYERS.get(noun, 0)
    ]
    assert wrong == []


def test_the_help_imports_each_commands_module_and_no_handler() -> None:
    shown = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, contextlib, io\n"
            "from cmkit import cli\n"
            "with contextlib.suppress(SystemExit), contextlib.redirect_stdout(io.StringIO()):\n"
            "    cli.main(['--help'])\n"
            "print('\\n'.join(sorted(m for m in sys.modules if m.startswith('cmkit.'))))\n",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    core = {unit for unit, layer in layers.LAYERS.items() if layer == 0}
    holders = {name.removesuffix(".commands") for name in shown if name.endswith(".commands")}
    handlers = [
        name
        for name in shown
        if not name.endswith(".commands")
        and name not in holders
        and name != "cmkit.cli"
        and name.split(".")[1] not in core
    ]
    assert handlers == []


HELP = Path(__file__).parent.parent / "fixtures" / "help"


def _shown(argv: list[str], monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv("COLUMNS", "100")
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    out = io.StringIO()
    with contextlib.suppress(SystemExit), contextlib.redirect_stdout(out):
        cli.main(argv)
    return out.getvalue()


MOVED = sorted(path.stem for path in HELP.glob("*.json") if path.stem != "commands")
VERB_HELP = {
    noun: json.loads((HELP / f"{noun}.json").read_text(encoding="utf-8")) for noun in MOVED
}


@pytest.mark.parametrize(
    ("noun", "verb"), [(noun, verb) for noun in MOVED for verb in sorted(VERB_HELP[noun])]
)
def test_each_moved_verb_s_help_is_the_one_before_the_move(
    noun: str, verb: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    argv = [noun, "--help"] if verb == "(module)" else [noun, verb, "--help"]
    assert _shown(argv, monkeypatch) == VERB_HELP[noun][verb]


@pytest.mark.usefixtures("kit_alone")
def test_the_help_lists_the_commands_it_listed_before_the_move(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    shown = _shown(["--help"], monkeypatch).split("commands:\n", 1)[1]
    lines = sorted(
        re.sub(r"\s{2,}", "  ", line.strip()) for line in shown.splitlines() if line.strip()
    )
    assert lines == json.loads((HELP / "commands.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("noun", MOVED)
def test_each_moved_module_brings_its_own_verbs_named_as_text(noun: str) -> None:
    entry = next(e for e in entry_points(group=extensions.GROUP) if e.name == noun)
    handlers = entry.load().add_verbs(argparse.ArgumentParser().add_subparsers())
    assert sorted(handlers) == sorted(verb for verb in VERB_HELP[noun] if verb != "(module)")
    beside = entry.value.removesuffix("commands") + "handlers:"
    assert all(handler.startswith(beside) for handler in handlers.values())


def test_the_command_line_holds_the_options_the_dispatch_and_the_errors_alone() -> None:
    lines = Path(cli.__file__).read_text(encoding="utf-8").splitlines()
    assert len(lines) < 300


def test_a_command_imports_its_own_module_and_no_other() -> None:
    ran = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, contextlib, io\n"
            "from cmkit import cli\n"
            "with contextlib.redirect_stdout(io.StringIO()):\n"
            "    cli.main(['record', 'types'])\n"
            "print('\\n'.join(sorted(m for m in sys.modules if m.startswith('cmkit.'))))\n",
        ],
        capture_output=True,
        text=True,
        check=False,
        env={k: v for k, v in os.environ.items() if k != "CM_WORKSPACE"},
    )
    assert ran.returncode == 0, ran.stderr
    shown = ran.stdout.split()
    others = sorted(
        {name.split(".")[1] for name in shown}
        - {"record", "cli"}
        - {unit for unit, layer in layers.LAYERS.items() if layer <= 1}
    )
    assert others == []


def test_the_kit_reads_the_installed_packages_entry_points_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[object] = []

    def counted(**group: Any) -> Any:
        calls.append(group)
        return entry_points(**group)

    monkeypatch.setattr("cmkit.extensions.entry_points", counted)
    extensions.load()
    assert len(calls) == 1


OWN = """
from pathlib import Path

NAME = "own"
HELP = "a module with a workspace of its own"
CM_KIT = ">=0.1"


def add_options(noun):
    noun.add_argument("--place", default=".")


def add_verbs(verbs):
    verbs.add_parser("hello", help="say where")
    return {"hello": "cmown_work:hello"}


def folder(args):
    return Path(args.place)
"""


def installed_own(folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Put a package on the path whose module adds options and keeps a workspace of its own."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cmown.py").write_text(OWN)
    (folder / "cmown_work.py").write_text("def hello(args):\n    return 0, f'at {args.place}'\n")
    info = folder / "cmown-1.0.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: cmown\nVersion: 1.0.0\n")
    (info / "entry_points.txt").write_text(
        "[cm.modules]\nown = cmown\n\n[cm.workspaces]\nown = cmown:folder\n"
    )
    monkeypatch.syspath_prepend(str(folder))
    for module in ("cmown", "cmown_work"):
        monkeypatch.delitem(sys.modules, module, raising=False)


def test_a_module_with_add_options_gets_its_noun_s_options(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed_own(tmp_path / "packages", monkeypatch)
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    assert cli.main(["own", "--place", str(tmp_path), "hello"]) == 0
    assert capsys.readouterr().out.strip() == f"at {tmp_path}"


def test_a_noun_with_a_workspace_of_its_own_makes_no_cm_workspace_choice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed_own(tmp_path / "packages", monkeypatch)
    here, other = tmp_path / "here", tmp_path / "other"
    for folder in (here, other):
        folder.mkdir()
        (folder / "settings.toml").write_text("", encoding="utf-8")
    monkeypatch.chdir(here)
    monkeypatch.setenv("CM_WORKSPACE", str(other))
    monkeypatch.delenv("TF_BUILD", raising=False)
    assert cli.main(["record", "status"]) == 2
    assert "CM_WORKSPACE names" in capsys.readouterr().err
    assert cli.main(["own", "--place", str(here), "hello"]) == 0
    assert capsys.readouterr().out.strip() == f"at {here}"


def test_a_noun_with_a_workspace_of_its_own_is_not_run_by_the_pinned_kit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from kitcore import pin as kitpin

    from cmkit import pin as pin_module

    installed_own(tmp_path / "packages", monkeypatch)
    monkeypatch.delenv(pin_module.PINNED_RUN, raising=False)
    monkeypatch.setattr(pin_module, "pin_of", lambda folder: kitpin.Pin(pin_module.KIT, "0.0.1"))
    assert pin_module.dispatch(["--workspace", str(tmp_path), "record", "types"]) == 2
    assert pin_module.dispatch(["own", "--place", str(tmp_path), "hello"]) is None


def test_a_noun_with_a_workspace_of_its_own_locks_its_own_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit import workspace as workspace_module

    installed_own(tmp_path / "packages", monkeypatch)
    place = tmp_path / "place"
    place.mkdir()
    taken: list[Path] = []

    class Lock:
        def __init__(self, path: Path, **options: Any) -> None:
            taken.append(path)

        def __enter__(self) -> None:
            return None

        def __exit__(self, *gone: object) -> None:
            return None

    monkeypatch.setattr(cli, "WorkspaceLock", Lock)
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    assert cli.main(["own", "--place", str(place), "hello"]) == 0
    assert taken == [workspace_module.lock_file(place)]


@pytest.mark.usefixtures("kit_alone")
def test_cm_cmdb_with_the_cmdb_module_not_installed_names_the_wheel_to_install(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert cli.main(["cmdb", "resume"]) == 2
    assert capsys.readouterr().err.strip() == (
        "The CMDB module is not installed. Install the cmdb-kit wheel of this release from the"
        " kit's wheel folder."
    )
