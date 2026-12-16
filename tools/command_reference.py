"""Write the manual's command reference from the command line parser itself.

Run it with the kit installed, with every module you want listed (cmdb-kit, cm-kit-platform):

    python tools/command_reference.py docs/manual/reference/commands.md

With --check it writes nothing and exits 1 if the page differs from what the parser gives.
"""

import argparse
import difflib
import os
import sys
from pathlib import Path

HEADER = """# Command reference

Every `cm` command with its arguments and options. This page is generated from the command
line parser by `tools/command_reference.py`; don't edit it by hand. Regenerate it after a change
to any command's arguments.

Every command also takes the global options before the module name:

| Option | Meaning |
| --- | --- |
| `--workspace <folder>` | The workspace folder. Default: `CM_WORKSPACE`, else the current folder. |
| `--json` | Print results as JSON. |
| `--project <name>` | Report on one project's repositories and work items only. |
| `--version` | Print the kit's version. |
"""


def _cell(text: str) -> str:
    """Return text safe inside a Markdown table cell."""
    return " ".join(text.split()).replace("|", "\\|")


def _subparsers(parser: argparse.ArgumentParser) -> argparse._SubParsersAction | None:  # type: ignore[type-arg]
    """Return the parser's subcommands action, or None where it has none."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action
    return None


def _helps(sub: argparse._SubParsersAction) -> dict[str, str]:  # type: ignore[type-arg]
    """Return each subcommand's one-line help."""
    return {choice.dest: choice.help or "" for choice in sub._choices_actions}


def _arguments(parser: argparse.ArgumentParser) -> list[str]:
    """Return the table rows of a command's arguments and options."""
    rows = []
    for action in parser._actions:
        if isinstance(action, (argparse._HelpAction, argparse._SubParsersAction)):
            continue
        if action.option_strings:
            name = ", ".join(f"`{o}`" for o in action.option_strings)
            if action.nargs != 0:
                metavar = action.metavar or action.dest.upper()
                name += f" `<{str(metavar).lower().replace('_', '-')}>`"
            kind = "required" if action.required else "option"
        else:
            name = f"`<{str(action.metavar or action.dest).replace('_', '-')}>`"
            kind = "optional" if action.nargs in ("?", "*") else "required"
        text = action.help or ""
        if action.choices and not isinstance(action.choices, dict):
            text += f" One of: {', '.join(f'`{c}`' for c in action.choices)}."
        default = action.default
        if action.option_strings and default not in (None, False, [], argparse.SUPPRESS):
            text += f" Default: `{default}`."
        rows.append(f"| {name} | {kind} | {_cell(text)} |")
    return rows


def _command(words: list[str], parser: argparse.ArgumentParser, help_text: str) -> list[str]:
    """Return the section of one command, and of each of its own subcommands."""
    lines = [f"### `cm {' '.join(words)}`", ""]
    if help_text:
        lines += [help_text[0].upper() + help_text[1:] + ".", ""]
    usage = " ".join(parser.format_usage().split())
    lines += ["```text", usage.removeprefix("usage: "), "```", ""]
    rows = _arguments(parser)
    if rows:
        lines += ["| Argument | Kind | Meaning |", "| --- | --- | --- |", *rows, ""]
    sub = _subparsers(parser)
    if sub is not None:
        helps = _helps(sub)
        for name, child in sub.choices.items():
            lines += _command([*words, name], child, helps.get(name, ""))
    return lines


def page() -> str:
    """Return the whole reference page."""
    os.environ["CM_WORKSPACE"] = ""
    from cmkit import cli

    parser = cli._parser()
    modules = _subparsers(parser)
    assert modules is not None
    helps = _helps(modules)
    lines = [HEADER, "## Modules", ""]
    lines += [f"- [`{name}`](#{name}): {helps.get(name, '')}" for name in modules.choices]
    lines.append("")
    for name, module in modules.choices.items():
        lines += [f"## {name}", "", (helps.get(name, "") or name).capitalize() + ".", ""]
        verbs = _subparsers(module)
        if verbs is None:
            continue
        verb_helps = _helps(verbs)
        for verb, child in verbs.choices.items():
            lines += _command([name, verb], child, verb_helps.get(verb, ""))
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str]) -> int:
    """Write or check the page named in the arguments."""
    options = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    options.add_argument("page", type=Path)
    options.add_argument("--check", action="store_true")
    args = options.parse_args(argv)
    made = page()
    if args.check:
        held = args.page.read_text(encoding="utf-8") if args.page.is_file() else ""
        if held != made:
            print(
                f"{args.page} differs from the parser; run tools/command_reference.py",
                file=sys.stderr,
            )
            diff = difflib.unified_diff(
                held.splitlines(), made.splitlines(), "held", "parser", lineterm="", n=1
            )
            print("\n".join(list(diff)[:60]), file=sys.stderr)
            return 1
        return 0
    args.page.parent.mkdir(parents=True, exist_ok=True)
    args.page.write_text(made, encoding="utf-8", newline="\n")
    print(f"Wrote {args.page}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
