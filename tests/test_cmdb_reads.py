"""The CMDB's sheets on the records session: interfaces read from the CMDB, not loaded."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fakes.records import FakeRecords

from cmkit.database import cmdb, records
from cmkit.excerpt import components
from cmkit.governance import decisions_file
from cmkit.store import store


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_interfaces_come_from_the_cmdb(held: FakeRecords, tmp_path: Path) -> None:
    held.cmdb.sheets[cmdb.INTERFACES] = [
        {"Interface": "Billing to Ledger", "Side A": "Billing", "Side B": "Ledger"}
    ]
    store.create(tmp_path)
    assert components._interfaces() == [("Billing to Ledger", "Billing", "Ledger")]
    assert components.spelled(tmp_path, "billing TO ledger") == "Billing to Ledger"


def test_interfaces_bring_in_the_ones_a_component_touches() -> None:
    known = [("Billing to Ledger", "Billing", "Ledger"), ("Ledger to Bank", "Ledger", "Bank")]
    assert components.interfaces_of({"Billing"}, known) == ["Billing to Ledger"]


def test_a_build_reads_no_cmdb_sheet() -> None:
    built = decisions_file.FileRecords.__new__(decisions_file.FileRecords)
    built.cmdb = cmdb.NoCmdb()
    assert built.cmdb.sheet(cmdb.INTERFACES) == []
