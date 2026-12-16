"""The shared services, read from the CMDB: listed, their support, impact, and requests."""

from collections.abc import Iterator

import pytest
from fakes.records import FakeRecords

from cmkit.database import cmdb, records
from cmkit.service import impact, register


def _row(name: str, owner: str = "Ops", end: str = "", needs: str = "") -> dict[str, str]:
    return {
        "Service": name,
        "Owner": owner,
        "Host": "host1",
        "Version": "1.0",
        "Support End": end,
        "Depends On": needs,
        "Criticality": "high",
    }


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    fake.cmdb.sheets[cmdb.SERVICES] = [
        _row("Ledger", end="2000-01-01"),
        _row("Billing", needs="Ledger"),
        _row("billing", owner="Twice"),
        _row("Nameless", owner=""),
        _row("Bad day", end="not a day"),
    ]
    with records.using(fake):
        yield fake


def test_the_services_are_the_cmdb_s_valid_rows_by_key(held: FakeRecords) -> None:
    assert [(s.name, s.owner) for s in register.held()] == [("Billing", "Ops"), ("Ledger", "Ops")]
    assert [r["Service"] for r in register.rows()] == ["Billing", "Ledger"]


def test_a_service_whose_support_ended_is_reported(held: FakeRecords) -> None:
    report = register.ending(90)
    assert [(r["Service"], r["Support"]) for r in report.rows] == [("Ledger", "ended")]


def test_a_change_to_a_service_reaches_those_that_need_it(held: FakeRecords) -> None:
    assert [r["Service"] for r in impact.rows("ledger")] == ["Billing"]
    with pytest.raises(impact.NoService):
        impact.rows("Unknown")
