"""Installs and document reviews through the records session's FactRows."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.document import reviews
from cmkit.install import reports

INSTALLS = "Site,System,Release,Updates,Media,Date,Installed By\n"
REVIEWS = "Document,Revision,Reviewer,Reviewed On,Comments,Open\n"


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def _sheet(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_an_install_is_new_then_already_then_corrected(held: FakeRecords, tmp_path: Path) -> None:
    settings: Any = None
    first = _sheet(tmp_path, "a.csv", INSTALLS + "North,Server 1,2.0,KB1,DVD,2026-12-01,Ann\n")
    assert reports.load(settings, first, tmp_path, dry_run=True).new == 1
    assert held.facts.rows("install") == []
    assert reports.load(settings, first, tmp_path, dry_run=False).new == 1
    assert reports.load(settings, first, tmp_path, dry_run=False).already == 1
    fixed = _sheet(tmp_path, "b.csv", INSTALLS + "North,Server 1,2.0,KB1,USB,2026-12-01,Ann\n")
    assert len(reports.load(settings, fixed, tmp_path, dry_run=False).corrected) == 1
    assert [r["Media"] for r in reports.rows(tmp_path, "north")] == ["USB"]
    assert held.load_runs.latest("installs") is not None


def test_a_review_is_kept_once_and_its_counts_corrected(held: FakeRecords, tmp_path: Path) -> None:
    settings: Any = None
    sheet = _sheet(tmp_path, "r.csv", REVIEWS + "SDD,A,Lead,2026-12-01,4,1\n")
    assert reviews.load(settings, sheet, tmp_path, dry_run=False).new == 1
    again = _sheet(tmp_path, "s.csv", REVIEWS + "SDD,A,Lead,2026-12-01,4,0\n")
    assert len(reviews.load(settings, again, tmp_path, dry_run=False).corrected) == 1
    kept = held.facts.rows("document_review")
    assert [(r["document_key"], r["comments"], r["open"]) for r in kept] == [("sdd", 4, 0)]
    assert held.load_runs.latest("reviews") is not None
