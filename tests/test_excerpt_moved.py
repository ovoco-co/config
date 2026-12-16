"""The excerpt's component map through the records session's FactRows."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.excerpt import components, sheets


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_the_map_replaces_the_earlier_one_and_keeps_the_sheet_order(
    held: FakeRecords, tmp_path: Path
) -> None:
    settings: Any = None
    sheet = tmp_path / "map.csv"
    sheet.write_text("Pattern,Component\nsrc/*,Core\n*,Rest\n", encoding="utf-8")
    assert sheets.load_map(settings, sheet, tmp_path, dry_run=True).kept == 2
    assert held.facts.rows("component_map") == []
    sheets.load_map(settings, sheet, tmp_path, dry_run=False)
    sheet.write_text(
        "Pattern,Component,Repository\ndocs/*,Docs,App\nsrc/*,Core,\n", encoding="utf-8"
    )
    sheets.load_map(settings, sheet, tmp_path, dry_run=False)
    assert components._map() == [("docs/*", "Docs", "App"), ("src/*", "Core", "")]
    assert components.spelled(tmp_path, "core") == "Core"
    assert held.load_runs.latest("map") is not None


def test_a_sheet_with_a_blank_cell_keeps_the_earlier_map(held: FakeRecords, tmp_path: Path) -> None:
    settings: Any = None
    sheet = tmp_path / "map.csv"
    sheet.write_text("Pattern,Component\nsrc/*,Core\n", encoding="utf-8")
    sheets.load_map(settings, sheet, tmp_path, dry_run=False)
    sheet.write_text("Pattern,Component\nsrc/*,\n", encoding="utf-8")
    assert sheets.load_map(settings, sheet, tmp_path, dry_run=False).skipped
    assert components._map() == [("src/*", "Core", "")]
