"""Gate step readings through the records session's FactRows."""

from collections.abc import Iterator

import pytest
from fakes.records import FakeRecords

from cmkit import gates
from cmkit.database import records


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_a_reading_replaces_the_one_before_and_is_read_whatever_the_case(
    held: FakeRecords,
) -> None:
    assert gates.reading("App") is None
    gates.keep([("App", "missing", "no gate step"), ("Web", "present", "")], "2026-12-01T10:00:00Z")
    gates.keep([("App", "present", "")], "2026-12-02T10:00:00Z")
    assert gates.reading("app") == ("present", "", "2026-12-02T10:00:00Z")
    assert gates.reading("Web") == ("present", "", "2026-12-01T10:00:00Z")
    assert len(held.facts.rows("gate_step")) == 2
