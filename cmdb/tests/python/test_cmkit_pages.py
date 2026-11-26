import re
import shlex
from pathlib import Path

from cmdbkit import cli

ROOT = Path(__file__).resolve().parents[2]
# cm-kit's own manual, at the top of the repository this folder is part of.
DOCS = ROOT.parent / "docs"
# A command line, cm cmdb or the alias; a command named in a sentence's code span is not one.
LINE = re.compile(
    r"(?:^|[\s\\/])(?:cm\s+)?(?<!`cm )cmdb(?:\.exe)?\s+"
    r"(?P<args>(?:--workspace\s+\S+\s+)?[a-z][^|`\n]*)"
)


def commands(text: str) -> list[str]:
    """Return each cmdb command line in a page, its placeholders written as one word."""
    found = []
    for line in text.splitlines():
        for match in LINE.finditer(line):
            args = re.sub(r"<[^>]+>", "X", match.group("args")).strip()
            if args.split()[0] in cli.parser()._subparsers._group_actions[0].choices:  # type: ignore[union-attr]
                found.append(args)
            elif args.startswith("--workspace"):
                found.append(args)
    return found


def refused(lines: list[str]) -> list[str]:
    """Return each line the kit's command parser refuses."""
    bad = []
    for line in lines:
        try:
            cli.parser().parse_args(shlex.split(line))
        except SystemExit:
            bad.append(line)
    return bad


def test_a_command_with_an_option_the_kit_lacks_is_found() -> None:
    page = "Run it.\n\n```powershell\ncmdb records load --nope\ncmdb tables check\n```\n"
    assert refused(commands(page)) == ["records load --nope"]


def test_a_command_with_a_placeholder_and_a_workspace_is_read_whole() -> None:
    page = "```bash\n<cmdb-env>/bin/cmdb --workspace <cmdb-workspace-folder> tables apply\n```\n"
    assert commands(page) == ["--workspace X tables apply"]


PARTS = ("Installation", "Configuration", "Maintenance")


def test_each_cmdb_command_on_cm_kits_setup_and_upkeep_pages_is_one_the_kit_takes() -> None:
    lines = [
        line
        for part in PARTS
        for page in sorted((DOCS / part).glob("*.md"))
        for line in commands(page.read_text(encoding="utf-8"))
    ]
    assert lines
    assert refused(lines) == []


def test_a_cm_cmdb_command_line_is_read_and_one_named_in_a_sentence_is_not() -> None:
    page = "Run `cm cmdb records move` once.\n\n```bash\ncm cmdb records check\n```\n"
    assert commands(page) == ["records check"]
