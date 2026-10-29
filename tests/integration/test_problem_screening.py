"""Screens problems against the releases and installs of a CM database's warehouse."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit.record import store
from tests.integration.test_warehouse import build, create, drop, run, statements, workspace

pytestmark = pytest.mark.integration

SEED = [
    "INSERT INTO [cm].[system] ([name]) VALUES (N'Planner')",
    *(
        "INSERT INTO [cm].[version] ([name], [version_number], [of_system_id]) "
        f"SELECT N'Planner {number}', N'{number}', [id] FROM [cm].[system]"
        " WHERE [name] = N'Planner'"
        for number in ("1.0", "1.1", "2.0")
    ),
    "INSERT INTO [cm].[actual_location] ([name]) VALUES (N'Site A')",
    "INSERT INTO [cm].[fielded_capability] ([name], [location_id]) "
    "SELECT N'North Planner', [id] FROM [cm].[actual_location] WHERE [name] = N'Site A'",
]
# Four open Bugs, made Oct 2: 201 Board Priority 1, found in 1.0, fixed in 2.0, so in 1.1, which
# North Planner runs: a non-conformance. 202 fixed in 1.1: none. 203 Board Priority 2: none.
# 204 found in a release no Version names: undetermined, and with no Cause. 201 to 203 share Design.
BUGS = [
    (201, "1", "Planner 1.0", "Design"),
    (202, "1", "Planner 1.0", "Design"),
    (203, "2", "Planner 1.0", "Design"),
    (204, "1", "Planner 9.9", None),
]


@pytest.fixture
def screened_workspace(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[Path]:
    """Yield a workspace whose CM database has the releases and whose store has the problems."""
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        statements(cm, SEED)
        folder = workspace(tmp_path, cm)
        store.create(folder)
        with store.connect(folder) as db:
            for number, priority, found_in, cause in BUGS:
                db.execute(
                    "INSERT INTO work_item (id, rev, type, title, state, created, changed,"
                    " area_path, state_category, cause, board_priority, found_in_release)"
                    " VALUES (?, 1, 'Bug', ?, 'New', '2026-10-02T09:00:00Z',"
                    " '2026-10-02T09:00:00Z', 'P', 'Proposed', ?, ?, ?)",
                    (number, f"Bug {number}", cause, priority, found_in),
                )
                db.execute(
                    "INSERT INTO work_item_state (work_item_id, rev, state, changed_by, changed_at)"
                    " VALUES (?, 1, 'New', 'Kel', '2026-10-02T09:00:00Z')",
                    (number,),
                )
            for row, (release, day) in enumerate(
                (("Planner 1.0", "2026-09-01"), ("Planner 1.1", "2026-10-01")), start=1
            ):
                db.execute(
                    "INSERT INTO install (id, site_key, system_key, site, system, release, updates,"
                    " media, date, installed_by, case_name, loaded_at) VALUES (?, 'site a',"
                    " 'north planner', 'Site A', 'North Planner', ?, '', 'Disc', ?, 'Jem',"
                    " 'Case 1', '2026-10-06T00:00:00Z')",
                    (row, release, day),
                )
            db.execute(
                "INSERT INTO work_item_release (work_item_id, tag, repository, tagged_at)"
                " VALUES (201, 'Planner 2.0', 'Repo', '2026-10-10T00:00:00Z'),"
                " (202, 'Planner 1.1', 'Repo', '2026-09-20T00:00:00Z')"
            )
            db.commit()
        workspace_args = ["--workspace", str(folder)]
        assert run([*workspace_args, "warehouse", "tables", "apply"], capsys)[0] == 0
        assert run([*workspace_args, "warehouse", "dimensions"], capsys)[0] == 0
        types = ["work_item", "work_item_state", "install", "iteration", "work_item_release"]
        export = ["record", "export", *(a for t in types for a in ("--type", t))]
        assert run([*workspace_args, *export], capsys)[0] == 0
        records = str(folder / "output" / "records")
        facts = run([*workspace_args, "warehouse", "facts", "--from", records], capsys)
        assert facts[0] == 0, facts
        yield folder
    finally:
        drop(cm)


def test_the_screenings_match_a_count_by_hand(
    screened_workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["--workspace", str(screened_workspace), "--json", "status", "screening"]
    code, out, err = run([*argv, "--since", "2026-10-01"], capsys)
    assert code == 1, err
    rows = {row["Problem"]: row for row in json.loads(out)["rows"]}
    assert [rows[n]["Non-conformance"] for n in (201, 202, 203, 204)] == [
        "yes",
        "no",
        "no",
        "undetermined",
    ]
    assert rows[201]["Non-conformance reason"] == (
        "Board Priority 1, in Planner 1.1, which North Planner runs"
    )
    assert rows[204]["Non-conformance reason"] == (
        "Its found in release, Planner 9.9, names no Version"
    )
    assert [rows[n]["Corrective action"] for n in (201, 202, 203, 204)] == [
        "yes",
        "yes",
        "yes",
        "undetermined",
    ]
    later = run([*argv, "--since", "2026-10-03"], capsys)
    assert {row["Corrective action"] for row in json.loads(later[1])["rows"]} == {
        "no",
        "undetermined",
    }
