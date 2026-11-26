"""The gate's settings: the steps and lists a repository keeps under [tool.kit-gate]."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class BadSettings(Exception):
    """Settings the gate cannot run on; the message names the file and what is wrong."""


@dataclass(frozen=True)
class Step:
    """One named check: its commands, the tool it needs, and what it adds to the environment."""

    name: str
    commands: tuple[tuple[str, ...], ...]
    kind: str = "run"
    tool: str = ""
    env: dict[str, str] = field(default_factory=dict)
    pytest: bool = False
    compare_with: str = ""
    # a writers step of another package than the gate's: that package and its writers
    package: str = ""
    writers: tuple[str, ...] = ()


@dataclass(frozen=True)
class GateSettings:
    """The steps in run order, the allowed skips, the database writers, and the build output."""

    steps: tuple[Step, ...]
    package: str = ""
    allowed_skips: dict[str, str] = field(default_factory=dict)
    database_writers: tuple[str, ...] = ()
    build_output: tuple[str, ...] = ()


def _step(table: dict[str, Any]) -> Step:
    """Return one step from its table in the settings file."""
    return Step(
        name=str(table["name"]),
        commands=tuple(tuple(str(word) for word in command) for command in table["commands"]),
        kind=str(table.get("kind", "run")),
        tool=str(table.get("tool", "")),
        env={str(key): str(value) for key, value in table.get("env", {}).items()},
        pytest=bool(table.get("pytest", False)),
        compare_with=str(table.get("compare-with", "")),
        package=str(table.get("package", "")),
        writers=tuple(str(item) for item in table.get("database-writers", [])),
    )


def find(repository: Path) -> Path:
    """Return the pyproject.toml that holds a repository's gate settings, at its top or in lab."""
    candidates = (repository / "pyproject.toml", repository / "lab" / "pyproject.toml")
    for path in candidates:
        if path.is_file():
            with path.open("rb") as file:
                if "kit-gate" in tomllib.load(file).get("tool", {}):
                    return path
    raise BadSettings(f"no [tool.kit-gate] in {candidates[0]} or {candidates[1]}")


def read(path: Path, repository: Path | None = None) -> GateSettings:
    """Return the gate's settings from a pyproject.toml, its paths checked in the repository."""
    root = path.parent if repository is None else repository
    with path.open("rb") as file:
        table = tomllib.load(file).get("tool", {}).get("kit-gate")
    if table is None:
        raise BadSettings(f"{path.name} has no [tool.kit-gate] table")
    steps = tuple(_step(step) for step in table.get("steps", []))
    names = [step.name for step in steps]
    for name in names:
        if names.count(name) > 1:
            raise BadSettings(f"{path.name}: the step {name} is named twice")
    skips = {str(k): str(v).strip() for k, v in table.get("allowed-skips", {}).items()}
    for test, reason in skips.items():
        if not reason:
            raise BadSettings(f"{path.name}: the allowed skip {test} has no reason")
    writers = tuple(str(item) for item in table.get("database-writers", []))
    for writer in [*writers, *(w for step in steps for w in step.writers)]:
        if not (root / writer).is_file():
            raise BadSettings(f"{path.name}: the database writer {writer} does not exist")
    return GateSettings(
        steps=steps,
        package=str(table.get("package", "")),
        allowed_skips=skips,
        database_writers=writers,
        build_output=tuple(str(item) for item in table.get("build-output", [])),
    )
