"""Creates Features and branches in the rehearsal project, checks them, and removes them."""

import base64
import json
import os
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit import ado, cli, settings

pytestmark = pytest.mark.integration

DOCUMENT = """# [#IT-{stamp}-{n}] Integration test change request {n}

| Field | Value |
|---|---|
| Type | Change Request (CR) |
| Formal Number | IT-{stamp}-{n} |
| CR Type | ER Perfective |
| Requirement Reference | 3900/208-1 |
"""


def _call(s: settings.Settings, url: str, method: str = "GET", body: object = None) -> object:
    token = os.environ[s.token_variable]
    auth = "Basic " + base64.b64encode(f":{token}".encode()).decode()
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={"Authorization": auth})
    if body is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=60) as response:
        text = response.read()
        return json.loads(text) if text else None


@pytest.fixture
def workspace(tmp_path: Path) -> Iterator[tuple[Path, settings.Settings, str]]:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (tmp_path / "settings.toml").write_text(source.read_text())
    assert cli.main(["--workspace", str(tmp_path), "record", "create"]) == 0
    s = settings.load(tmp_path)
    stamp = time.strftime("%Y%m%d%H%M%S")
    export = tmp_path / "export"
    export.mkdir()
    for n in (1, 2):
        (export / f"IT-{stamp}-{n}.md").write_text(DOCUMENT.format(stamp=stamp, n=n))
    yield tmp_path, s, stamp
    collection, project = s.require_work_tracking()
    client = ado.Client(collection, os.environ[s.token_variable])
    repository_id, _ = client.repository(project, s.require_repository())
    number_field = s.field_map[s.number_field]
    found = client.find_by_field(
        project, s.feature_type, number_field, [f"IT-{stamp}-1", f"IT-{stamp}-2"]
    )
    for feature_id in found.values():
        commit = client.ref(project, repository_id, str(feature_id))
        if commit:
            _call(
                s,
                f"{collection}/{project}/_apis/git/repositories/{repository_id}/refs?api-version=7.0",
                "POST",
                [
                    {
                        "name": f"refs/heads/{feature_id}",
                        "oldObjectId": commit,
                        "newObjectId": ado.ZERO,
                    }
                ],
            )
        _call(
            s,
            f"{collection}/{project}/_apis/wit/workitems/{feature_id}?destroy=true&api-version=7.0",
            "DELETE",
        )


def test_create_makes_features_and_branches_checks_them_and_a_second_run_finds_them(
    workspace: tuple[Path, settings.Settings, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, s, stamp = workspace
    assert cli.main(["--workspace", str(folder), "intake", "convert", str(folder / "export")]) == 0
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "--json", "intake", "create"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert [(r["outcome"], r["branch"]) for r in report["rows"]] == [("created", "created")] * 2
    collection, project = s.require_work_tracking()
    client = ado.Client(collection, os.environ[s.token_variable])
    repository_id, project_id = client.repository(project, s.require_repository())
    number_field = s.field_map[s.number_field]
    for row in report["rows"]:
        item = client.work_items(
            [row["feature_id"]], ["System.Title", number_field, "Custom.CRType"]
        )[0]
        assert item["fields"][number_field] == row["number"]
        assert item["fields"]["Custom.CRType"] == "ER Perfective"
        assert item["fields"]["System.Title"].startswith(row["number"])
        assert client.ref(project, repository_id, str(row["feature_id"])) == client.ref(
            project, repository_id, s.integration_branch
        )
        relations = _call(
            s,
            f"{collection}/_apis/wit/workitems/{row['feature_id']}?$expand=relations&api-version=7.0",
        )
        assert isinstance(relations, dict)
        urls = [r["url"].lower() for r in relations.get("relations", [])]
        assert (
            f"vstfs:///git/ref/{project_id}%2f{repository_id}%2fgb{row['feature_id']}".lower()
            in urls
        )
    assert cli.main(["--workspace", str(folder), "--json", "intake", "create"]) == 0
    again = json.loads(capsys.readouterr().out)
    assert [(r["outcome"], r["branch"]) for r in again["rows"]] == [("found", "found")] * 2
