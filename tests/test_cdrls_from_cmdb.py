"""The CDRL list, read from the CMDB: by contract, order and number, and the evidence's row."""

from collections.abc import Iterator

import pytest
from fakes.records import FakeRecords

from cmkit.database import cmdb, records
from cmkit.document import cdrls
from cmkit.status import evidence


def _cdrl(number: str, contract: str = "C-1", order: str = "") -> dict[str, str]:
    return {
        "CDRL": number,
        "Title": "Software design",
        "DID": "DI-IPSC-81435",
        "Contract": contract,
        "Delivery Order": order,
        "Direction": "to the government",
        "CLIN": "0001",
        "Charge Code": "",
        "DID Revision": "B",
    }


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_no_cdrl_in_the_cmdb_leaves_submissions_unchecked(held: FakeRecords) -> None:
    assert cdrls.by_number() is None
    assert evidence.cdrl_row("C-1", "", "A001") == ("CDRL", "not checked", "")


def test_cdrls_are_kept_by_contract_order_and_number(held: FakeRecords) -> None:
    held.cmdb.sheets[cmdb.CDRLS] = [
        _cdrl("A001"),
        _cdrl("a001"),
        _cdrl("A001", contract="C-2"),
        _cdrl(""),
    ]
    assert cdrls.by_number() == {"a001": [("C-1", ""), ("C-2", "")]}
    state, detail = evidence.cdrl_row("c-1", "", "A001")[1:]
    assert state == "listed" and "DID DI-IPSC-81435 revision B" in detail
    assert evidence.cdrl_row("C-3", "", "A001")[1] == "not listed"
