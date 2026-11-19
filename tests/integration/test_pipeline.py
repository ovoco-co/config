"""Runs the gate and the link step against the rehearsal repository and leaves it as it was."""

import base64
import json
import os
import re
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit import ado, cli, settings
from tests.integration.default_repository import default_repository

pytestmark = pytest.mark.integration


def _call(
    s: settings.Settings,
    url: str,
    method: str = "GET",
    body: object = None,
    ctype: str = "application/json",
) -> object:
    token = os.environ[s.token_variable]
    auth = "Basic " + base64.b64encode(f":{token}".encode()).decode()
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={"Authorization": auth})
    if body is not None:
        request.add_header("Content-Type", ctype)
    with urllib.request.urlopen(request, timeout=60) as response:
        text = response.read()
        return json.loads(text) if text else None


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (tmp_path / "settings.toml").write_text(source.read_text())
    return tmp_path


def test_gate_exits_0_on_an_authorized_commit_and_1_on_the_direct_commit(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--workspace", str(workspace), "record", "create"]) == 0
    assert cli.main(["--workspace", str(workspace), "record", "load", "work-items"]) in (0, 1)
    assert cli.main(["--workspace", str(workspace), "record", "load", "code"]) == 0
    capsys.readouterr()
    cli.main(
        ["--workspace", str(workspace), "--json", "change", "list", *default_repository(workspace)]
    )
    rows = json.loads(capsys.readouterr().out)
    # The oldest authorized commit: later work on the test project adds commits above it.
    authorized = [r["Commit"] for r in rows if r["Status"] == "authorized"][-1]
    direct = next(r["Commit"] for r in rows if r["Status"] == "unauthorized")
    gate = ["--workspace", str(workspace), "pipeline", "gate", "--commit"]
    assert cli.main([*gate, authorized]) == 1
    assert "Flagged commits beneath it:" in capsys.readouterr().out
    control = ["governance", "control", "2026-10-07", "--by", "Dana Lead", "--reason", "Start"]
    assert cli.main(["--workspace", str(workspace), *control]) == 0
    clone = workspace / "clone"
    clone.mkdir()
    text = (workspace / "settings.toml").read_text()
    shared = re.search(r'^clone = ".*"$', text, re.M)
    assert shared is not None
    (workspace / "settings.toml").write_text(
        text.replace(shared.group(0), f'clone = "{clone.as_posix()}"')
    )
    assert cli.main(["--workspace", str(workspace), "governance", "decisions"]) == 0
    written = clone / "cm-decisions.json"
    (workspace / "cm-decisions.json").write_text(written.read_text())
    (workspace / "record.db").unlink()
    assert cli.main([*gate, authorized]) == 0
    assert "Flagged commits beneath it:" not in capsys.readouterr().out
    assert cli.main([*gate, direct]) == 1
    files = sorted((workspace / "output" / "evidence").glob("gate-*.json"))
    assert len(files) == 3
    assert json.loads(files[0].read_text())["loads"]["code"]["read"]["commit"] >= 14


@pytest.fixture
def pull_request(workspace: Path) -> Iterator[tuple[Path, settings.Settings, int, int]]:
    s = settings.load(workspace)
    collection, project = s.require_work_tracking()
    client = ado.Client(collection, os.environ[s.token_variable])
    repository_id, project_id = client.repository(project, s.require_repository())
    work_item = 219
    created = _call(
        s,
        f"{collection}/{project}/_apis/git/repositories/{repository_id}/pullrequests?api-version=7.0",
        "POST",
        {
            "sourceRefName": f"refs/heads/{work_item}",
            "targetRefName": f"refs/heads/{s.integration_branch}",
            "title": "Link step rehearsal",
        },
    )
    assert isinstance(created, dict)
    pr = int(created["pullRequestId"])
    yield workspace, s, pr, work_item
    _call(
        s,
        f"{collection}/{project}/_apis/git/repositories/{repository_id}/pullrequests/{pr}?api-version=7.0",
        "PATCH",
        {"status": "abandoned"},
    )
    item = client.work_item_relations(work_item)
    url = f"vstfs:///Git/PullRequestId/{project_id}%2F{repository_id}%2F{pr}".lower()
    for index, relation in enumerate(item.get("relations", [])):
        if str(relation.get("url", "")).lower() == url:
            _call(
                s,
                f"{collection}/_apis/wit/workitems/{work_item}?api-version=7.0",
                "PATCH",
                [{"op": "remove", "path": f"/relations/{index}"}],
                "application/json-patch+json",
            )
            break


def test_link_links_then_finds_it_linked_already(
    pull_request: tuple[Path, settings.Settings, int, int], capsys: pytest.CaptureFixture[str]
) -> None:
    workspace, s, pr, work_item = pull_request
    collection, _ = s.require_work_tracking()
    client = ado.Client(collection, os.environ[s.token_variable])
    before = len(client.work_item_relations(work_item).get("relations", []))
    assert (
        cli.main(
            [
                "--workspace",
                str(workspace),
                "pipeline",
                "link",
                "--pull-request",
                str(pr),
                "--dry-run",
            ]
        )
        == 0
    )
    assert capsys.readouterr().out.strip() == f"Would link pull request {pr} to {work_item}"
    assert (
        cli.main(["--workspace", str(workspace), "pipeline", "link", "--pull-request", str(pr)])
        == 0
    )
    assert capsys.readouterr().out.strip() == f"Pull request {pr} linked to {work_item} (Feature)"
    assert len(client.work_item_relations(work_item).get("relations", [])) == before + 1
    assert (
        cli.main(["--workspace", str(workspace), "pipeline", "link", "--pull-request", str(pr)])
        == 0
    )
    assert capsys.readouterr().out.strip() == f"Pull request {pr} is linked to {work_item} already"
