"""Run the repository's gate with the Python of its own environment, .venv."""

import subprocess
import sys
from pathlib import Path


def python_of(repository: Path, system: str) -> Path | None:
    """Return the Python of the repository's .venv on this system, or None where there is none."""
    if system == "win32":
        python = repository / ".venv" / "Scripts" / "python.exe"
    else:
        python = repository / ".venv" / "bin" / "python"
    return python if python.is_file() else None


def main(argv: list[str], repository: Path) -> int:
    """Run kitcore.gate in the repository's environment with the arguments, and return its code."""
    python = python_of(repository, sys.platform)
    if python is None:
        print("no Python environment at .venv; create it, then run check.py again", file=sys.stderr)
        return 2
    command = [str(python), "-m", "kitcore.gate", "--repository", str(repository), *argv]
    return subprocess.run(command).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], Path(__file__).resolve().parent))
