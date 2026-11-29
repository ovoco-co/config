"""cm pipeline ready reads Mission-Planning's integration branch on the server."""

import os
import tomllib
from pathlib import Path

import pytest

from cmkit import cli

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not os.environ.get("CM_TEST_WORKSPACE"), reason="CM_TEST_WORKSPACE names no test workspace"
    ),
]
SETTINGS = """[workspace]
name = "Mission-Planning"
network = "north"

[work_tracking]
collection = "{collection}"
project = "Mission-Planning"
token_variable = "{token}"

[code]
repository = "Mission-Planning"
integration_branch = "DevMaster"
"""


def test_mission_planning_reports_its_last_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    tracking = tomllib.loads(source.read_text(encoding="utf-8"))["work_tracking"]
    (tmp_path / "settings.toml").write_text(
        SETTINGS.format(collection=tracking["collection"], token=tracking["token_variable"]),
        encoding="utf-8",
    )
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    monkeypatch.delenv("TF_BUILD", raising=False)
    code = cli.main(
        ["--workspace", str(tmp_path), "pipeline", "ready", "--repository", "Mission-Planning"]
    )
    out = capsys.readouterr().out
    assert "Integration branch   DevMaster" in out
    ready = "Ready                yes" in out
    assert ready or "Ready                no" in out
    assert code == (0 if ready else 1)
    if ready:
        assert "Failed step          none" in out
        assert "Flagged commits      0" in out
    assert sorted(p.name for p in tmp_path.iterdir()) == ["settings.toml"]
