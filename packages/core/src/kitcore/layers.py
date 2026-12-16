"""The layer check any package of the kit runs with its own table: imports point down.

A package names each of its units' layers in a table of its own (`cmkit/layers.py`,
`cmdbkit/layers.py`) and calls `check` with it. A unit is a top-level module or subpackage; a
package that names orchestration modules (the CMDB's `run` and `handlers`) has each of those,
in each subpackage, as a unit of its own, `<subpackage>.<module>`, at the layer it names, so a
noun's verbs can import other nouns without its library code doing so.
Outcomes of the check: a unit with no layer; two units of one layer that import each other;
an import into a higher layer; a layer with no name; a module whose `LAYER` line differs from
its unit's layer (Phase 10, step 10.1).
"""

import ast
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Import:
    """One import of a unit of a package: the file, its line, the importing unit, the imported."""

    file: str
    line: int
    unit: str
    imported: str


def unit_of(relative: Path, orchestration: frozenset[str] = frozenset()) -> str:
    """Return the unit a file is in: its top-level module or subpackage, or its orchestration."""
    if len(relative.parts) == 2 and relative.stem in orchestration:
        return f"{relative.parts[0]}.{relative.stem}"
    return relative.parts[0] if len(relative.parts) > 1 else relative.stem


def _modules_of(package: Path) -> set[str]:
    """Return the names of the package's modules and subpackages."""
    return {p.stem for p in package.glob("*.py")} | {
        p.parent.name for p in package.glob("*/__init__.py")
    }


def _unit_named(dotted: str, orchestration: frozenset[str]) -> str:
    """Return the unit a dotted name below the package names: `x`, or `x.run` for orchestration."""
    parts = dotted.split(".")
    if len(parts) >= 2 and parts[1] in orchestration:
        return f"{parts[0]}.{parts[1]}"
    return parts[0]


def _imported_units(
    node: ast.Import | ast.ImportFrom,
    name: str,
    modules: set[str],
    orchestration: frozenset[str] = frozenset(),
) -> list[str]:
    """Return the units of the package one import statement names."""
    if isinstance(node, ast.Import):
        return [
            _unit_named(a.name[len(name) + 1 :], orchestration)
            for a in node.names
            if a.name.startswith(f"{name}.")
        ]
    if node.module == name:
        return [alias.name for alias in node.names if alias.name in modules]
    if node.module and node.module.startswith(f"{name}."):
        below = node.module[len(name) + 1 :]
        if "." not in below:
            named = (_unit_named(f"{below}.{alias.name}", orchestration) for alias in node.names)
            return list(dict.fromkeys(named))
        return [_unit_named(below, orchestration)]
    return []


def files_of(package: Path) -> list[Path]:
    """Return the package's Python files, in name order, leaving out compiled caches."""
    return [
        p
        for p in sorted(package.rglob("*.py"))
        if "__pycache__" not in p.relative_to(package).parts
    ]


def imports_of(
    package: Path, name: str | None = None, orchestration: frozenset[str] = frozenset()
) -> list[Import]:
    """Return each import of one unit of the package by another, in file and line order."""
    named = name or package.name
    found: list[Import] = []
    modules = _modules_of(package)
    for path in files_of(package):
        relative = path.relative_to(package)
        unit = unit_of(relative, orchestration)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        statements = (n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)))
        for node in statements:
            for imported in _imported_units(node, named, modules, orchestration):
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


def problems(imports: list[Import], layers: dict[str, int], table: str) -> list[str]:
    """Return each unit missing from the table, and each pair of one layer importing each other.

    Outcomes: a unit with no layer is named once, with the table it belongs in; two units of
    one layer that import each other are named once, in name order; a one-way import within a
    layer is no problem.
    """
    missing = sorted({u for i in imports for u in (i.unit, i.imported) if u not in layers})
    pairs = {(i.unit, i.imported) for i in imports if i.unit in layers and i.imported in layers}
    mutual = sorted({(min(a, b), max(a, b)) for a, b in pairs if (b, a) in pairs})
    same_layer = [(a, b) for a, b in mutual if layers[a] == layers[b]]
    return [f"{unit} has no layer in {table}" for unit in missing] + [
        f"{a} and {b} import each other in layer {layers[a]}" for a, b in same_layer
    ]


def _declared_layer(path: Path) -> int | None:
    """Return the value of a module's LAYER line, or None for a module without one."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "LAYER" for t in node.targets
        ):
            value = node.value
            stated = value.value if isinstance(value, ast.Constant) else None
            return stated if isinstance(stated, int) else None
    return None


def check(
    package: Path,
    layers: dict[str, int],
    names: dict[int, str],
    table: str,
    allowed: frozenset[tuple[str, str]] = frozenset(),
    orchestration: tuple[frozenset[str], int] = (frozenset(), 0),
) -> list[str]:
    """Return each fault of the layers a package's code states, for the gate's layers step.

    `table` is the file the table is in, named in each message. `allowed` holds the pairs of
    units whose import a package hasn't untangled yet: an upward or mutual import between them
    isn't a fault, and a pair that no longer imports is, so the list can only shrink.
    `orchestration` names the modules that are units of their own in each subpackage, and
    their layer.
    """
    modules, top = orchestration
    imports = imports_of(package, orchestration=modules)
    layers = {
        **layers,
        **{u: top for i in imports for u in (i.unit, i.imported) if "." in u},
    }
    pairs = {(i.unit, i.imported) for i in imports}
    let = {(a, b) for a, b in allowed} | {(b, a) for a, b in allowed}
    kept = [i for i in imports if (i.unit, i.imported) not in let]
    faults = problems(kept, layers, table)
    faults += [describe(found, layers) for found in upward(kept, layers)]
    faults += [
        f"{a} no longer imports {b}; take the pair out of the allowed list in {table}"
        for a, b in sorted(allowed)
        if (a, b) not in pairs
    ]
    faults += [
        f"layer {layer} has no name in {table}"
        for layer in sorted(set(layers.values()) - set(names))
    ]
    for path in files_of(package):
        relative = path.relative_to(package)
        declared = _declared_layer(path)
        unit = unit_of(relative, modules)
        if declared is not None and unit in layers and declared != layers[unit]:
            faults.append(
                f"{relative.as_posix()} states LAYER {declared}; {table} gives {unit}"
                f" layer {layers[unit]}"
            )
    return faults
