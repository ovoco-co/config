"""Reads a real field through the work item load and checks the requests against a register."""

import json
import os
from pathlib import Path

import pytest

from cmkit import cli

pytestmark = pytest.mark.integration

LINES = (
    "\n[service]\n"
    'request_type = "User Story"\n'
    'change_type = "Feature"\n'
    'service_field = "System.AreaPath"\n'
)


def test_the_work_item_load_reads_the_named_field_and_the_requests_name_their_service(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (tmp_path / "settings.toml").write_text(source.read_text() + LINES)
    (tmp_path / "services.csv").write_text(
        "Service,Owner,Host,Version,Support End,Depends On,Criticality\n"
        "Rehearsal-Features,Owner,host,1,,,Low\n"
    )
    base = ["--workspace", str(tmp_path)]
    assert cli.main([*base, "record", "create"]) == 0
    assert cli.main([*base, "record", "load", "work-items"]) in (0, 1)
    assert cli.main([*base, "service", "register", str(tmp_path / "services.csv")]) == 0
    capsys.readouterr()
    code = cli.main([*base, "--json", "service", "requests"])
    rows = json.loads(capsys.readouterr().out)["rows"]
    assert code == 0 and rows
    assert {r["Service"] for r in rows} == {"Rehearsal-Features"}
    assert {r["Kind"] for r in rows} <= {"request", "change"}
    assert any(r["Decided by"] for r in rows if r["State"] == "Approved")
