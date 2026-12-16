"""The writers check: only the listed modules send a write to the CM database."""

import ast
from pathlib import Path

WRITES = {"INSERT", "UPDATE", "DELETE", "MERGE", "CREATE", "DROP", "ALTER", "TRUNCATE", "EXEC"}


def package_modules(repository: Path, package: str) -> dict[str, str]:
    """Return the text of each module in the kit's package, by path, leaving out its tests."""
    found = {}
    for path in sorted((repository / package).rglob("*.py")):
        relative = path.relative_to(repository).as_posix()
        if "tests" not in relative.split("/"):
            found[relative] = path.read_text(encoding="utf-8")
    return found


def writer_hits(modules: dict[str, str], writers: tuple[str, ...]) -> list[str]:
    """Return each write to the database in a module outside the writer list, by file and line."""
    trees = {path: ast.parse(text) for path, text in modules.items()}
    connectors = {_dotted(path) for path, tree in trees.items() if _imports(tree, {"pytds"})}
    hits = []
    for path, tree in trees.items():
        if path in writers or _imports(tree, {"sqlite3"}):
            continue
        # only a module that reaches SQL Server, itself or through the kit's module that does
        if not (_imports(tree, {"pytds"}) or _imports(tree, connectors)):
            continue
        for line, text in _strings(tree):
            words = text.split()
            if len(words) > 1 and words[0] in WRITES:
                hits.append(f"{path}:{line}: {words[0]}")
    return hits


def _dotted(path: str) -> str:
    """Return a module's dotted name from its path in the repository."""
    return path.removesuffix(".py").replace("/", ".")


def _imports(tree: ast.Module, names: set[str]) -> bool:
    """Return whether a module imports one of the named modules, by any form of import."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(a.name in names for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module in names or any(f"{node.module}.{a.name}" in names for a in node.names):
                return True
    return False


def _strings(tree: ast.Module) -> list[tuple[int, str]]:
    """Return each string in a module with its line, an f-string by its leading text."""
    inner = {
        id(part)
        for node in ast.walk(tree)
        if isinstance(node, ast.JoinedStr)
        for part in node.values
    }
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in inner:
            found.append((node.lineno, node.value))
        elif isinstance(node, ast.JoinedStr) and node.values:
            first = node.values[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                found.append((node.lineno, first.value))
    return sorted(found)
