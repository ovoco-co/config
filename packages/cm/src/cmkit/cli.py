"""The command: parses arguments, calls one function per verb, prints the result."""

import argparse
import os
import sqlite3
import sys
from contextlib import AbstractContextManager, nullcontext
from pathlib import Path
from typing import Any

from kitcore.lock import WorkspaceLock
from kitcore.messages import message_of

from cmkit import (
    __version__,
    api,
    extensions,
    layout,
    settings,
)
from cmkit import pin as pin_module
from cmkit import scope as scope_module
from cmkit.database import records
from cmkit.errors import Failure

DESCRIPTION = (
    "cm keeps the configuration management record from the systems developers already use."
)


NOUNS = (
    "record",
    "intake",
    "change",
    "settings",
    "workspace",
    "pipeline",
    "release",
    "install",
    "document",
    "transfer",
    "excerpt",
    "service",
    "governance",
    "status",
    "project",
    "warehouse",
    "database",
)


def _commands_text(order: list[str], listed: dict[str, list[tuple[str, str]]]) -> str:
    """Return the help's command list, each module's lines together, in the modules' order."""
    lines = [line for noun in order for line in listed.get(noun, [])]
    width = max(len(name) for name, _ in lines)
    return "\n".join(["commands:"] + [f"  cm {name.ljust(width)}  {text}" for name, text in lines])


class _Parser(argparse.ArgumentParser):
    """A parser that takes each option by its whole name alone, as the pinned run reads it."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs["allow_abbrev"] = False
        super().__init__(*args, **kwargs)


def _parser(typed: str | None = None) -> argparse.ArgumentParser:
    """Return the parser, with the typed module's verbs, or every module's where none is typed."""
    parser = _Parser(
        prog="cm",
        description=DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"cm {__version__}")
    parser.add_argument(
        "--workspace", help="the workspace folder; default CM_WORKSPACE or the current folder"
    )
    parser.add_argument("--json", action="store_true", help="print results as JSON")
    parser.add_argument(
        "--project",
        dest="scope_project",
        help="report on one project's repositories and work items alone",
    )
    nouns = parser.add_subparsers(dest="noun", metavar="<module>")
    _add_packages(parser, nouns, typed)
    return parser


def _add_packages(parser: argparse.ArgumentParser, nouns: Any, typed: str | None) -> None:
    """Add each module the registry gives, the kit's own and other packages', with its verbs."""
    others = extensions.load(only=typed)
    listed: dict[str, list[tuple[str, str]]] = {}
    for module in [*extensions.KIT_MODULES, *others]:
        shown = module.help if module.own else f"{module.help} ({module.package} {module.version})"
        noun = nouns.add_parser(module.name, help=shown)
        if hasattr(module.found, "add_options"):
            module.found.add_options(noun)
        verbs = noun.add_subparsers(dest="verb", metavar="<verb>", required=True)
        handlers = module.found.add_verbs(verbs)
        helps = {action.dest: action.help or "" for action in verbs._choices_actions}
        for verb, handler in handlers.items():
            verbs.choices[verb].set_defaults(handler=extensions.handler(handler))
        listed[module.name] = [
            (_command_words(module.name, v, verbs.choices[v]), helps.get(v, "")) for v in handlers
        ]
    _in_order(nouns)
    parser.epilog = _commands_text(list(nouns.choices), listed)


def _command_words(noun: str, verb: str, parser: argparse.ArgumentParser) -> str:
    """Return the command as cm --help lists it: the noun, the verb, and each argument's name."""
    words = [noun, verb]
    for action in parser._actions:
        if action.option_strings or isinstance(action, argparse._SubParsersAction):
            continue
        name = action.metavar if isinstance(action.metavar, str) else action.dest
        name = name if name.startswith("<") else f"<{name.replace('_', '-')}>"
        words.append(f"[{name}]" if action.nargs in ("?", "*") else name)
    return " ".join(words)


def _loaded() -> set[str]:
    """Return the noun of each module the registry gave this command."""
    return {module.name for module in (*extensions.KIT_MODULES, *extensions.LOADED)}


