"""Each drafted value checked against the lines its record's Source cites."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmdbkit.sources import dates, text

PART = re.compile(r"^(.+?\.[A-Za-z0-9]{1,5}),\s*(.*)$")
SPAN = re.compile(r"(\d+)(?:\s*(?:-|–|to)\s*(\d+))?")
TOKEN = re.compile(r"[a-z0-9]+")
NOT_CHECKED = ("description",)


@dataclass
class Texts:
    """The trial's text files, found by a source file's path, or by its name where it is alone."""

    folder: Path
    by_path: dict[str, Path] = field(default_factory=dict)
    by_name: dict[str, list[Path]] = field(default_factory=dict)
    read: dict[Path, list[str]] = field(default_factory=dict)

    @classmethod
    def of(cls, folder: Path) -> "Texts":
        """Return the text files under the folder."""
        found = cls(folder)
        for path in folder.rglob("*.txt") if folder.is_dir() else []:
            source = text.source_of(path.relative_to(folder))
            found.by_path[source.as_posix().casefold()] = path
            found.by_name.setdefault(source.name.casefold(), []).append(path)
        return found

    def lines(self, file: str) -> list[str] | None:
        """Return a source file's lines, or none where the text folder lacks it."""
        key = file.strip().replace("\\", "/").casefold()
        path = self.by_path.get(key)
        if path is None:
            named = self.by_name.get(key.rsplit("/", 1)[-1], [])
            path = named[0] if len(named) == 1 else None
        if path is None:
            return None
        if path not in self.read:
            self.read[path] = text.unnumbered(path.read_text(encoding="utf-8"))
        return self.read[path]


def numbers_of(places: str, csv: bool) -> list[int]:
    """Return the line numbers a cite gives; a CSV row counts its heading as row 1."""
    rows = csv and re.search(r"\brows?\b", places, re.IGNORECASE) is not None
    found = []
    for first, last in SPAN.findall(places):
        for number in range(int(first), int(last or first) + 1):
            found.append(number + 1 if rows and number > 1 else number)
    return found


@dataclass
class Cited:
    """The text of the lines a Source cites, and each file it cites that has no text."""

    words: set[str] = field(default_factory=set)
    days: set[str] = field(default_factory=set)
    missing: list[str] = field(default_factory=list)
    lines: int = 0


LIMIT = 1000
WIDE = 20


def wide_line(type_name: str, name: str, found: Cited) -> str | None:
    """Return the line for a record whose Source cites more lines than a value should need."""
    if found.lines <= WIDE:
        return None
    return f"{type_name} {name}: its Source cites {found.lines} lines, more than {WIDE}"


def last_line(values: str, off: int, unsourced: str, wide: int) -> str:
    """Return the trial check's last line; the wide cites are counted where there is one."""
    line = f"Checked {values}: {off} not on their lines, {unsourced} with no Source"
    if wide:
        line += f", {wide} record{'s' if wide != 1 else ''} citing more than {WIDE} lines"
    return line


def line_texts(texts: Texts, source: str) -> str:
    """Return the lines a Source names, each led by its number, cut at the limit."""
    shown: list[str] = []
    for part in source.split(";"):
        match = PART.match(part.strip())
        lines = texts.lines(match.group(1)) if match else None
        if match is None or lines is None:
            continue
        for number in numbers_of(match.group(2), match.group(1).lower().endswith(".csv")):
            if 0 < number <= len(lines) and lines[number - 1].strip():
                shown.append(f"{number}: {' '.join(lines[number - 1].split())}")
    joined = "\n".join(shown)
    return joined if len(joined) <= LIMIT else joined[:LIMIT] + "..."


def evidence_of(
    texts: Texts, records: list[dict[str, Any]], sources: dict[str, str]
) -> dict[str, tuple[str, str]]:
    """Return each sourced record's cited lines and the attributes whose values are not on them."""
    found = {}
    for record in records:
        name = str(record.get("Name"))
        source = sources.get(name)
        if not source:
            continue
        lines = cited(texts, source)
        off = [a for a, v in values_of(record) if lines.lines and not on_lines(v, lines)]
        found[name] = (line_texts(texts, source), "; ".join(dict.fromkeys(off)))
    return found


def cited(texts: Texts, source: str) -> Cited:
    """Return the words and the days of the lines a Source cites."""
    found = Cited()
    for part in source.split(";"):
        match = PART.match(part.strip())
        if not match:
            if part.strip():
                found.missing.append(part.strip())
            continue
        file, places = match.groups()
        lines = texts.lines(file)
        if lines is None:
            found.missing.append(file)
            continue
        for number in numbers_of(places, file.lower().endswith(".csv")):
            if 0 < number <= len(lines):
                line = lines[number - 1]
                found.words |= set(TOKEN.findall(line.casefold()))
                found.days |= set(dates.days_in(line))
                found.lines += 1
    return found


def on_lines(value: Any, found: Cited) -> bool:
    """Return whether a value is on the cited lines: each word, or the same day."""
    if isinstance(value, bool):
        return True
    said = str(value)
    day = dates.day(said)
    if day and day in found.days:
        return True
    words = TOKEN.findall(said.casefold())
    return all(w in found.words for w in words)


@dataclass(frozen=True)
class Off:
    """A value not on its record's cited lines."""

    type: str
    name: str
    attribute: str
    value: Any
    source: str


def from_name(record: dict[str, Any], identity: list[str]) -> set[str]:
    """Return the identity attributes the record's Name is made of, run together or spaced.

    A Name such as DI-IPSC-81433A is a number and its revision letter run together; where the
    Name is on the cited lines, the values its identity splits out of it are on them too.
    """
    if identity == ["Name"]:
        return set()
    parts = [str(record.get(a) or "") for a in identity]
    name = str(record.get("Name", ""))
    if name and name in ("".join(parts), " ".join(p for p in parts if p)):
        return set(identity)
    return set()


def values_of(record: dict[str, Any]) -> list[tuple[str, Any]]:
    """Return a record's values to check, each value of a list on its own."""
    found = []
    for attribute, stated in record.items():
        if attribute in NOT_CHECKED or stated in (None, "", []):
            continue
        for one in stated if isinstance(stated, list) else [stated]:
            found.append((attribute, one))
    return found
