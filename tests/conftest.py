"""Shared fixtures: each test runs in its own empty folder, with no workspace from outside."""

from collections.abc import Iterator
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Run the test in an empty folder, with CM_WORKSPACE and the token variable unset."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    monkeypatch.delenv("CM_TOKEN", raising=False)
    yield tmp_path
