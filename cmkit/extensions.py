"""Modules and repository file sections that installed packages add to cm."""

import re
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from importlib.metadata import entry_points
from types import ModuleType
from typing import Any

from cmkit import __version__
from cmkit.errors import Failure

GROUP = "cm.modules"
# The modules of the CM tool that ship in a package of their own, with what to do where one is
# not installed.
ABSENT = {
    "cmdb": "The CMDB module is not installed. Install the cmdb-kit wheel of this release from"
    " the kit's wheel folder.",
}
KIT = "cm-kit"
LOADER_GROUP = "cm.loaders"
WORKSPACE_GROUP = "cm.workspaces"
CLAUSE = re.compile(r"^\s*(>=|<=|==|>|<)\s*(\d+(?:\.\d+)*)\s*$")

Handler = Callable[[Any], tuple[int, str]]
Check = Callable[[dict[str, Any]], list[str]]


@dataclass(frozen=True)
class Module:
    """A package's module: its name, help, package, the object it named, layer, and whether own."""

    name: str
    help: str
    package: str
    version: str
    found: Any
    layer: int | None = None
    own: bool = False


LOADED: list[Module] = []
KIT_MODULES: list[Module] = []
SECTIONS: dict[str, tuple[tuple[str, ...], Check]] = {}
APP_SECTIONS: dict[str, tuple[tuple[str, ...], Check]] = {}
LOADERS: dict[str, str] = {}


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


def workspaces() -> dict[str, str]:
    """Return each module that keeps a workspace of its own, with its folder function's name.

    cm makes no workspace choice and no pin check for such a module's noun, and locks the folder
    the function gives for the parsed arguments.
    """
    return {entry.name: entry.value for entry in entry_points(group=WORKSPACE_GROUP)}


def function(named: str) -> Callable[..., Any]:
    """Import and return the function named as "package.module:function"."""
    module, _, name = named.partition(":")
    found: Callable[..., Any] = getattr(import_module(module), name)
    return found


def handler(given: Handler | str) -> Handler:
    """Return the verb's handler; one named as "package.module:function" is imported to run."""
    if not isinstance(given, str):
        return given

    def run(args: Any) -> tuple[int, str]:
        result: tuple[int, str] = function(given)(args)
        return result

    return run


def cmdb_access() -> ModuleType:
    """Return the CMDB module's functions, which alone read the cm tables.

    Outcomes: the module; Failure with the not-installed message where the CMDB module is absent.
    """
    try:
        return import_module("cmdbkit.access")
    except ImportError as error:
        raise Failure(ABSENT["cmdb"]) from error


def load(only: str | None = None) -> list[Module]:
    """Find each module and section, keep cm-kit's own and those of other packages cm can use.

    Outcomes: cm-kit's own modules are kept in KIT_MODULES. Another package's module whose
    package loads, whose range holds for this cm-kit, and whose name is neither cm-kit's own nor
    another package's, is kept in LOADED and returned; each other is named on the error stream and
    left out. Each kept module's sections are read, and the record loaders of the cm.loaders group.
    With only naming one of cm-kit's modules, cm-kit's other modules are not imported.
    """
    LOADED.clear()
    KIT_MODULES.clear()
    LOADERS.clear()
    SECTIONS.clear()
    APP_SECTIONS.clear()
    installed = entry_points()
    LOADERS.update({entry.name: entry.value for entry in installed.select(group=LOADER_GROUP)})
    entries = list(installed.select(group=GROUP))
    owned = {e.name for e in entries if e.dist is not None and e.dist.name == KIT}
    usable: list[Module] = []
    for entry in entries:
        package = entry.dist.name if entry.dist else entry.name
        version = entry.dist.version if entry.dist else ""
        if package == KIT and only in owned and entry.name != only:
            continue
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
        layer = getattr(found, "LAYER", None)
        usable.append(
            Module(str(name), str(help_line), package, version, found, layer, package == KIT)
        )
    for module in [m for m in usable if not m.own and m.name in owned]:
        say(
            f"{module.package} names its module {module.name}, which is cm-kit's own;"
            " cm leaves it out"
        )
        usable.remove(module)
    named = Counter(module.name for module in usable)
    for name in sorted(n for n, count in named.items() if count > 1):
        packages = " and ".join(sorted(m.package for m in usable if m.name == name))
        say(f"{packages} each name their module {name}; cm leaves them out")
    for module in usable:
        if named[module.name] > 1:
            continue
        (KIT_MODULES if module.own else LOADED).append(module)
        for section, (lines, check) in getattr(module.found, "SECTIONS", {}).items():
            SECTIONS[section] = (tuple(lines), check)
        for section, (lines, check) in getattr(module.found, "APP_SECTIONS", {}).items():
            APP_SECTIONS[section] = (tuple(lines), check)
    return LOADED
