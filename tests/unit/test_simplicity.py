"""The code of the modules' commands and handlers is plain: no conditional nested in another."""

import ast
import importlib
from pathlib import Path

import cmkit
from cmkit.errors import Failure

PACKAGE = Path(cmkit.__file__).parent
WRITTEN = [
    *PACKAGE.glob("*/handlers.py"),
    *PACKAGE.glob("*_handlers.py"),
    *PACKAGE.glob("*/commands.py"),
    *PACKAGE.glob("*_commands.py"),
    *(
        PACKAGE / name
        for name in (
            "api.py",
            "cli.py",
            "extensions.py",
            "gates.py",
            "layers.py",
            "change/flags.py",
            "change/review.py",
            "governance/confirmation.py",
        )
    ),
]


def test_the_modules_code_nests_no_conditional_expression() -> None:
    nested = [
        f"{path.relative_to(PACKAGE).as_posix()}:{node.lineno}"
        for path in WRITTEN
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.IfExp)
        and any(isinstance(part, ast.IfExp) for part in (node.body, node.orelse))
    ]
    assert nested == []


def _rewraps(handler: ast.ExceptHandler) -> bool:
    """Return whether the except clause does nothing but raise Failure(str(error)) from it."""
    if len(handler.body) != 1 or not isinstance(handler.body[0], ast.Raise):
        return False
    return ast.unparse(handler.body[0]) == f"raise Failure(str({handler.name})) from {handler.name}"


def test_no_handler_turns_a_failure_into_a_failure() -> None:
    redundant = []
    for path in [*PACKAGE.glob("*/handlers.py"), *PACKAGE.glob("*_handlers.py")]:
        module = importlib.import_module(
            "cmkit." + path.relative_to(PACKAGE).with_suffix("").as_posix().replace("/", ".")
        )
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ExceptHandler) or node.type is None or not _rewraps(node):
                continue
            listed = node.type.elts if isinstance(node.type, ast.Tuple) else [node.type]
            for named in listed:
                caught = eval(ast.unparse(named), vars(module))  # noqa: S307 - a name of the module
                if isinstance(caught, type) and issubclass(caught, Failure):
                    redundant.append(f"{path.relative_to(PACKAGE).as_posix()}:{named.lineno}")
    assert redundant == []
