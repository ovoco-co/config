"""The acceptance scenarios of an iteration's planned changes against what releases deliver."""

import json
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit.record import store
from tests.unit.status_store import FR, loaded

INCREMENT = "Example-Project\\Increment 2"


def planned(folder: Path) -> None:
    """Plan 216, 217, 222, and 223 for the increment, the Features with change requests."""
    paths = {216: INCREMENT, 217: INCREMENT, 222: INCREMENT, 223: INCREMENT, 218: "Other"}
    with store.connect(folder) as db:
        for item, path in paths.items():
            db.execute(
                "UPDATE work_item SET iteration_path = ? WHERE id = ?"
                " AND rev = (SELECT MAX(rev) FROM work_item WHERE id = ?)",
                (path, item, item),
            )
        for number, feature in (("CR-1", 216), ("CR-2", 217), ("CR-3", 223)):
            db.execute(
                "INSERT INTO change_request (number, title, type, reference, source_key,"
                " feature_id, converted, fields) VALUES (?, 't', 'CR', 'R', 'K', ?, 'c', '')",
                (number, feature),
            )
        db.commit()


def json_of(
    argv: list[str], folder: Path, capsys: pytest.CaptureFixture[str]
) -> tuple[int, dict[str, Any]]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), "--json", *argv])
    return code, json.loads(capsys.readouterr().out)


def test_the_planned_changes_are_each_feature_with_a_change_request_and_each_bug_with_its_state(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    planned(tmp_path)
    code, data = json_of(["status", "planned", "--iteration", INCREMENT], tmp_path, capsys)
    assert code == 0
    assert [(r["Change"], r["Type"], r["State"]) for r in data["rows"]] == [
        (216, "Feature", "Approved"),
        (217, "Feature", "Approved"),
        (222, "Bug", "Approved"),
        (223, "Feature", "Approved"),
    ]


def test_the_release_audit_against_an_iteration_names_both_kinds_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    planned(tmp_path)
    code, data = json_of(["release", "audit", FR, "--iteration", INCREMENT], tmp_path, capsys)
    assert code == 1
    assert data["plan"] == ["planned, not delivered: 216", "delivered, not planned: 218"]


def test_a_change_an_earlier_release_delivered_is_not_delivered_by_the_later(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    planned(tmp_path)
    _, data = json_of(["release", "audit", FR, "--iteration", INCREMENT], tmp_path, capsys)
    named = " ".join(data["plan"])
    assert "222" not in named and "223" not in named


def test_the_approved_changes_of_an_iteration_are_those_under_it_oldest_approval_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    planned(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "UPDATE work_item SET iteration_path = 'Example-Project\\Increment 20' WHERE id = 216"
        )
        db.commit()
    code, data = json_of(["status", "approved", "--iteration", INCREMENT], tmp_path, capsys)
    changes = [r["Change"] for r in data["rows"]]
    times = [r["Approved at"] for r in data["rows"]]
    assert code == 0 and set(changes) == {217, 222, 223}
    assert times == sorted(times)
