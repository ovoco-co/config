"""The layer of each unit of the kit, and the checks that keep imports pointing down."""

import ast
from dataclasses import dataclass
from pathlib import Path

LAYERS: dict[str, int] = {
    # 0, core: what every module uses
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
    "settings": 0,
    "settings_commands": 0,
    "settings_handlers": 0,
    "settings_check": 0,
    "settings_show": 0,
    "sheet": 0,
    "store": 0,
    "table": 0,
    "wheel_cleanup": 0,
    "workspace": 0,
    "workspace_commands": 0,
    "workspace_handlers": 0,
    # 1, facts: load the facts from the server
    "atc": 1,
    "branching": 1,
    "gates": 1,
    "record": 1,
    # 2, ties: tie each commit to its approved change
    "change": 2,
    # 3, releases: releases, change requests, and the project's process
    "intake": 3,
    "project": 3,
    "release": 3,
    "transfer": 3,
    # 4, work: gates, audits, sites, documents, components, transfers, services
    "document": 4,
    "excerpt": 4,
    "governance": 4,
    "install": 4,
    "pipeline": 4,
    "service": 4,
    # 5, warehouse
    "warehouse": 5,
    # 6, reports
    "decision": 6,
    "status": 6,
    # 7, the command line, which reaches every module
    "cli": 7,
}


@dataclass(frozen=True)
class Import:
    """One import of a unit of the kit: the file, its line, the importing unit, and the imported."""

    file: str
    line: int
    unit: str
    imported: str


def _unit_of(relative: Path) -> str:
    return relative.parts[0] if len(relative.parts) > 1 else relative.stem


def _modules_of(package: Path) -> set[str]:
    """Return the names of the package's modules and subpackages."""
    return {p.stem for p in package.glob("*.py")} | {
        p.parent.name for p in package.glob("*/__init__.py")
    }


def _imported_units(node: ast.Import | ast.ImportFrom, modules: set[str]) -> list[str]:
    """Return the units of the kit one import statement names."""
    if isinstance(node, ast.Import):
        return [a.name.split(".")[1] for a in node.names if a.name.startswith("cmkit.")]
    if node.module == "cmkit":
        return [alias.name for alias in node.names if alias.name in modules]
    if node.module and node.module.startswith("cmkit."):
        return [node.module.split(".")[1]]
    return []


def imports_of(package: Path) -> list[Import]:
    """Return each import of one unit of the package by another, in file and line order."""
    found: list[Import] = []
    modules = _modules_of(package)
    for path in sorted(package.rglob("*.py")):
        relative = path.relative_to(package)
        if "__pycache__" in relative.parts:
            continue
        unit = _unit_of(relative)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        statements = (n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)))
        for node in statements:
            for imported in _imported_units(node, modules):
                if imported != unit:
                    found.append(Import(relative.as_posix(), node.lineno, unit, imported))
    return sorted(found, key=lambda i: (i.file, i.line, i.imported))


def upward(imports: list[Import], layers: dict[str, int]) -> list[Import]:
    """Return each import into a higher layer than the importing unit's.

    Outcomes: an import into a higher layer is returned; one into the same or a lower layer, or
    one naming a unit missing from the table, is not.
    """
    return [
        i
        for i in imports
        if i.unit in layers and i.imported in layers and layers[i.imported] > layers[i.unit]
    ]


def describe(found: Import, layers: dict[str, int]) -> str:
    """Return one line naming an upward import's file, line, and units with their layers."""
    return (
        f"{found.file}:{found.line}: {found.unit} (layer {layers[found.unit]}) imports "
        f"{found.imported} (layer {layers[found.imported]})"
    )


def problems(imports: list[Import], layers: dict[str, int]) -> list[str]:
    """Return each unit missing from the table, and each pair of one layer importing each other.

    Outcomes: a unit with no layer is named once; two units of one layer that import each other
    are named once, in name order; a one-way import within a layer is no problem.
    """
    missing = sorted({u for i in imports for u in (i.unit, i.imported) if u not in layers})
    pairs = {(i.unit, i.imported) for i in imports if i.unit in layers and i.imported in layers}
    mutual = sorted({(min(a, b), max(a, b)) for a, b in pairs if (b, a) in pairs})
    same_layer = [(a, b) for a, b in mutual if layers[a] == layers[b]]
    return [f"{unit} has no layer in cmkit/layers.py" for unit in missing] + [
        f"{a} and {b} import each other in layer {layers[a]}" for a, b in same_layer
    ]
