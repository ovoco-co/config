import ast
from pathlib import Path

CMKIT = Path(__file__).resolve().parents[2] / "cmkit"
NAMES = {
    "record.db",
    "settings.toml",
    "cm-local.toml",
    "output",
    "cm.lock",
    "backups",
    "workspace.toml",
    "envs",
}
CONSTANTS = {"STORE_FILE", "SETTINGS_FILE", "LOCAL_FILE", "LOCK_FILE", "WORKSPACE_FILE", "ENVS"}
ALLOWED = {"workspace.py"}


def _named(node: ast.AST) -> bool:
    """Return whether a node is a workspace file's name or a constant that names one."""
    return (
        (isinstance(node, ast.Constant) and node.value in NAMES)
        or (isinstance(node, ast.Name) and node.id in CONSTANTS)
        or (isinstance(node, ast.Attribute) and node.attr in CONSTANTS)
    )


def _joining(node: ast.Call) -> bool:
    """Return whether a call joins paths: Path(...), a joinpath, or os.path.join."""
    called = node.func
    if isinstance(called, ast.Name):
        return called.id in {"Path", "PurePath", "PureWindowsPath"}
    if isinstance(called, ast.Attribute):
        return called.attr in {"joinpath", "join"} and not (
            isinstance(called.value, ast.Constant) and isinstance(called.value.value, str)
        )
    return False


def _joins(source: str) -> list[int]:
    """Return the lines where a workspace file's name is joined to a path."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and _named(node.right):
            found.add(node.lineno)
        if isinstance(node, ast.Call) and _joining(node):
            method = isinstance(node.func, ast.Attribute) and node.func.attr == "joinpath"
            if any(_named(a) for a in node.args[0 if method else 1 :]):
                found.add(node.lineno)
    return sorted(found)


def test_no_code_outside_the_workspace_module_joins_a_workspace_files_name() -> None:
    found = [
        f"{path.relative_to(CMKIT.parent)}:{line}"
        for path in sorted(CMKIT.rglob("*.py"))
        if path.relative_to(CMKIT).as_posix() not in ALLOWED
        for line in _joins(path.read_text(encoding="utf-8"))
    ]
    assert found == []


def test_the_paths_test_finds_a_join_of_the_store_file() -> None:
    sample = 'from pathlib import Path\nstore = Path("w") / "record.db"\nx = folder / STORE_FILE\n'
    assert _joins(sample) == [2, 3]


def test_the_paths_test_passes_a_join_of_a_folder_inside_the_output_folder() -> None:
    assert _joins('out = settings.output_folder / "records"\n') == []


def test_the_paths_test_finds_a_join_by_call() -> None:
    sample = (
        'a = Path(folder, "record.db")\n'
        "b = folder.joinpath(store.STORE_FILE)\n"
        'c = os.path.join(folder, "output")\n'
        'd = ", ".join(["output", "x"])\n'
    )
    assert _joins(sample) == [1, 2, 3]


def test_the_paths_test_fails_a_join_of_the_lock_or_the_backups_folder() -> None:
    sample = 'a = folder / "cm.lock"\nb = folder / "backups"\nc = folder / LOCK_FILE\n'
    assert len(_joins(sample)) == 3
