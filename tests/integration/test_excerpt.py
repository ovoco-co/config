"""Loads the rehearsal commits' files and produces the component list of an approved change."""

import json
import os
from pathlib import Path

import pytest

from cmkit import cli
from tests.integration.default_repository import default_repository

pytestmark = pytest.mark.integration


def out(capsys: pytest.CaptureFixture[str], workspace: Path, *argv: str) -> tuple[int, object]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(workspace), "--json", *argv])
    return code, json.loads(capsys.readouterr().out)


def test_the_files_load_once_and_a_change_gets_its_components(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (tmp_path / "settings.toml").write_text(source.read_text())
    assert cli.main(["--workspace", str(tmp_path), "record", "create"]) == 0
    assert cli.main(["--workspace", str(tmp_path), "record", "load", "work-items"]) in (0, 1)
    assert cli.main(["--workspace", str(tmp_path), "record", "load", "code"]) == 0
    code, first = out(capsys, tmp_path, "record", "load", "files")
    assert code == 0 and isinstance(first, dict)
    assert first["new"]["commit_scan"] == first["read"]["commit"] >= 14
    assert first["new"]["commit_file"] >= 14
    code, again = out(capsys, tmp_path, "record", "load", "files")
    assert isinstance(again, dict) and again["new"] == {"commit_scan": 0, "commit_file": 0}

    _, branch = out(capsys, tmp_path, "change", "list", *default_repository(tmp_path))
    assert isinstance(branch, list)
    # The oldest authorized change: later work on the test project adds changes above it.
    change = [r["Change"] for r in branch if r["Status"] == "authorized"][-1]
    (tmp_path / "map.csv").write_text("Pattern,Component\n*.txt,Text Files\n")
    (tmp_path / "if.csv").write_text("Interface,Side A,Side B\nText feed,Text Files,Reader\n")
    assert (
        cli.main(["--workspace", str(tmp_path), "excerpt", "map", str(tmp_path / "map.csv")]) == 0
    )
    assert (
        cli.main(["--workspace", str(tmp_path), "excerpt", "interfaces", str(tmp_path / "if.csv")])
        == 0
    )
    code, listed = out(capsys, tmp_path, "excerpt", "components", str(change))
    assert code == 0 and isinstance(listed, dict)
    assert listed["names"] == [["component", "Text Files"], ["interface", "Text feed"]]
    assert listed["unmapped"] == [] and Path(listed["file"]).read_text().startswith("Kind,Name")
