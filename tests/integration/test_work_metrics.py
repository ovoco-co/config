"""Counts the work metrics of work items moved through an iteration of the pipeline test project."""

import base64
import csv
import json
import os
import re
import urllib.request
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pytest

from cmkit import cli, settings
from cmkit.ado import Client
from tests.integration.test_unit_test_audit import API, call
from tests.integration.test_warehouse import build, create, drop

pytestmark = pytest.mark.integration


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = cli.main(argv)
    out, err = capsys.readouterr()
    return code, out, err


@pytest.fixture
def workspace(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[Path]:
    """Yield the test workspace's settings over a CM database of its own, with the warehouse."""
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
        text = re.sub(r'(?m)^cm_database = ".*"$', f'cm_database = "{cm}"', source.read_text())
        (tmp_path / "settings.toml").write_text(text)
        assert run(["--workspace", str(tmp_path), "record", "create"], capsys)[0] == 0
        assert run(["--workspace", str(tmp_path), "warehouse", "tables", "apply"], capsys)[0] == 0
        yield tmp_path
    finally:
        drop(cm)


class Project:
    """The test project's work items and iterations, which the test makes and deletes."""

    def __init__(self, found: settings.Settings) -> None:
        collection, project = found.require_work_tracking()
        self.collection, self.project = collection, project
        self.token = os.environ[found.token_variable]
        self.client = Client(collection, self.token)
        self.made: list[int] = []

    def item(self, kind: str, fields: dict[str, Any]) -> int:
        made = self.client.create_work_item(self.project, kind, fields)
        self.made.append(made)
        return made

    def patch(self, item: int, fields: dict[str, Any]) -> None:
        body = [{"op": "add", "path": f"/fields/{k}", "value": v} for k, v in fields.items()]
        request = urllib.request.Request(
            f"{self.collection}/_apis/wit/workitems/{item}?{API}",
            data=json.dumps(body).encode(),
            method="PATCH",
        )
        auth = base64.b64encode(f":{self.token}".encode()).decode()
        request.add_header("Authorization", "Basic " + auth)
        request.add_header("Content-Type", "application/json-patch+json")
        urllib.request.urlopen(request, timeout=60).close()

    def nodes(self) -> str:
        return f"{self.collection}/{self.project}/_apis/wit/classificationnodes/Iterations"

    def iteration(self, name: str, first: str, last: str) -> None:
        days = {"startDate": f"{first}T00:00:00Z", "finishDate": f"{last}T00:00:00Z"}
        call("POST", f"{self.nodes()}?{API}", self.token, {"name": name, "attributes": days})

    def delete(self, iteration: str) -> None:
        for item in self.made:
            call("DELETE", f"{self.collection}/_apis/wit/workitems/{item}?{API}", self.token)
        root = call("GET", f"{self.nodes()}?{API}", self.token)["id"]
        node = f"{self.nodes()}/{quote(iteration)}"
        call("DELETE", f"{node}?$reclassifyId={root}&{API}", self.token)


def loaded(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Load the work items, export them as the Export page gives, and load the facts."""
    work = run(["--workspace", str(folder), "record", "load", "work-items"], capsys)
    assert work[0] in (0, 1), work
    types = ["work_item", "work_item_state", "install", "iteration"]
    export = ["record", "export", *(a for t in types for a in ("--type", t))]
    assert run(["--workspace", str(folder), *export], capsys)[0] == 0
    records = str(folder / "output" / "records")
    facts = run(["--workspace", str(folder), "warehouse", "facts", "--from", records], capsys)
    assert facts[0] == 0, facts


def test_the_metrics_of_items_moved_through_an_iteration_match_a_count_by_hand(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    found = settings.load(workspace)
    project = Project(found)
    today = datetime.now(UTC).date()
    name = f"Metrics {uuid.uuid4().hex[:8]}"
    path = f"{project.project}\\{name}"
    first, last = today - timedelta(days=2), today + timedelta(days=2)
    project.iteration(name, first.isoformat(), last.isoformat())
    points, severity = found.story_points_field, found.severity_field
    try:
        title = {"System.Title": "cm-kit metrics test", "System.IterationPath": path}
        finished = project.item("User Story", {**title, points: 3})
        going = project.item("User Story", {**title, points: 5})
        bug = project.item("Bug", {**title, points: 2, severity: "2 - High"})
        unpointed = project.item("User Story", title)
        project.patch(finished, {"System.State": "Active"})
        project.patch(finished, {"System.State": "Closed"})
        project.patch(going, {"System.State": "Active"})
        project.patch(bug, {"System.State": "Active"})
        project.patch(bug, {"System.State": "Resolved"})
        project.patch(bug, {"System.State": "Closed"})
        project.patch(unpointed, {"System.State": "Closed"})
        loaded(workspace, capsys)

        base = ["--workspace", str(workspace), "--json", "status", "metrics", "--iteration"]
        code, out, err = run([*base, path], capsys)
        assert code == 1, err
        body = json.loads(out)
        assert body["heading"][1].startswith("Members: 4,")
        figures = {row["Metric"]: row["Figure"] for row in body["figures"]}
        assert figures["Velocity"] == "5"
        assert figures["Items finished"] == "3"
        assert figures["Work by type, Bug"] == "1 (0.333)"
        assert figures["Work by type, User Story"] == "2 (0.667)"
        assert figures["Defect rate"] == "0.333"
        assert figures["Defect rate, 2 - High"] == "0.333"
        assert float(figures["Cycle time, 85th percentile"]) < 1
        days = body["days"]
        assert [row["Day"] for row in days] == [
            (first + timedelta(days=n)).isoformat() for n in range(3)
        ]
        assert (days[0]["Scope"], days[1]["Scope"]) == ("0", "0")
        assert (days[2]["Scope"], days[2]["Done"], days[2]["Remaining"]) == ("10", "5", "5")
        assert (days[2]["InProgress"], days[2]["Completed"]) == (1, 3)
        made = sorted([finished, going, bug, unpointed])
        assert days[2]["Added"] == ", ".join(map(str, made))
        assert f"Finished with no points, counted as 0: {unpointed}" in body["named"]
        assert (
            f"Finished with no move into a started state, timed from the first revision:"
            f" {unpointed}"
        ) in body["named"]
        with Path(body["files"][2]).open(encoding="utf-8", newline="") as handle:
            items = list(csv.DictReader(handle))
        assert sorted(int(row["Work item"]) for row in items) == sorted([finished, bug, unpointed])

        team = run([*base, path, "--area", project.project], capsys)
        assert json.loads(team[1])["heading"][1].startswith("Members: 4,")
        other = run([*base, path, "--area", f"{project.project}\\No Such Team"], capsys)
        assert (other[0], json.loads(other[1])["heading"][1][:11]) == (0, "Members: 0,")

        undated = run([*base, f"{project.project}\\Iteration 3"], capsys)
        assert undated[0] == 2
        assert f"Iteration {project.project}\\Iteration 3 has no start or finish day" in undated[2]
    finally:
        project.delete(name)
