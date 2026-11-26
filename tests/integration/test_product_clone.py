"""A command whose workspace is a real product repository's clone is refused, and writes nothing."""

import os
import subprocess
from pathlib import Path

import pytest

from cmkit import cli

CLONE = "CM_TEST_PRODUCT_CLONE"

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not os.environ.get(CLONE), reason=f"{CLONE} names no product clone"),
]


def status(folder: Path) -> str:
    """Return git's short status of the clone, with the files it does not track."""
    done = subprocess.run(
        [
            "git",
            "--no-optional-locks",
            "-C",
            str(folder),
            "status",
            "--short",
            "--untracked-files=all",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout


def test_clone_of_listed_repository_is_refused_and_unchanged(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    clone = Path(os.environ[CLONE])
    before = status(clone)
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    monkeypatch.delenv("TF_BUILD", raising=False)
    monkeypatch.delenv("CM_PINNED_RUN", raising=False)
    code = cli.main(["--workspace", str(clone), "pipeline", "runs"])
    assert code == 2
    assert "which its settings list as a product repository" in capsys.readouterr().err
    assert status(clone) == before
