"""Loads two projects' exports into one warehouse; each keeps its own iterations and areas."""

from pathlib import Path

import pytest

from cmkit.record import store
from tests.integration.test_warehouse import build, create, drop, run, select, workspace

pytestmark = pytest.mark.integration
TYPES = ["work_item", "work_item_state", "install", "iteration"]


def stocked(folder: Path, project: str) -> None:
    store.create(folder)
    with store.connect(folder) as db:
        db.execute(
            "INSERT INTO iteration (path, start, finish) VALUES (?, '2026-10-05', '2026-10-16')",
            (f"{project}\\Iteration 1",),
        )
        db.execute(
            "INSERT INTO work_item (id, rev, type, title, state, changed, iteration_path,"
            " area_path) VALUES (1, 1, 'User Story', 'One', 'New', '2026-10-06T09:00:00Z', ?, ?)",
            (f"{project}\\Iteration 1", project),
        )
        db.commit()


def test_a_second_projects_facts_load_leaves_the_first_projects_iterations_current(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        for name, project in (("first", "Alpha"), ("second", "Beta")):
            folder = tmp_path / name
            folder.mkdir()
            workspace(folder, cm)
            settings_file = folder / "settings.toml"
            settings_file.write_text(
                settings_file.read_text().replace('name = "Demo"', f'name = "{project}"')
            )
            stocked(folder, project)
            argv = ["--workspace", str(folder)]
            assert run([*argv, "warehouse", "tables", "apply"], capsys)[0] == 0
            export = ["record", "export", *(a for t in TYPES for a in ("--type", t))]
            assert run([*argv, *export], capsys)[0] == 0
            records = str(folder / "output" / "records")
            code, out, err = run([*argv, "warehouse", "facts", "--from", records], capsys)
            assert code == 0, (out, err)
        current = [
            row[0]
            for row in select(
                cm,
                "SELECT [natural_key] FROM [wh].[dim_iteration] WHERE [is_current] = 1"
                " AND [row_status] <> N'unknown' ORDER BY 1",
            )
        ]
        areas = [
            row[0]
            for row in select(
                cm,
                "SELECT [natural_key] FROM [wh].[dim_area_path] WHERE [is_current] = 1"
                " AND [row_status] <> N'unknown' ORDER BY 1",
            )
        ]
    finally:
        drop(cm)
    assert current == ["alpha\\iteration 1", "beta\\iteration 1"]
    assert areas == ["alpha", "beta"]
