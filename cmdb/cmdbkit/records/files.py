"""The data files, one per type."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmdbkit.model import Model

Record = dict[str, Any]
MANIFEST = "manifest.json"


class Unreadable(Exception):
    """A data file or the data folder cannot be read. The message names it."""


@dataclass(frozen=True)
class Finding:
    """A record, or a file, and the rule it breaks."""

    type: str
    name: str
    rule: str
    detail: str = ""


@dataclass
class Found:
    """Each type's records, and the faults in the files themselves."""

    records: dict[str, list[Record]] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)

    @property
    def count(self) -> int:
        """Return the number of records."""
        return sum(len(records) for records in self.records.values())


def file_of(type_name: str) -> str:
    """Return the file a type's records are in."""
    return re.sub(r"[^a-z0-9]+", "-", type_name.lower()).strip("-") + ".json"


def parsed(path: Path) -> Any:
    """Return a file's JSON, refusing one that does not parse."""
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise Unreadable(f"{path}: {error}") from error


def read(model: Model, folder: Path) -> Found:
    """Return each type's records, and the files that are not a list or name no type.

    A working set's manifest is not a data file, and is passed over.
    """
    if not folder.is_dir():
        raise Unreadable(f"No data folder: {folder}")
    found = Found()
    known = {file_of(type_name): type_name for type_name in model.types()}
    for type_name in model.types():
        path = folder / file_of(type_name)
        content = parsed(path) if path.is_file() else []
        if not isinstance(content, list):
            found.findings.append(Finding(type_name, path.name, "not-a-list", "the file"))
            content = []
        loose = [entry for entry in content if not isinstance(entry, dict)]
        found.findings += [
            Finding(type_name, str(entry), "not-a-list", "not a record") for entry in loose
        ]
        found.records[type_name] = [entry for entry in content if isinstance(entry, dict)]
    found.findings += [
        Finding("", path.name, "no-type", "no type has this file")
        for path in sorted(folder.glob("*.json"))
        if path.name not in known and path.name != MANIFEST
    ]
    return found


def write(folder: Path, type_name: str, records: list[Record]) -> Path:
    """Write a type's records as its data file, two spaces deep, and return the path."""
    path = folder / file_of(type_name)
    path.write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    return path


def read_over(model: Model, folder: Path, base: Path) -> Found:
    """Return a folder's records, taking each type it has no file for from the base folder.

    A working set states its manifest and is read alone, since it is a whole database.
    """
    if (folder / MANIFEST).is_file():
        return read(model, folder)
    own = read(model, folder)
    under = read(model, base)
    for type_name in model.types():
        if not (folder / file_of(type_name)).is_file():
            own.records[type_name] = under.records[type_name]
    return own
