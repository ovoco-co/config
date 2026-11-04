"""Lists the commitment of an increment of Features made in the pipeline test project."""

import base64
import json
import os
import re
import urllib.request
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from cmkit import settings
from tests.integration.test_unit_test_audit import API
from tests.integration.test_warehouse import build, create, drop
from tests.integration.test_work_metrics import Project, loaded, run

pytestmark = pytest.mark.integration

INCREMENT_FIELD = "Custom.PlannedProgramIncrement"
TYPE_FIELD = "Custom.CRType"


@pytest.fixture
def workspace(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[Path]:
    """Yield the test workspace's settings, with the change request type and increment lines,
    over a CM database of its own, with the warehouse.
    """
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
        text = re.sub(r'(?m)^cm_database = ".*"$', f'cm_database = "{cm}"', source.read_text())
        if not re.search(r"(?m)^category_field = ", text):
            text = text.replace("[intake]\n", '[intake]\ncategory_field = "CR Type"\n', 1)
        if not re.search(r"(?m)^planned_increment_field = ", text):
            text = text.replace(
                "[work_tracking]\n",
                f'[work_tracking]\nplanned_increment_field = "{INCREMENT_FIELD}"\n',
                1,
            )
        if '"CR Type" =' not in text:
            text += f'\n[intake.fields]\n"CR Type" = "{TYPE_FIELD}"\n'
        if "[intake.categories]" not in text:
            text += '\n[intake.categories]\n"ER Adaptive" = "ER"\n"DR Preventative" = "DR"\n'
        (tmp_path / "settings.toml").write_text(text)
        assert run(["--workspace", str(tmp_path), "record", "create"], capsys)[0] == 0
        assert run(["--workspace", str(tmp_path), "warehouse", "tables", "apply"], capsys)[0] == 0
        yield tmp_path
    finally:
        drop(cm)


def parented(project: Project, child: int, parent: int) -> None:
    """Make the work item a child of the parent, as the server's Add link does."""
    body = [
        {
            "op": "add",
            "path": "/relations/-",
            "value": {
                "rel": "System.LinkTypes.Hierarchy-Reverse",
                "url": f"{project.collection}/_apis/wit/workItems/{parent}",
            },
        }
    ]
    request = urllib.request.Request(
        f"{project.collection}/_apis/wit/workitems/{child}?{API}",
        data=json.dumps(body).encode(),
        method="PATCH",
    )
    auth = base64.b64encode(f":{project.token}".encode()).decode()
    request.add_header("Authorization", "Basic " + auth)
    request.add_header("Content-Type", "application/json-patch+json")
    urllib.request.urlopen(request, timeout=60).close()


def test_the_commitment_of_an_increment_matches_a_count_by_hand(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    found = settings.load(workspace)
    project = Project(found)
    today = datetime.now(UTC).date()
    stamp = uuid.uuid4().hex[:8]
    name, increment = f"Increment {stamp}", f"PI-{stamp}"
    path = f"{project.project}\\{name}"
    project.iteration(name, today.isoformat(), (today + timedelta(days=4)).isoformat())
    settings_file = workspace / "settings.toml"
    line = f'"{increment}" = "{path.replace(chr(92), chr(92) * 2)}"\n'
    held = settings_file.read_text()
    header = "[work_tracking.increments]\n"
    settings_file.write_text(
        held.replace(header, header + line, 1) if header in held else f"{held}\n{header}{line}"
    )
    points = found.story_points_field
    try:
        title = "cm-kit commitment test"

        def feature(kind: str, named: str | None, iteration: str = path) -> int:
            fields = {"System.Title": title, "System.IterationPath": iteration, TYPE_FIELD: kind}
            return project.item(
                "Feature", {**fields, **({INCREMENT_FIELD: named} if named else {})}
            )

        committed = feature("ER Adaptive", increment)
        moved = feature("DR Preventative", increment, project.project)
        after = feature("DR Preventative", "PI-elsewhere")
        unplanned = feature("ER Adaptive", None)
        uncategorized = feature("New Requirement", increment)
        story = {"System.Title": title, "System.IterationPath": path}
        children = [
            (project.item("User Story", {**story, points: 3}), committed),
            (project.item("User Story", {**story, points: 5}), committed),
            (project.item("User Story", {**story, points: 2}), moved),
        ]
        for child, parent in children:
            parented(project, child, parent)
        project.patch(children[0][0], {"System.State": "Closed"})
        loaded(workspace, capsys)

        base = ["--workspace", str(workspace), "--json", "status", "commitment", "--pi"]
        code, out, err = run([*base, increment], capsys)
        assert code == 1, err
        body = json.loads(out)
        assert body["heading"][1].startswith("Committed: 2 Features")
        rows = {row["Feature"]: row for row in body["features"]}
        assert [rows[n]["List"] for n in (committed, moved, after, unplanned, uncategorized)] == [
            "committed",
            "committed",
            "taken on after planning",
            "states no increment",
            "no category",
        ]
        assert [rows[committed][c] for c in ("Category", "Planned", "Now", "Done")] == [
            "ER",
            "8",
            "8",
            "3",
        ]
        assert (rows[moved]["Moved"], rows[moved]["Iteration"]) == ("moved", project.project)
        figures = {row["Metric"]: row["Figure"] for row in body["figures"]}
        assert [figures[m] for m in ("Points planned", "Points done")] == ["10", "3"]
        assert figures["Share of planned points done"] == "0.300"
        assert f"Taken on after planning: {after} (PI-elsewhere)" in body["named"]

        team = run([*base, increment, "--area", f"{project.project}\\No Such Team"], capsys)
        assert json.loads(team[1])["heading"][1].startswith("Committed: 0 Features")

        unlisted = run([*base, "PI-elsewhere"], capsys)
        listed = json.loads(unlisted[1])
        assert (unlisted[0], listed["heading"][0].split(", ")[1]) == (0, "no iteration")
        assert [row["Feature"] for row in listed["features"]] == [after]
    finally:
        project.delete(name)
