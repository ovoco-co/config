"""The Source of each record taken in, with its grade and the sources of its own values.

A record's entry is its Source, a string, or an object of its `source`, its `grade`, and
`values`, which gives an attribute its own `source`, `grade`, `by`, and `date`.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmdbkit.records.files import file_of

FOLDER = "provenance"
GRADES = ("A", "B", "C", "D")
VALUE_KEYS = ("source", "grade", "by", "date")


@dataclass
class Entry:
    """A record's Source, its grade, and each attribute's own source, grade, by, and date."""

    source: str = ""
    grade: str = ""
    values: dict[str, dict[str, str]] = field(default_factory=dict)

    def plain(self) -> bool:
        """Return whether the entry is a Source alone, written as a string."""
        return not self.grade and not self.values

    def written(self) -> Any:
        """Return the entry as its file keeps it."""
        if self.plain():
            return self.source
        found: dict[str, Any] = {"source": self.source}
        if self.grade:
            found["grade"] = self.grade
        if self.values:
            found["values"] = {a: self.values[a] for a in sorted(self.values)}
        return found


def entry_of(raw: Any) -> Entry:
    """Return an entry from its form in the file: a string, or an object."""
    if isinstance(raw, dict):
        values = raw.get("values") if isinstance(raw.get("values"), dict) else {}
        return Entry(
            str(raw.get("source") or ""),
            str(raw.get("grade") or ""),
            {
                str(a): {k: str(v[k]) for k in VALUE_KEYS if isinstance(v, dict) and v.get(k)}
                for a, v in (values or {}).items()
            },
        )
    return Entry(str(raw))


def updated(held: dict[str, str], sources: dict[str, str]) -> dict[str, str]:
    """Return the provenance with each record's new Source, in Name order."""
    merged = {**held, **sources}
    return {name: merged[name] for name in sorted(merged)}


def entries(folder: Path, type_name: str) -> dict[str, Entry]:
    """Return a type's entries, or none where there is no file."""
    path = folder / FOLDER / file_of(type_name)
    found = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return {str(k): entry_of(v) for k, v in found.items()} if isinstance(found, dict) else {}


def held(folder: Path, type_name: str) -> dict[str, str]:
    """Return each record's Source, or none where there is no file."""
    return {name: e.source for name, e in entries(folder, type_name).items()}


def write_entries(folder: Path, type_name: str, found: dict[str, Entry]) -> Path:
    """Write a type's entries in Name order, and return the file's path."""
    path = folder / FOLDER / file_of(type_name)
    path.parent.mkdir(exist_ok=True)
    ordered = {name: found[name].written() for name in sorted(found)}
    path.write_text(
        json.dumps(ordered, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    return path


def write(
    folder: Path, type_name: str, sources: dict[str, str], grades: dict[str, str] | None = None
) -> Path:
    """Write each record's Source, keeping the grade and value sources the file held.

    A grade given replaces a lower one and never a higher one: A is the highest.
    """
    kept = entries(folder, type_name)
    found = {}
    for name, source in sources.items():
        entry = kept.get(name, Entry())
        entry.source = source
        grade = (grades or {}).get(name, "")
        if grade and (not entry.grade or GRADES.index(grade) < GRADES.index(entry.grade)):
            entry.grade = grade
        found[name] = entry
    return write_entries(folder, type_name, found)
