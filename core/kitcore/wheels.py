"""The wheel check: each installed distribution against its wheel in the controlled folder."""

import base64
import csv
import hashlib
import io
import re
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from importlib.metadata import Distribution
from pathlib import Path

MATCHES = "matches"
CHANGED = "changed"
MISSING = "not in the folder"
UNREADABLE = "unreadable wheel"
LEFT_OUT = frozenset({"pip", "setuptools"})


@dataclass(frozen=True)
class Finding:
    """One installed distribution: its wheel in the folder, the wheel's SHA-256, and its state."""

    name: str
    version: str
    wheel: str
    sha256: str
    state: str
    changed: tuple[str, ...] = ()


def canonical(name: str) -> str:
    """Return a distribution's name as the packaging rules compare it."""
    return re.sub(r"[-_.]+", "-", name).lower()


def sha256(path: Path) -> str:
    """Return a file's SHA-256 as hexadecimal."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _wheels(folder: Path, name: str, version: str) -> list[Path]:
    """Return the wheels in a folder of a distribution's name and version."""
    found = []
    for path in sorted(folder.glob("*.whl")):
        parts = path.stem.split("-")
        if len(parts) >= 5 and canonical(parts[0]) == name and parts[1] == version:
            found.append(path)
    return found


def _record(wheel: Path) -> list[tuple[str, str]]:
    """Return each file of a wheel's RECORD with its SHA-256 line."""
    with zipfile.ZipFile(wheel) as archive:
        name = next(n for n in archive.namelist() if n.endswith(".dist-info/RECORD"))
        text = archive.read(name).decode("utf-8")
    rows = csv.reader(io.StringIO(text))
    return [(row[0], row[1]) for row in rows if len(row) >= 2 and row[1].startswith("sha256=")]


def _digest(path: Path) -> str:
    data = hashlib.sha256(path.read_bytes()).digest()
    return "sha256=" + base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _changed(distribution: Distribution, wheel: Path) -> tuple[str, ...]:
    """Return each file of a wheel whose installed copy is missing or differs."""
    changed = []
    for item, digest in _record(wheel):
        if ".data/" in item:
            continue
        installed = Path(str(distribution.locate_file(item)))
        if not installed.is_file() or _digest(installed) != digest:
            changed.append(item)
    return tuple(changed)


def check(folder: Path, distributions: Iterable[Distribution]) -> list[Finding]:
    """Return each installed distribution, other than pip and setuptools, against the folder.

    Outcomes: matches where a wheel of its name and version has each of its files as installed;
    changed, with the files, where none has; not in the folder where there is no such wheel;
    unreadable where the wheel is no zip or has no RECORD.
    """
    findings = []
    for distribution in distributions:
        name = canonical(distribution.metadata["Name"])
        if name in LEFT_OUT:
            continue
        version = distribution.version
        candidates = _wheels(folder, name, version)
        if not candidates:
            findings.append(Finding(name, version, "", "", MISSING))
            continue
        try:
            tried = [(wheel, _changed(distribution, wheel)) for wheel in candidates]
        except (zipfile.BadZipFile, StopIteration, KeyError, OSError):
            findings.append(Finding(name, version, candidates[0].name, "", UNREADABLE))
            continue
        wheel, changed = next(((w, c) for w, c in tried if not c), tried[0])
        state = CHANGED if changed else MATCHES
        findings.append(Finding(name, version, wheel.name, sha256(wheel), state, changed))
    return sorted(findings, key=lambda f: f.name)
