"""Change requests through the records session's FactRows: the intake list reads them there."""

from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.database.work_items import Revision, StateChange
from cmkit.intake import listing
from cmkit.store import store


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_the_intake_list_reads_change_requests_and_their_features(
    held: FakeRecords, tmp_path: Path
) -> None:
    held.facts.add(
        "change_request",
        [
            {"number": "CR-2", "title": "Second", "feature_id": None},
            {"number": "CR-1", "title": "First", "feature_id": 7, "requirement_id": "REQ-1"},
        ],
    )
    held.work_items.add(
        [Revision(7, 1, "Feature", "First", "Approved")],
        [StateChange(7, 1, "Approved", "Lead", "2026-12-01T10:00:00Z")],
    )
    store.create(tmp_path)
    settings: Any = SimpleNamespace(
        approved_state="Approved",
        withdrawn_states=(),
        approvers=(),
        atc_requirements="",
    )
    rows = listing.rows(settings, tmp_path)
    assert [(r["Number"], r["Feature"], r["State"]) for r in rows] == [
        ("CR-1", 7, "Approved"),
        ("CR-2", "", ""),
    ]
    assert rows[0]["Approved by"] == "Lead"
