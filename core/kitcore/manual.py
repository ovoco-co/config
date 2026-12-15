"""The page fill of a kit's manual: each command block gets a copy with the reader's values.

The fill takes the values as mappings and knows no settings file. Each kit reads its own settings
into the values, and builds its manual from the pages this module fills.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote

HOME = "Manual.md"
FOLDER = "manual"
FENCE = re.compile(r"^(\s*)```(\w*)\s*$")
PLACEHOLDER = re.compile(r"<([a-z][a-z0-9-]*)>")
LABELS = {"powershell": "PowerShell, with your values:", "bash": "Git Bash, with your values:"}
OTHER = "With your values:"
FILLED = ("powershell", "bash", "toml", "yaml")
Values = dict[str, str]


@dataclass
class Report:
    """What one fill of the manual did: the folder, the counts, and the values unused and left."""

    folder: Path
    pages: int = 0
    filled: int = 0
    unused: list[str] = field(default_factory=list)
    fillable: dict[str, str] = field(default_factory=dict)
    several: dict[str, str] = field(default_factory=dict)
    powershell_left: dict[str, str] = field(default_factory=dict)
    left: list[str] = field(default_factory=list)
    unstarted: Path | None = None

    def flagged(self) -> bool:
        """Return whether a manual line, or a Bash or PowerShell value, fits no placeholder."""
        return bool(self.unused)


def posix(value: str) -> str:
    """Return a Windows path as Git Bash writes it: the drive as a folder, forward slashes."""
    drive = re.match(r"^([A-Za-z]):\\", value)
    rest = value[3:] if drive else value
    return (f"/{drive.group(1).lower()}/" if drive else "") + rest.replace("\\", "/")


def powershell_values(common: Mapping[str, str], lines: Mapping[str, str]) -> Values:
    """Return the values for PowerShell blocks: no Linux path, then the manual.powershell lines."""
    found = {name: value for name, value in common.items() if not value.startswith("/")}
    found.update(lines)
    return found


def powershell_left(
    common: Mapping[str, str], lines: Mapping[str, str], left: set[str], used: set[str]
) -> dict[str, str]:
    """Return each placeholder a Bash block filled with a Linux path and a PowerShell block left.

    Each is named with the manual.powershell line that would fill it.
    """
    return {
        name: f"manual.powershell.{name}"
        for name in sorted(left & used)
        if common.get(name, "").startswith("/") and name not in lines
    }


def fill(
    lines: list[str], known: Mapping[str, str], shell: str | None
) -> tuple[list[str], set[str], set[str]]:
    """Fill each line; in a shell block a filled word with a space becomes one quoted word.

    A word that is an address, one with the collection in it, takes each value encoded, so a
    name with a space reads %20 there. Also returns the placeholders filled and those left.
    """
    used: set[str] = set()
    left: set[str] = set()

    def swap(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in known:
            used.add(name)
            return known[name]
        left.add(name)
        return match.group(0)

    def encoded(match: re.Match[str]) -> str:
        value = swap(match)
        return quote(unquote(value), safe=":/") if match.group(1) in known else value

    def word(text: str, first: bool) -> str:
        end = text[-1] if text[-1:] in (";", ",") else ""
        body = text[: len(text) - len(end)]
        in_address = "<collection>" in body
        filled = PLACEHOLDER.sub(encoded if in_address else swap, body)
        acted_on = any(c in filled for c in " &;`") or (shell == "bash" and "\\" in filled)
        if shell is None or filled == body or not acted_on or '"' in body or "'" in body:
            return filled + end
        quoted = f'"{filled}"{end}'
        return f"& {quoted}" if shell == "powershell" and first else quoted

    out = []
    for line in lines:
        indent = line[: len(line) - len(line.lstrip())]
        words = line.strip().split(" ")
        out.append(indent + " ".join(word(w, i == 0) for i, w in enumerate(words)))
    return out, used, left


def generic(lines: list[str]) -> list[str]:
    """Return the page without the filled blocks an earlier fill added, so a copy refills."""
    labels = {*LABELS.values(), OTHER}
    out: list[str] = []
    at = 0
    while at < len(lines):
        if lines[at].strip() in labels and out and not out[-1].strip():
            at += 2
            if at < len(lines) and FENCE.match(lines[at]):
                at += 1
                while at < len(lines) and not FENCE.match(lines[at]):
                    at += 1
                at += 1
                out.pop()
                continue
        out.append(lines[at])
        at += 1
    return out


def _known(
    language: str,
    common: Mapping[str, str],
    bash: Mapping[str, str],
    powershell: Mapping[str, str] | None,
) -> Values:
    """Return the values a block of the language is filled with."""
    if language == "bash":
        return {**common, **bash}
    if language == "powershell":
        return dict(common if powershell is None else powershell)
    if language == "toml":
        return {name: value.replace("\\", "/") for name, value in common.items()}
    return {name: value for name, value in common.items() if "\\" not in value}


def page(
    markdown: str,
    common: Mapping[str, str],
    bash: Mapping[str, str],
    powershell: Mapping[str, str] | None = None,
) -> tuple[str, set[str], set[str]]:
    """Return the page with a filled block after each block that has a known placeholder.

    Also returns the placeholders filled and those left. A text block is left alone.
    """
    lines = generic(markdown.split("\n"))
    out: list[str] = []
    used: set[str] = set()
    left: set[str] = set()
    at = 0
    while at < len(lines):
        opened = FENCE.match(lines[at])
        if not opened or opened.group(2) not in FILLED:
            out.append(lines[at])
            if opened:
                at += 1
                while at < len(lines) and not FENCE.match(lines[at]):
                    out.append(lines[at])
                    at += 1
                if at < len(lines):
                    out.append(lines[at])
            at += 1
            continue
        indent, language = opened.group(1), opened.group(2)
        end = next(
            i for i in range(at + 1, len(lines) + 1) if i == len(lines) or FENCE.match(lines[i])
        )
        known = _known(language, common, bash, powershell)
        filled, block_used, block_left = fill(
            lines[at + 1 : end], known, language if language in LABELS else None
        )
        out.extend(lines[at : end + 1])
        used |= block_used
        left |= block_left
        if block_used:
            label = LABELS.get(language, OTHER)
            out.extend(["", indent + label, "", lines[at], *filled, indent + "```"])
        at = end + 1
    return "\n".join(out), used, left


def blocks(text: str) -> int:
    """Return the count of filled blocks a page has, by their labels."""
    labels = {*LABELS.values(), OTHER}
    return sum(1 for line in text.split("\n") if line.strip() in labels)


def lines_of(report: Report) -> list[str]:
    """Return the report for a person.

    Outcomes: the count line first where the fill read a settings file; before it, a line that
    names the folder with no settings file, where the fill used the default folder layout.
    """
    opening = (
        [f"No settings file in {report.unstarted}; filled from the default folder layout"]
        if report.unstarted
        else []
    )
    pages = f"{report.pages} page{'' if report.pages == 1 else 's'}"
    filled = f"{report.filled} block{'' if report.filled == 1 else 's'}"

    def named(found: dict[str, str]) -> str:
        return ", ".join(f"{name} ({line})" for name, line in found.items()) or "none"

    return [
        *opening,
        f"Manual filled: {pages}, {filled} with your values",
        f"Values unused: {', '.join(report.unused) or 'none'}",
        f"A settings line would fill: {named(report.fillable)}",
        f"Lines with several entries: {', '.join(report.several.values()) or 'none'}",
        f"For the PowerShell blocks: {named(report.powershell_left)}",
        f"The reader's: {', '.join(report.left) or 'none'}",
        f"Folder: {report.folder}",
    ]