def _in_order(nouns: Any) -> None:
    """Put the modules in the order of NOUNS, with any other package's after them by name."""
    place = {noun: at for at, noun in enumerate(NOUNS)}

    def key(name: str) -> tuple[int, str]:
        return place.get(name, len(NOUNS)), name

    nouns._choices_actions.sort(key=lambda action: key(action.dest))
    ordered = sorted(nouns.choices.items(), key=lambda item: key(item[0]))
    nouns.choices.clear()
    nouns.choices.update(ordered)


def _surrogate(word: str) -> bool:
    """Return whether the word has a byte the terminal could not turn into text."""
    return any(0xD800 <= ord(c) <= 0xDFFF for c in word)


def _blank(argv: list[str]) -> str | None:
    """Return what was given a blank value, an option by its name or an argument, or None."""
    for at, word in enumerate(argv):
        name, equals, value = word.partition("=")
        if name.startswith("--") and equals and not value.strip():
            return name
        if not word.strip():
            before = argv[at - 1] if at else ""
            return before if before.startswith("--") and "=" not in before else "An argument"
    return None


LOCK_WAIT = 30.0


def _workspace_lock(args: argparse.Namespace) -> AbstractContextManager[object]:
    """Take the workspace lock shared while a command runs in a folder with a store.

    cm workspace upgrade takes the lock alone itself, so it starts when no command runs.
    """
    if (args.noun, args.verb) == ("workspace", "upgrade"):
        return nullcontext()
    folder = settings.workspace_folder(args.workspace)
    if not layout.store(folder).is_file():
        return nullcontext()
    # a module whose command writes, such as the CMDB module's records load, takes the lock alone
    module = next(
        (m.found for m in (*extensions.KIT_MODULES, *extensions.LOADED) if m.name == args.noun),
        None,
    )
    shared = module.shared(args) if module is not None and hasattr(module, "shared") else True
    return WorkspaceLock(layout.lock_file(folder), timeout=LOCK_WAIT, shared=shared)


def main(argv: list[str] | None = None) -> int:
    """Run the kit and return its exit code."""
    typed = list(sys.argv[1:] if argv is None else argv)
    option, words = pin_module.workspace_option(typed)
    choice = None
    if words:
        choice = settings.workspace_choice(option, os.environ, Path.cwd())
    if choice is not None and choice.refusal:
        print(choice.refusal, file=sys.stderr)
        return 2
    pinned = pin_module.dispatch(typed)
    if pinned is not None:
        return pinned
    parser = _parser(words[0] if words else None)
    if words and words[0] in extensions.ABSENT and words[0] not in _loaded():
        print(extensions.ABSENT[words[0]], file=sys.stderr)
        return 2
    args = parser.parse_args(argv)
    if not args.noun or not args.verb:
        parser.print_help()
        print("cm needs a command, such as cm record status", file=sys.stderr)
        return 2
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    if any(not word.isprintable() or _surrogate(word) for word in typed):
        print("An argument is not text the kit can read", file=sys.stderr)
        return 2
    blank = _blank(typed)
    if blank:
        print(f"{blank} needs a value", file=sys.stderr)
        return 2
    choice = choice or settings.workspace_choice(args.workspace, os.environ, Path.cwd())
    if choice.refusal:
        print(choice.refusal, file=sys.stderr)
        return 2
    args.workspace = str(choice.folder)
    if choice.source == "variable":
        print(f"workspace: {choice.folder}, from CM_WORKSPACE", file=sys.stderr)
    args.cm = main
    try:
        # the composition root: every command gets the CM database's records, opened only if
        # the command reads any (docs/architecture/phase-9-system-of-record.md)
        found = records.SqlServerRecords(lambda: api.settings_of(args))
        with _workspace_lock(args), records.using(found):
            result: tuple[int, str] = args.handler(args)
    except Failure as error:
        print(error, file=sys.stderr)
        return 2
    except (sqlite3.Error, OSError) as error:
        print(f"Could not finish: {message_of(error)}", file=sys.stderr)
        return 2
    finally:
        scope_module.scope(None)
    code, text = result
    if text:
        print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
