"""Modules and repository file sections that installed packages add to cm."""

import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import entry_points
from typing import Any

from cmkit import __version__

GROUP = "cm.modules"
OWN_MODULES: set[str] = set()
CLAUSE = re.compile(r"^\s*(>=|<=|==|>|<)\s*(\d+(?:\.\d+)*)\s*$")

Handler = Callable[[Any], tuple[int, str]]
Check = Callable[[dict[str, Any]], list[str]]


@dataclass(frozen=True)
class Module:
    """One installed package's module: its name, help line, package, and the object it named."""

    name: str
    help: str
    package: str
    version: str
    found: Any


LOADED: list[Module] = []
SECTIONS: dict[str, tuple[tuple[str, ...], Check]] = {}
APP_SECTIONS: dict[str, tuple[tuple[str, ...], Check]] = {}


def numbers(version: str) -> tuple[int, ...]:
    """Return a version's leading whole numbers, as 0.9.1 gives (0, 9, 1)."""
    return tuple(int(part) for part in re.findall(r"\d+", version.split("+")[0])[:4])


def within(versions: str, installed: str) -> bool:
    """Return whether the installed version is within the range; False for a range written wrongly.

    Outcomes: each comma-separated clause, an operator of >=, >, <=, <, or == with a version,
    holds for the installed version; a clause written another way makes the range false.
    """
    clauses = [c for c in versions.split(",") if c.strip()]
    if not clauses:
        return False
    have = numbers(installed)
    for clause in clauses:
        matched = CLAUSE.match(clause)
        if matched is None:
            return False
        operator, wanted = matched.group(1), numbers(matched.group(2))
        width = max(len(have), len(wanted))
        a = have + (0,) * (width - len(have))
        b = wanted + (0,) * (width - len(wanted))
        holds = {
            ">=": a >= b,
            ">": a > b,
            "<=": a <= b,
            "<": a < b,
            "==": a == b,
        }[operator]
        if not holds:
            return False
    return True


def say(text: str) -> None:
    """Print a message about a package on the error stream."""
    print(text, file=sys.stderr)


def load() -> list[Module]:
    """Find each installed package's module and section, and keep those cm can use.

    Outcomes: a module whose package loads, whose range holds for this cm-kit, and whose name is
    not cm-kit's own, is kept with its sections; each other is named on the error stream and
    left out.
    """
    LOADED.clear()
    SECTIONS.clear()
    APP_SECTIONS.clear()
    for entry in entry_points(group=GROUP):
        package = entry.dist.name if entry.dist else entry.name
        version = entry.dist.version if entry.dist else ""
        try:
            found = entry.load()
            name, help_line, versions = found.NAME, found.HELP, found.CM_KIT
        except Exception as error:  # noqa: BLE001 - any fault of another package is named
            say(f"{package} could not be loaded: {error}; cm leaves it out")
            continue
        if not within(str(versions), __version__):
            say(
                f"{package} {version} works with cm-kit {versions}; this is cm-kit "
                f"{__version__}, so cm leaves out its module"
            )
            continue
        if name in OWN_MODULES:
            say(f"{package} names its module {name}, which is cm-kit's own; cm leaves it out")
            continue
        LOADED.append(Module(str(name), str(help_line), package, version, found))
        for section, (lines, check) in getattr(found, "SECTIONS", {}).items():
            SECTIONS[section] = (tuple(lines), check)
        for section, (lines, check) in getattr(found, "APP_SECTIONS", {}).items():
            APP_SECTIONS[section] = (tuple(lines), check)
    return LOADED
