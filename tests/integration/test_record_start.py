"""Runs start, resume, and a dry restart on a round trip's workspace folder, changing no file."""

import hashlib
import json
import os
import sqlite3
from pathlib import Path

import pytest

from cmkit import cli, settings, workspace

pytestmark = pytest.mark.integration


@pytest.fixture
def folder() -> Path:
    named = os.environ.get("CM_ROUND_TRIP_WORKSPACE")
    if not named:
        pytest.skip("CM_ROUND_TRIP_WORKSPACE names no workspace folder")
    # Bring the folder up to this kit's record types, as an upgrade does after an install
    assert cli.main(["--workspace", named, "record", "create"]) == 0
    return Path(named)


def hashes(folder: Path) -> dict[str, str]:
    # The lock file is the kit's own, empty, and made by the first command that takes the lock
    return {
        str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.rglob("*"))
        if path.is_file() and ".git" not in path.parts and path.name != workspace.LOCK_FILE
    }


def own_values(folder: Path) -> list[str]:
    found = settings.load(folder)
    argv = ["--name", found.name, "--network", found.network]
    if found.collection and found.project:
        argv += ["--collection", found.collection, "--project", found.project]
        argv += ["--token-variable", found.token_variable]
    if found.repository:
        argv += ["--repository", found.repository]
        argv += ["--integration-branch", found.integration_branch]
    return argv


def test_start_with_the_folders_own_values_reads_already_started(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = hashes(folder)
    code = cli.main(["--workspace", str(folder), "record", "start", *own_values(folder)])
    assert code == 0
    assert "is already started" in capsys.readouterr().out
    assert hashes(folder) == before


def test_start_with_another_network_names_the_line_and_changes_nothing(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = hashes(folder)
    argv = own_values(folder)
    argv[3] = argv[3] + "-other"
    code = cli.main(["--workspace", str(folder), "record", "start", *argv])
    assert code == 2
    assert "workspace.network: the file has" in capsys.readouterr().err
    assert hashes(folder) == before


def test_resume_reads_the_folders_workspace_and_its_latest_load(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = hashes(folder)
    code = cli.main(["--workspace", str(folder), "--json", "record", "resume"])
    assert code in (0, 1)
    body = json.loads(capsys.readouterr().out)
    steps = {s["step"]: s for s in body["steps"]}
    found = settings.load(folder)
    assert steps["S2"]["shown_by"].startswith(f"{found.name}, {found.network}")
    with sqlite3.connect(folder / "record.db") as db:
        latest = db.execute(
            "SELECT MAX(finished) FROM load_run WHERE loader = 'work-items' AND dry_run = 0"
        ).fetchone()[0]
    if latest:
        assert steps["S4"]["shown_by"] == f"work-items load finished {latest}"
    assert hashes(folder) == before


def test_a_dry_restart_lists_the_rows_and_the_settings_file_kept(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = hashes(folder)
    code = cli.main(["--workspace", str(folder), "--json", "record", "restart", "--dry-run"])
    out = capsys.readouterr().out
    assert code == 0
    if out.startswith("Nothing to empty"):
        return
    body = json.loads(out)
    assert {"entry": "settings.toml", "note": ""} in body["kept"]
    assert body["emptied"] is False
    assert hashes(folder) == before
