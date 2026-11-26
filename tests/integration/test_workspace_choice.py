"""A command run in one real workspace while CM_WORKSPACE names another is refused."""

import hashlib
import os
from pathlib import Path

import pytest

from cmkit import cli

VARIABLE = "CM_TEST_VARIABLE_WORKSPACE"
CURRENT = "CM_TEST_CURRENT_WORKSPACE"

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not (os.environ.get(VARIABLE) and os.environ.get(CURRENT)),
        reason=f"{VARIABLE} and {CURRENT} name no two workspaces",
    ),
]


def digest(folder: Path) -> str:
    """Return the SHA-256 of the workspace's store, or nothing where it has none."""
    store = folder / "record.db"
    return hashlib.sha256(store.read_bytes()).hexdigest() if store.is_file() else ""


def test_mismatched_variable_refuses_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    named, here = Path(os.environ[VARIABLE]), Path(os.environ[CURRENT])
    before = (digest(named), digest(here))
    monkeypatch.setenv("CM_WORKSPACE", str(named))
    monkeypatch.delenv("TF_BUILD", raising=False)
    monkeypatch.delenv("CM_PINNED_RUN", raising=False)
    monkeypatch.chdir(here)
    code = cli.main(["intake", "list"])
    err = capsys.readouterr().err
    assert code == 2
    assert f"CM_WORKSPACE names {named}" in err
    assert (digest(named), digest(here)) == before
