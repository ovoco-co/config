"""Check the manual: its command blocks and its links (Phase 6, step 6.2).

    python tools/manual.py

A tutorial or how-to guide gives each command twice, in a `bash` block and in the
`powershell` block that follows it. Such a block is run by a test against SQL Server
(`tests/integration/test_manual_commands.py`), so it holds only what the test can run: blank
lines, comments, variables set (`export NAME=value`, `$env:NAME = "value"`) and `cm` commands,
one to a line. This checker fails where a block holds anything else, where a `bash` block has
no `powershell` twin saying the same, or where a link between the docs' pages leads nowhere.
A block meant to be read, not run, is fenced as `text`.
"""

import re
import shlex
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

TOP = Path(__file__).resolve().parents[1]
MANUAL = TOP / "docs" / "manual"
# The folders whose pages are run, and the pages whose links are checked.
RUN = ("tutorials", "how-to")
LINKED = (TOP / "docs", TOP / "README.md")
# The page that gives the variables every runnable page uses, with an example value of each.
VARIABLES = MANUAL / "tutorials" / "first-workspace.md"

FENCE = re.compile(r"^```(\w*)\s*$")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
EXPORT = re.compile(r"^export (\w+)=(.*)$")
SETTING = re.compile(r"^\$env:(\w+)\s*=\s*(.*)$")
EXITS = re.compile(r"^# exits (\d+)\b")


@dataclass(frozen=True)
class Block:
    """A fenced block of a page: its language, its first line's number, and its lines."""

    language: str
    line: int
    lines: tuple[str, ...]


def blocks_of(text: str) -> list[Block]:
    """Return the page's fenced blocks, in order."""
    found: list[Block] = []
    language, start, held = None, 0, []
    for number, line in enumerate(text.splitlines(), 1):
        fence = FENCE.match(line)
        if fence and language is None:
            language, start, held = fence.group(1), number, []
        elif line.strip() == "```" and language is not None:
            found.append(Block(language, start, tuple(held)))
            language = None
        elif language is not None:
            held.append(line)
    return found


def _unquoted(value: str) -> str:
    value = value.strip()
    return value[1:-1] if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'" else value


def statement(language: str, line: str) -> tuple[str, ...] | None:
    """Return what one runnable line says, the same for both shells, or None for a fault.

    Outcomes: a blank line or comment says nothing (an empty tuple), but `# exits <code>`, the
    exit code the next command means to have, says ("exits", code); a variable set says
    ("set", name, value); a `cm` command says ("cm", its words), with `$env:NAME` read as
    `$NAME`; anything else, or a line continued onto the next, is None.
    """
    text = line.strip()
    exits = EXITS.match(text)
    if exits:
        return ("exits", exits.group(1))
    if not text or text.startswith("#"):
        return ()
    if text.endswith(("\\", "`")):
        return None
    pattern = EXPORT if language == "bash" else SETTING
    setting = pattern.match(text)
    if setting:
        return ("set", setting.group(1), _unquoted(setting.group(2)))
    if text.startswith("cm "):
        return ("cm", text.replace("$env:", "$"))
    return None


def said(block: Block) -> list[tuple[str, ...]]:
    """Return the statements of a block, leaving out what says nothing."""
    return [s for s in (statement(block.language, line) for line in block.lines) if s]


def _name(page: Path) -> str:
    """Return a page's path from the repository's top, or its own path where it's outside."""
    return page.relative_to(TOP).as_posix() if page.is_relative_to(TOP) else page.as_posix()


def block_faults(page: Path) -> list[str]:
    """Return each fault of a runnable page's command blocks."""
    name = _name(page)
    blocks = blocks_of(page.read_text(encoding="utf-8"))
    faults = []
    for at, block in enumerate(blocks):
        if block.language not in ("bash", "powershell"):
            continue
        for offset, line in enumerate(block.lines, 1):
            if statement(block.language, line) is None:
                faults.append(f"{name}:{block.line + offset}: not runnable: {line.strip()}")
        if block.language == "bash":
            twin = blocks[at + 1] if at + 1 < len(blocks) else None
            if twin is None or twin.language != "powershell":
                faults.append(f"{name}:{block.line}: a bash block with no powershell block after")
            elif said(block) != said(twin):
                faults.append(f"{name}:{block.line}: the powershell block says otherwise")
        elif at == 0 or blocks[at - 1].language != "bash":
            faults.append(f"{name}:{block.line}: a powershell block with no bash block before")
    return faults


def slug(heading: str) -> str:
    """Return the anchor GitHub gives a heading."""
    text = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return text.replace(" ", "-")


def anchors(page: Path) -> set[str]:
    """Return the anchors of a page's headings, outside its fenced blocks."""
    found, fenced = set(), False
    for line in page.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("#"):
            found.add(slug(line.lstrip("#")))
    return found


