import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    shutil.copy(ROOT / ".gitignore", tmp_path / ".gitignore")
    return tmp_path


def ignored(repository: Path, path: str) -> bool:
    found = subprocess.run(
        ["git", "-C", str(repository), "check-ignore", "-q", "--no-index", path], check=False
    )
    return found.returncode == 0


def test_the_setup_pattern_is_tracked_and_the_rest_of_src_stays_out(repository: Path) -> None:
    assert not ignored(repository, "src/setup/LAYOUT.md")
    assert not ignored(repository, "src/setup/settings/cm-kit-settings.toml")
    assert ignored(repository, "src/notes.md")
    assert ignored(repository, "src/other/file.txt")
