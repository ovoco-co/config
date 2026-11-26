"""cm pipeline definitions lists each pipeline on the collection that runs ATC."""

import json
import os
from pathlib import Path

import pytest

from cmkit import cli

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not os.environ.get("CM_TEST_WORKSPACE"), reason="CM_TEST_WORKSPACE names no test workspace"
    ),
]


def test_every_atc_definition_has_a_row(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = Path(os.environ["CM_TEST_WORKSPACE"])
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    monkeypatch.delenv("TF_BUILD", raising=False)
    code = cli.main(["--workspace", str(folder), "--json", "pipeline", "definitions"])
    rows = {r["definition"]: r for r in json.loads(capsys.readouterr().out)}
    assert code == 0
    assert {14, 58, 120, 217, 299, 456} <= set(rows)
    assert rows[58]["repository"] == "Mission-Planning" and not rows[58]["listed"]
    assert rows[120]["listed"] and rows[120]["branch"] == "DevMaster"
    assert rows[14]["note"] == "disabled"
