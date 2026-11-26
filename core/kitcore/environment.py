"""A workspace's environment: a Python environment built from a wheel folder for one version."""

import os
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from importlib.metadata import Distribution, distributions
from pathlib import Path

from kitcore.messages import message_of

WINDOWS = os.name == "nt"


class BuildFailed(Exception):
    """An environment could not be built; the message names what failed, and no folder is left."""


def folder(envs: Path, kit: str, version: str) -> Path:
    """Return the folder of a kit version's environment in a folder of environments."""
    return envs / f"{kit}-{version}"


def command(env: Path, name: str, windows: bool = WINDOWS) -> Path:
    """Return the path of a command in an environment."""
    return env / "Scripts" / f"{name}.exe" if windows else env / "bin" / name


def _tail(error: subprocess.CalledProcessError) -> str:
    text = (error.stderr or error.stdout or "").strip().splitlines()
    return text[-1] if text else f"exit {error.returncode}"


def build(
    env: Path, wheels: Path, requirement: str | Sequence[str], python: str = sys.executable
) -> None:
    """Build an environment and install requirements into it from a wheel folder alone.

    Outcomes: the environment built; BuildFailed where the environment cannot be made or the
    requirement cannot be installed, with the folder removed.
    """
    try:
        subprocess.run([python, "-m", "venv", str(env)], check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError) as error:
        shutil.rmtree(env, ignore_errors=True)
        reason = (
            _tail(error) if isinstance(error, subprocess.CalledProcessError) else message_of(error)
        )
        raise BuildFailed(f"The environment {env} could not be made: {reason}") from error
    install = [
        str(command(env, "python")),
        "-m",
        "pip",
        "install",
        "--quiet",
        "--disable-pip-version-check",
        "--no-index",
        "--find-links",
        str(wheels),
        *([requirement] if isinstance(requirement, str) else requirement),
    ]
    try:
        subprocess.run(install, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        shutil.rmtree(env, ignore_errors=True)
        raise BuildFailed(
            f"{_named(requirement)} could not be installed from {wheels}: {_tail(error)}"
        ) from error


def _named(requirement: str | Sequence[str]) -> str:
    return requirement if isinstance(requirement, str) else ", ".join(requirement)


def run(program: Path, arguments: list[str], variables: Mapping[str, str]) -> int:
    """Run a program with arguments and extra environment variables; return its exit code."""
    return subprocess.run(
        [str(program), *arguments], env={**os.environ, **variables}, check=False
    ).returncode


def site_packages(env: Path) -> list[Path]:
    """Return an environment's site-packages folders, on Windows or on Linux."""
    found = [env / "Lib" / "site-packages", *sorted(env.glob("lib/python*/site-packages"))]
    return [path for path in found if path.is_dir()]


def installed(env: Path) -> list[Distribution]:
    """Return the distributions installed in an environment."""
    return list(distributions(path=[str(path) for path in site_packages(env)]))