def link_faults(page: Path) -> list[str]:
    """Return each link of a page that leads to no file, or to no heading of the page named."""
    name = _name(page)
    faults, fenced = [], False
    for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
            continue
        for target in [] if fenced else LINK.findall(line):
            if re.match(r"^[a-z]+:", target):
                continue
            path, _, anchor = target.partition("#")
            led = (page.parent / path).resolve() if path else page
            if not led.exists():
                faults.append(f"{name}:{number}: {target} leads to no file")
            elif anchor and led.suffix == ".md" and anchor not in anchors(led):
                faults.append(f"{name}:{number}: {target} leads to no heading")
    return faults


def pages(folders: tuple[str, ...] = RUN) -> list[Path]:
    """Return the manual's runnable pages, in name order."""
    return sorted(p for f in folders for p in (MANUAL / f).rglob("*.md"))


def linked_pages() -> list[Path]:
    """Return every page whose links are checked."""
    return sorted(
        p for place in LINKED for p in ([place] if place.is_file() else place.rglob("*.md"))
    )


def run_page(
    page: Path, environ: dict[str, str], main: Callable[[list[str]], int]
) -> list[tuple[str, int]]:
    """Run a page's bash blocks in order: set each variable, run each `cm` command.

    Each command's `$NAME` is read from the variables so far. Returns each command with 0 where
    it exited as the page means (0, or the code a `# exits <code>` line before it names), else
    1; the caller runs the page in the folder and environment it means.
    """
    ran = []
    meant = 0
    for block in blocks_of(page.read_text(encoding="utf-8")):
        if block.language != "bash":
            continue
        for found in said(block):
            if found[0] == "exits":
                meant = int(found[1])
            elif found[0] == "set":
                environ[found[1]] = expanded(found[2], environ)
            else:
                words = shlex.split(expanded(found[1], environ))[1:]
                ran.append((found[1], 0 if main(words) == meant else 1))
                meant = 0
    return ran


@dataclass(frozen=True)
class Check:
    """A page's shown output: the command it follows, by count of commands run, and its lines."""

    after: int
    lines: tuple[str, ...]


def checks_of(text: str) -> list[Check]:
    """Return each output a page shows after a `**Check:**` paragraph, with the command it follows.

    The output is a `text` block whose paragraph before it begins with `**Check:**`; it follows
    the last `cm` command of the bash blocks before it. A line `...` stands for lines left out.
    """
    lines = text.splitlines()
    found, commands = [], 0
    for block in blocks_of(text):
        if block.language == "bash":
            commands += sum(1 for s in said(block) if s[0] == "cm")
            continue
        if block.language != "text" or not commands:
            continue
        at = block.line - 2
        while at >= 0 and not lines[at].strip():
            at -= 1
        while at > 0 and lines[at - 1].strip():
            at -= 1
        if at >= 0 and lines[at].startswith("**Check:**"):
            shown = tuple(line.strip() for line in block.lines if line.strip() not in ("", "..."))
            found.append(Check(commands, shown))
    return found


def examples_of(text: str) -> dict[str, str]:
    """Return the example value a page gives each variable, in its `export` lines of text."""
    found = {}
    for block in blocks_of(text):
        if block.language == "text":
            for line in block.lines:
                setting = EXPORT.match(line.strip())
                if setting:
                    found[setting.group(1)] = _unquoted(setting.group(2))
    return found


def unshown(page: Path, printed: list[str], environ: Mapping[str, str]) -> list[str]:
    """Return each shown output line a command didn't print, naming the command's number.

    The example values the page gives its variables are read as the values the run gave
    them, so a page can show `cm_tutorial` where the test's database has another name. The
    examples are the first tutorial's, which sets the variables every page uses, and the
    page's own where it gives any. Runs of
    spaces count as one, as a table's columns widen with its values.
    """
    text = page.read_text(encoding="utf-8")
    examples = {**examples_of(VARIABLES.read_text(encoding="utf-8")), **examples_of(text)}
    swaps = {
        example: environ[name]
        for name, example in examples.items()
        if name in environ and len(example) > 3
    }
    faults = []
    for check in checks_of(text):
        said_lines = {" ".join(line.split()) for line in printed[check.after - 1].splitlines()}
        for line in check.lines:
            wanted = line
            for example, value in swaps.items():
                wanted = wanted.replace(example, value)
            if " ".join(wanted.split()) not in said_lines:
                faults.append(f"command {check.after} didn't print: {wanted}")
    return faults


def expanded(text: str, environ: Mapping[str, str]) -> str:
    """Return the text with each `$NAME` the variables hold put in its place."""
    held = {**environ}
    return re.sub(r"\$(\w+)|\$\{(\w+)\}", lambda m: held.get(m[1] or m[2], m[0]), text)


def main() -> int:
    """Check every runnable page's blocks and every page's links; print each fault."""
    faults = [f for p in pages() for f in block_faults(p)]
    faults += [f for p in linked_pages() for f in link_faults(p)]
    print("\n".join(faults) if faults else "manual ok")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
