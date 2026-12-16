"""The layer of each unit of the kit, and the checks that keep imports pointing down."""

import ast
from pathlib import Path

from kitcore import layers as layer_check

# each unit's layer; NAMES names the layers
LAYERS: dict[str, int] = {
    "__init__": 0,
    "ado": 0,
    "api": 0,
    "checksum": 0,
    "csvfile": 0,
    "errors": 0,
    "extensions": 0,
    "layers": 0,
    "moment": 0,
    "output": 0,
    "pin": 0,
    "report": 0,
    "scope": 0,
    "configuration": 0,
    "database": 0,
    "settings": 0,
    "sheet": 0,
    "signin": 0,
    "table": 0,
    "waits": 0,
    "layout": 0,
    "workspace": 0,
    "atc": 1,
    "branching": 1,
    "gates": 1,
    "record": 1,
    "change": 2,
    "intake": 3,
    "project": 3,
    "release": 3,
    "transfer": 3,
    "document": 4,
    "excerpt": 4,
    "governance": 4,
    "install": 4,
    "pipeline": 4,
    "service": 4,
    "warehouse": 5,
    "decision": 6,
    "status": 6,
    "cli": 7,
}

NAMES: dict[int, str] = {
    0: "core: what every module uses",
    1: "facts: load the facts from the server",
    2: "ties: tie each commit to its approved change",
    3: "releases: releases, change requests, and the project's process",
    4: "work: gates, audits, sites, documents, components, transfers, services",
    5: "warehouse",
    6: "reports",
    7: "the command line, which reaches every module",
}

SERVER = "server"
SQL_SERVER = "sql server"
GIT = "git"
# the outside systems each unit reaches: the Azure DevOps Server collection, SQL Server (the CM
# database and the warehouse), and the team's Git repositories
REACHES: dict[str, tuple[str, ...]] = {
    "api": (SERVER,),
    "decision": (GIT,),
    "document": (GIT,),
    "governance": (SERVER,),
    "intake": (SERVER,),
    "pipeline": (SERVER, GIT),
    "project": (SERVER,),
    "record": (SERVER, GIT),
    "release": (SERVER, SQL_SERVER, GIT),
    "settings": (GIT,),
    "configuration": (SERVER,),
    "database": (SQL_SERVER,),
    "status": (SQL_SERVER,),
    "warehouse": (SQL_SERVER,),
    "workspace": (GIT,),
}


def _sql_clients(package: Path) -> set[str]:
    """Return each unit that imports kit-core's SQL Server client itself, not a class from it."""
    found: set[str] = set()
    for path in layer_check.files_of(package):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module == "kitcore":
                if any(a.name in ("sqlserver", "sqlserver_tables") for a in node.names):
                    found.add(layer_check.unit_of(path.relative_to(package)))
    return found


def check(package: Path) -> list[str]:
    """Return each fault of cmkit's layers, for the gate's layers step.

    Outcomes: each fault kit-core's layer check finds with this table; and a unit that imports
    the server's client or the SQL Server client without stating that system in REACHES.
    """
    faults = layer_check.check(package, LAYERS, NAMES, "cmkit/layers.py")
    imports = layer_check.imports_of(package)
    reaching = {(i.unit, SERVER) for i in imports if i.imported == "ado"}
    reaching |= {(unit, SQL_SERVER) for unit in _sql_clients(package)}
    faults += [
        f"{unit} reaches the {system} and REACHES in cmkit/layers.py does not say so"
        for unit, system in sorted(reaching)
        if unit != "ado" and system not in REACHES.get(unit, ())
    ]
    return faults
