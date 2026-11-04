"""Counts the PI predictability of two teams' objectives in a CM database's warehouse."""

import json
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit.record import store
from tests.integration.test_warehouse import build, create, drop, run, workspace

pytestmark = pytest.mark.integration

HEADER = "Increment,Area path,Objective,Committed,Planned value,Achieved value\n"
PLANNING = (
    "PI-1,P\\Team A,Plan by day,yes,8,\n"
    "PI-1,P\\Team A,Label the window,yes,5,\n"
    "PI-1,P\\Team A,Share the plan,no,3,\n"
    "PI-1,P\\Team B,Print the plan,yes,4,\n"
    "PI-1,P\\Team B,Fold the plan,yes,6,\n"
)
# At the end: Team A achieves 8, 3, and 2, so 13 of 13, 1.000; Team B achieves 2 and leaves one
# unassessed, so 2 of 10, 0.200; the program 15 of 23, 0.652.
END = (
    "PI-1,P\\Team A,Plan by day,yes,8,8\n"
    "PI-1,P\\Team A,Label the window,yes,5,3\n"
    "PI-1,P\\Team A,Share the plan,no,3,2\n"
    "PI-1,P\\Team B,Print the plan,yes,4,2\n"
    "PI-1,P\\Team B,Fold the plan,yes,6,\n"
)


@pytest.fixture
def predicted(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[Path]:
    """Yield a workspace whose warehouse has the objectives of two loads and the increment."""
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        folder = workspace(tmp_path, cm)
        settings_file = folder / "settings.toml"
        settings_file.write_text(
            settings_file.read_text()
            + '\n[work_tracking]\n[work_tracking.increments]\n"PI-1" = "P\\\\PI 1"\n'
        )
        store.create(folder)
        with store.connect(folder) as db:
            db.execute(
                "INSERT INTO iteration (path, start, finish) VALUES (?, ?, ?)",
                ("P\\PI 1", "2026-09-01", "2026-09-30"),
            )
            db.commit()
        workspace_args = ["--workspace", str(folder)]
        for body in (PLANNING, END):
            sheet = folder / "objectives.csv"
            sheet.write_text(HEADER + body)
            assert (
                run([*workspace_args, "record", "load", "objectives", str(sheet)], capsys)[0] == 0
            )
            time.sleep(1.1)
        assert run([*workspace_args, "warehouse", "tables", "apply"], capsys)[0] == 0
        types = ["work_item", "work_item_state", "install", "iteration", "pi_objective"]
        export = ["record", "export", *(a for t in types for a in ("--type", t))]
        assert run([*workspace_args, *export], capsys)[0] == 0
        records = str(folder / "output" / "records")
        facts = run([*workspace_args, "warehouse", "facts", "--from", records], capsys)
        assert facts[0] == 0, facts
        yield folder
    finally:
        drop(cm)


def test_the_predictability_of_the_latest_load_matches_a_count_by_hand(
    predicted: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["--workspace", str(predicted), "--json", "status", "predictability", "--pi", "PI-1"]
    code, out, err = run(argv, capsys)
    assert code == 1, err
    body = json.loads(out)
    rows = {row["Team"]: row for row in body["rows"]}
    assert [rows[t]["Predictability"] for t in ("P\\Team A", "P\\Team B", "Program")] == [
        "1.000",
        "0.200",
        "0.652",
    ]
    assert (rows["Program"]["Planned value"], rows["Program"]["Achieved value"]) == (23, 15)
    assert body["named"] == ["Not assessed: P\\Team B, Fold the plan"]
    team = run([*argv, "--area", "P\\Team A"], capsys)
    assert (team[0], [r["Team"] for r in json.loads(team[1])["rows"]]) == (
        0,
        ["P\\Team A", "Program"],
    )
