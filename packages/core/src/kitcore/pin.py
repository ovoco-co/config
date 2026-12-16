"""A workspace's pin: the file that names the kit and the version the workspace runs."""

import json
import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from kitcore.errors import Failure
from kitcore.formats import Formats

KIND = "workspace"


class BadPin(Failure):
    """A pin file that cannot be read or lacks a line; the message names the file and the line."""


@dataclass(frozen=True)
class Pin:
    """The kit a workspace runs, its version, and the version of each module package beside it."""

    kit: str
    version: str
    modules: dict[str, str] = field(default_factory=dict)


def read(path: Path, formats: Formats) -> Pin | None:
    """Return a workspace's pin, or None where it has no pin file.

    Outcomes: the pin, with the module packages its modules table names; None with no file;
    LaterFormat for a later format, the file left as it was; BadPin for a file that is not TOML,
    lacks the kit's name or version, or names a module with no version.
    """
    if not path.is_file():
        return None
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise BadPin(f"{path.name} cannot be read: {error}") from error
    formats.take(data, path.name, KIND)
    kit = data.get("kit")
    lines = kit if isinstance(kit, dict) else {}
    found: list[str] = []
    for line in ("name", "version"):
        if line not in lines:
            raise BadPin(f"{path.name} has no line kit.{line}")
        value = lines[line]
        if not isinstance(value, str) or not value.strip():
            raise BadPin(f"{path.name} kit.{line} has to be text")
        found.append(value.strip())
    table = data.get("modules")
    modules: dict[str, str] = {}
    for name, value in table.items() if isinstance(table, dict) else []:
        if not isinstance(value, str) or not value.strip():
            raise BadPin(f"{path.name} modules.{name} has to be a version")
        modules[str(name)] = value.strip()
    return Pin(found[0], found[1], modules)


# Each PEP 440 phase after the release numbers, in its order against the release itself, 0.
PHASES = {"dev": -4, "a": -3, "alpha": -3, "b": -2, "beta": -2, "c": -1, "rc": -1, "post": 1}
PHASE = re.compile(r"^[-_.]?(dev|alpha|a|beta|b|rc|c|post)[-_.]?(\d*)")


def version_key(version: str) -> tuple[tuple[int, ...], int, int, str, str]:
    """Return a version's parts for comparing two versions, in PEP 440's order.

    Outcomes: the release numbers without trailing zeros, so 0.13 and 0.13.0 are one version; a
    development release, then an alpha, a beta, and a release candidate before the release, each
    by its number, so rc2 before rc10; a post-release after it; a local version, after the plus
    sign, after the version it builds on; text no phase names after the phases, as given.
    """
    text, _, local = version.strip().partition("+")
    found = re.match(r"(\d+(?:\.\d+)*)(.*)$", text)
    if found is None:
        return ((), 0, 0, text, local)
    numbers = [int(part) for part in found.group(1).split(".")]
    while numbers and numbers[-1] == 0:
        numbers.pop()
    rest = found.group(2)
    if not rest:
        return (tuple(numbers), 0, 0, "", local)
    phase = PHASE.match(rest.lower())
    if phase is None:
        return (tuple(numbers), -1, 0, rest, local)
    remaining = rest[phase.end() :]
    return (tuple(numbers), PHASES[phase.group(1)], int(phase.group(2) or 0), remaining, local)


def same_version(first: str, second: str) -> bool:
    """Return whether two version texts name the same version."""
    return version_key(first) == version_key(second)


def write(path: Path, pin: Pin, formats: Formats) -> None:
    """Write a workspace's pin at the latest format, replacing the file in one step."""
    text = (
        f"format = {formats.latest(KIND)}\n\n[kit]\n"
        f"name = {json.dumps(pin.kit)}\nversion = {json.dumps(pin.version)}\n"
    )
    if pin.modules:
        text += "\n[modules]\n" + "".join(
            f"{json.dumps(name)} = {json.dumps(version)}\n"
            for name, version in sorted(pin.modules.items())
        )
    partial = path.with_name(path.name + ".new")
    partial.write_text(text, encoding="utf-8", newline="\n")
    os.replace(partial, path)
