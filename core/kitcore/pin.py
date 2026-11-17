"""A workspace's pin: the file that names the kit and the version the workspace runs."""

import json
import os
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from kitcore.formats import Formats

KIND = "workspace"


class BadPin(Exception):
    """A pin file that cannot be read or lacks a line; the message names the file and the line."""


@dataclass(frozen=True)
class Pin:
    """The kit a workspace runs, and its version."""

    kit: str
    version: str


def read(path: Path, formats: Formats) -> Pin | None:
    """Return a workspace's pin, or None where it has no pin file.

    Outcomes: the pin; None with no file; LaterFormat for a later format, the file left as it
    was; BadPin for a file that is not TOML or lacks the kit's name or version.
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
    return Pin(found[0], found[1])


def version_key(version: str) -> tuple[tuple[int, ...], int, str, str]:
    """Return a version's parts for comparing two versions.

    Outcomes: the release numbers without trailing zeros, so 0.13 and 0.13.0 are one version; a
    pre-release, such as rc1, before the release; a post-release after it; a local version, after
    the plus sign, after the version it builds on.
    """
    text, _, local = version.strip().partition("+")
    found = re.match(r"(\d+(?:\.\d+)*)(.*)$", text)
    if found is None:
        return ((), 0, text, local)
    numbers = [int(part) for part in found.group(1).split(".")]
    while numbers and numbers[-1] == 0:
        numbers.pop()
    rest = found.group(2).lstrip(".")
    rank = 0 if not rest else (1 if rest.startswith("post") else -1)
    return (tuple(numbers), rank, rest, local)


def same_version(first: str, second: str) -> bool:
    """Return whether two version texts name the same version."""
    return version_key(first) == version_key(second)


def write(path: Path, pin: Pin, formats: Formats) -> None:
    """Write a workspace's pin at the latest format, replacing the file in one step."""
    text = (
        f"format = {formats.latest(KIND)}\n\n[kit]\n"
        f"name = {json.dumps(pin.kit)}\nversion = {json.dumps(pin.version)}\n"
    )
    partial = path.with_name(path.name + ".new")
    partial.write_text(text, encoding="utf-8", newline="\n")
    os.replace(partial, path)
