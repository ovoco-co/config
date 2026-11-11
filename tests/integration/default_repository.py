"""The option that names a workspace's default repository, for a test that reads one branch."""

from pathlib import Path

from cmkit import settings


def default_repository(workspace: Path) -> list[str]:
    """Return `--repository` with the default repository's name, as the settings file gives it."""
    return ["--repository", settings.load(workspace).repository or ""]
