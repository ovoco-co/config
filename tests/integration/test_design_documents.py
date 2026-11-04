"""The design documents report on a Feature the test makes on the evaluation server."""

import base64
import json
import os
import urllib.request
from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.ado import Client

pytestmark = pytest.mark.integration

FIELD = "Custom.DesignDocument"


def listed(folder: Path, capsys: pytest.CaptureFixture[str]) -> set[int]:
    """Load the work items, run the report, and return the Features it lists."""
    assert cli.main(["--workspace", str(folder), "record", "load", "work-items"]) in (0, 1)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "--json", "status", "design-documents"]) in (0, 1)
    return {int(r["Feature"]) for r in json.loads(capsys.readouterr().out)["rows"]}


def test_a_feature_with_no_design_document_is_listed_until_its_field_is_set(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (tmp_path / "settings.toml").write_text(
        source.read_text().replace(
            "[work_tracking]\n", f'[work_tracking]\ndesign_document_field = "{FIELD}"\n', 1
        )
    )
    assert cli.main(["--workspace", str(tmp_path), "record", "create"]) == 0
    s = settings.load(tmp_path)
    assert s.design_document_field == FIELD
    collection, project = s.require_work_tracking()
    token = os.environ[s.token_variable]
    auth = "Basic " + base64.b64encode(f":{token}".encode()).decode()
    item = Client(collection, token).create_work_item(
        project, "Feature", {"System.Title": "cm-kit design document test"}
    )
    try:
        assert item in listed(tmp_path, capsys)
        named = urllib.request.Request(
            f"{collection}/_apis/wit/workitems/{item}?api-version=7.0",
            data=json.dumps(
                [{"op": "add", "path": f"/fields/{FIELD}", "value": "SDD-14 rev B"}]
            ).encode(),
            method="PATCH",
            headers={"Authorization": auth, "Content-Type": "application/json-patch+json"},
        )
        urllib.request.urlopen(named, timeout=60).close()
        assert item not in listed(tmp_path, capsys)
    finally:
        gone = urllib.request.Request(
            f"{collection}/_apis/wit/workitems/{item}?api-version=7.0",
            method="DELETE",
            headers={"Authorization": auth},
        )
        urllib.request.urlopen(gone, timeout=60).close()
