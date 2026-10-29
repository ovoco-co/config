"""Loads the rehearsal project from the evaluation collection named by CM_TEST_WORKSPACE."""

import json
import os
import urllib.request
from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.record import store

pytestmark = pytest.mark.integration


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (tmp_path / "settings.toml").write_text(source.read_text())
    assert cli.main(["--workspace", str(tmp_path), "record", "create"]) == 0
    return tmp_path


def server_counts(s: settings.Settings) -> dict[str, int]:
    """Count the project's work items by type with the server's own query."""
    import base64

    collection, project = s.require_work_tracking()
    token = os.environ[s.token_variable]
    auth = "Basic " + base64.b64encode(f":{token}".encode()).decode()
    query = (
        "SELECT [System.Id], [System.WorkItemType] FROM WorkItems"
        " WHERE [System.TeamProject] = @project"
    )
    req = urllib.request.Request(
        f"{collection}/{project}/_apis/wit/wiql?api-version=7.0",
        data=json.dumps({"query": query}).encode(),
        method="POST",
        headers={"Authorization": auth, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        ids = [w["id"] for w in json.load(response)["workItems"]]
    req = urllib.request.Request(
        f"{collection}/_apis/wit/workitems?ids={','.join(map(str, ids))}"
        "&fields=System.WorkItemType&api-version=7.0",
        headers={"Authorization": auth},
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        items = json.load(response)["value"]
    counts: dict[str, int] = {}
    for item in items:
        kind = item["fields"]["System.WorkItemType"]
        counts[kind] = counts.get(kind, 0) + 1
    return counts


def test_counts_match_the_servers_query_and_a_second_load_adds_zero(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    s = settings.load(workspace)
    code = cli.main(["--workspace", str(workspace), "--json", "record", "load", "work-items"])
    first = json.loads(capsys.readouterr().out)
    assert code in (0, 1)
    # The load also counts iterations and the field rows of the settings file's named fields.
    types = {k: v for k, v in first["read"].items() if k not in ("iteration", "work_item_field")}
    assert types == server_counts(s)
    status = store.status(workspace)
    assert first["read"]["iteration"] == status["iteration"]
    assert status["work_item"] == first["new"]["work_item"]
    assert status["load_run"] == 1
    code = cli.main(["--workspace", str(workspace), "--json", "record", "load", "work-items"])
    second = json.loads(capsys.readouterr().out)
    assert {k: v for k, v in second["new"].items() if k != "work_item_field"} == {
        "work_item": 0,
        "work_item_state": 0,
        "iteration": 0,
    }
    assert second["new"].get("work_item_field", 0) == 0
    assert store.status(workspace)["work_item"] == status["work_item"]
    assert (workspace / "output" / "reports").is_dir()


def test_each_revision_keeps_the_iteration_path_the_server_gives_it(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import base64

    from cmkit.ado import Client

    s = settings.load(workspace)
    collection, project = s.require_work_tracking()
    token = os.environ[s.token_variable]
    auth = "Basic " + base64.b64encode(f":{token}".encode()).decode()
    nodes = urllib.request.Request(
        f"{collection}/{project}/_apis/wit/classificationnodes/Iterations?$depth=1&api-version=7.0",
        headers={"Authorization": auth},
    )
    with urllib.request.urlopen(nodes, timeout=60) as response:
        children = [c["name"] for c in json.load(response).get("children", [])]
    if len(children) < 2:
        pytest.skip("the test project has fewer than two iterations")
    first, second = (f"{project}\\{name}" for name in children[:2])
    item = Client(collection, token).create_work_item(
        project,
        "Feature",
        {"System.Title": "cm-kit iteration path test", "System.IterationPath": first},
    )
    try:
        moved = urllib.request.Request(
            f"{collection}/_apis/wit/workitems/{item}?api-version=7.0",
            data=json.dumps(
                [{"op": "add", "path": "/fields/System.IterationPath", "value": second}]
            ).encode(),
            method="PATCH",
            headers={"Authorization": auth, "Content-Type": "application/json-patch+json"},
        )
        urllib.request.urlopen(moved, timeout=60).close()
        assert cli.main(["--workspace", str(workspace), "record", "load", "work-items"]) in (0, 1)
        with store.connect(workspace) as db:
            paths = [
                r[0]
                for r in db.execute(
                    "SELECT iteration_path FROM work_item WHERE id = ? ORDER BY rev", (item,)
                )
            ]
        assert paths == [first, second]
    finally:
        gone = urllib.request.Request(
            f"{collection}/_apis/wit/workitems/{item}?api-version=7.0",
            method="DELETE",
            headers={"Authorization": auth},
        )
        urllib.request.urlopen(gone, timeout=60).close()


def test_each_revision_keeps_its_points_severity_area_and_states_category_as_the_server_does(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import base64

    from cmkit.ado import Client

    s = settings.load(workspace)
    collection, project = s.require_work_tracking()
    token = os.environ[s.token_variable]
    auth = "Basic " + base64.b64encode(f":{token}".encode()).decode()

    def patched(item: int, fields: dict[str, object]) -> None:
        body = [{"op": "add", "path": f"/fields/{k}", "value": v} for k, v in fields.items()]
        request = urllib.request.Request(
            f"{collection}/_apis/wit/workitems/{item}?api-version=7.0",
            data=json.dumps(body).encode(),
            method="PATCH",
            headers={"Authorization": auth, "Content-Type": "application/json-patch+json"},
        )
        urllib.request.urlopen(request, timeout=60).close()

    client = Client(collection, token)
    story = client.create_work_item(
        project,
        "User Story",
        {"System.Title": "cm-kit values test", s.story_points_field: 3},
    )
    bug = client.create_work_item(
        project, "Bug", {"System.Title": "cm-kit values test", s.severity_field: "2 - High"}
    )
    try:
        patched(story, {"System.State": "Active", s.story_points_field: 5})
        patched(bug, {"System.State": "Active"})
        patched(bug, {"System.State": "Resolved"})
        assert cli.main(["--workspace", str(workspace), "record", "load", "work-items"]) in (0, 1)
        with store.connect(workspace) as db:
            rows = {
                item: db.execute(
                    "SELECT state, state_category, area_path, story_points, severity"
                    " FROM work_item WHERE id = ? ORDER BY rev",
                    (item,),
                ).fetchall()
                for item in (story, bug)
            }
            iterations = dict(db.execute("SELECT path, start FROM iteration").fetchall())
        assert rows[story] == [
            ("New", "Proposed", project, 3.0, None),
            ("Active", "InProgress", project, 5.0, None),
        ]
        assert rows[bug] == [
            ("New", "Proposed", project, None, "2 - High"),
            ("Active", "InProgress", project, None, "2 - High"),
            ("Resolved", "Resolved", project, None, "2 - High"),
        ]
        nodes = urllib.request.Request(
            f"{collection}/{project}/_apis/wit/classificationnodes/Iterations?$depth=1"
            "&api-version=7.0",
            headers={"Authorization": auth},
        )
        with urllib.request.urlopen(nodes, timeout=60) as response:
            children = json.load(response).get("children", [])
        for child in children:
            start = (child.get("attributes") or {}).get("startDate")
            assert iterations[f"{project}\\{child['name']}"] == (start[:10] if start else None)
    finally:
        for item in (story, bug):
            gone = urllib.request.Request(
                f"{collection}/_apis/wit/workitems/{item}?api-version=7.0",
                method="DELETE",
                headers={"Authorization": auth},
            )
            urllib.request.urlopen(gone, timeout=60).close()
