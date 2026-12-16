"""Transfers and receipts on the records session: request, approve, receive, and receipts."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from contracts import transfers as contract
from fakes.records import FakeRecords
from fakes.transfers import FakeReceipts, FakeTransfers

from cmkit.database import records
from cmkit.database.transfers import Receipts, Transfers
from cmkit.governance import approvals, decisions_file
from cmkit.record import find
from cmkit.store import store
from cmkit.transfer import book, receipts

FACTS = {
    "direction": "low to high",
    "requester": "Dev",
    "reviewer": "Lead",
    "media": "DVD",
    "classification": "U",
}


class Settings:
    """The settings the transfer commands read."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.output_folder = folder / "output"
        self.network = "unclass"
        self.name = "app"
        self.atc_evidence_store = ""


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


@pytest.fixture
def batch(tmp_path: Path) -> Path:
    folder = tmp_path / "batch"
    folder.mkdir()
    (folder / "a.bin").write_bytes(b"alpha")
    return folder


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fakes_keep_the_contract(check: Callable[[Transfers, Receipts], None]) -> None:
    check(FakeTransfers(), FakeReceipts())


def test_a_transfer_requested_approved_and_received(
    held: FakeRecords, tmp_path: Path, batch: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings: Any = Settings(tmp_path)
    monkeypatch.setattr("kitcore.account.signed_in", lambda: "corp/dev")
    made = book.request(settings, batch, FACTS, "2026-12-01T10:00:00Z", False)
    assert made.reference == "unclass-1" and made.manifest.is_file()
    monkeypatch.setattr("kitcore.account.signed_in", lambda: "corp/agent")
    book.approve(settings, "unclass-1", "Agent", "2026-12-02T10:00:00Z", False)
    got = book.receive(settings, made.manifest, batch, "2026-12-03T10:00:00Z", False, "Lead")
    assert got.result == "intact"
    (row,) = book.rows()
    assert (row["Transfer"], row["State"], row["Items"]) == ("unclass-1", "received", 1)
    assert book.show("unclass-1").facts["Agent"] == "Agent"
    assert [r[0] for r in approvals._transfers()] == ["transfer"]
    assert held.commits == 3


def test_the_requester_s_account_may_not_approve(
    held: FakeRecords, tmp_path: Path, batch: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings: Any = Settings(tmp_path)
    monkeypatch.setattr("kitcore.account.signed_in", lambda: "corp/dev")
    book.request(settings, batch, FACTS, "2026-12-01T10:00:00Z", False)
    with pytest.raises(book.Refused, match="another account approves it"):
        book.approve(settings, "unclass-1", "Agent", "now", False)


def test_a_receipt_is_numbered_listed_and_found(
    held: FakeRecords, tmp_path: Path, batch: Path
) -> None:
    settings: Any = Settings(tmp_path)
    facts = {
        "sender": "Vendor",
        "received_by": "Lead",
        "accepted_against": "agreement 12",
        "checks": ["hash", "scan"],
        "exception": "",
        "authorized_by": "",
    }
    made = receipts.record(settings, batch, facts, "2026-12-02T10:00:00Z", False)
    assert made.reference == "unclass-R1"
    assert receipts.rows()[0]["Items"] == 1
    sha = made.items[0]["sha256"]
    store.create(tmp_path)
    assert [m.kind for m in find.matches(settings, tmp_path, sha)] == ["receipt item"]


def test_a_build_records_no_transfer() -> None:
    built = decisions_file.FileRecords.__new__(decisions_file.FileRecords)
    with pytest.raises(decisions_file.ReadOnly):
        _ = built.transfers
