"""The backup files a test's database leaves in the test area's backup folder, and their removal."""

from pathlib import Path


def remove_backups(folder: Path, name: str) -> None:
    """Delete the backup files of one test database from the test area's backup folder."""
    for path in folder.glob(f"{name}_*.bak"):
        path.unlink()
