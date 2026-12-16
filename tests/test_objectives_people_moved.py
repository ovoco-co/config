"""Objectives and people through the records session's FactRows: the load, and the export."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.record import export, load_objectives
from cmkit.store import store


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_the_objectives_load_keeps_each_row_with_its_run(held: FakeRecords, tmp_path: Path) -> None:
    sheet = tmp_path / "objectives.csv"
    sheet.write_text(
        "Increment,Area path,Objective,Committed,Planned value\n"
        "PI 1,App,Ship login,yes,8\nPI 1,App,Ship audit,no,5\n",
        encoding="utf-8",
    )
    made = load_objectives.load(None, sheet, tmp_path, False, "2026-12-15T10:00:00Z")  # type: ignore[arg-type]
    assert made.written and made.read == {"PI 1": 2}
    kept = held.facts.rows("pi_objective")
    assert [(r["id"], r["objective"], r["committed"]) for r in kept] == [
        (1, "Ship login", 1),
        (2, "Ship audit", 0),
    ]
    assert held.load_runs.latest("objectives") == "2026-12-15T10:00:00Z"


def test_the_export_writes_the_people_from_the_facts(held: FakeRecords, tmp_path: Path) -> None:
    held.facts.add("account", [{"unique_name": r"corp\lead", "display_name": "Lead"}])
    store.create(tmp_path)
    written = export.write(tmp_path, tmp_path / "out", ["account"], "app", "local")
    assert [(w.file, w.rows) for w in written] == [("account.csv", 1)]
    assert r"corp\lead" in (tmp_path / "out" / "account.csv").read_text(encoding="utf-8")
