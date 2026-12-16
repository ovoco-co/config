"""The warehouse's facts load reads its records from the CM database, as the export wrote them."""

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.database import cmdb, records
from cmkit.database.work_items import Revision, StateChange
from cmkit.warehouse import source


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_every_type_is_read_with_its_values_as_text(held: FakeRecords) -> None:
    held.work_items.add(
        [Revision(7, 2, "Feature", "Login", "Active")],
        [StateChange(7, 2, "Active", "Lead", "2026-12-01T10:00:00.123Z")],
    )
    held.facts.add(
        "install",
        [{"site": "North", "system": "Server 1", "release": "2.0", "updates": "", "date": "d"}],
    )
    held.cmdb.sheets[cmdb.INSTALLS] = [
        {"Site": "North", "System": "Server 1", "Release": "2.0", "Updates": "KB1"}
    ]
    settings: Any = SimpleNamespace(name="app", network="low")
    read = source.read(settings)
    assert read.run.startswith("app ") and read.network == "low"
    assert set(read.records) == {*source.WANTED, *source.OPTIONAL}
    item = read.records["work_item"][0]
    assert (item["id"], item["rev"], item["type"]) == ("7", "2", "Feature")
    assert read.records["work_item_state"][0]["changed_at"] == "2026-12-01T10:00:00.123Z"
    install = read.records["install"][0]
    assert (install["id"], install["updates"]) == ("1", None)
    assert read.records["site_expected"] == [
        {"site": "North", "system": "Server 1", "release": "2.0", "updates": "KB1"}
    ]
    assert read.records["tag"] == []
