"""What every Transfers and Receipts adapter must do. Each test takes fresh, empty adapters."""

from cmkit.database.transfers import (
    Receipt,
    ReceiptItem,
    Receipts,
    Transfer,
    TransferItem,
    Transfers,
)

HASH = "a" * 64


def _requested(reference: str = "unclass-1", at: str = "2026-12-01T10:00:00Z") -> Transfer:
    return Transfer(
        reference,
        "requested",
        network="unclass",
        direction="low to high",
        requester="Dev",
        reviewer="Lead",
        media="DVD",
        classification="U",
        requested_at=at,
        manifest="output/transfers/transfer-unclass-1.json",
        requested_account="corp/dev",
        items=[TransferItem("b.bin", 20, "b" * 64), TransferItem("a.bin", 10, HASH)],
    )


def _receipt(reference: str = "unclass-R1") -> Receipt:
    return Receipt(
        reference,
        sender="Vendor",
        received_by="Lead",
        accepted_against="agreement 12",
        checks="hash; scan",
        received_at="2026-12-02T10:00:00Z",
        received_account="corp/lead",
        items=[ReceiptItem("setup.exe", 99, HASH)],
    )


def none_is_held_at_first(transfers: Transfers, receipts: Receipts) -> None:
    assert transfers.get("unclass-1") is None
    assert transfers.listed() == []
    assert transfers.count_on("unclass") == 0
    assert receipts.get("unclass-R1") is None
    assert receipts.count_on("unclass") == 0


def a_transfer_reads_back_with_its_items_by_path(transfers: Transfers, receipts: Receipts) -> None:
    transfers.put(_requested())
    held = transfers.get("unclass-1")
    assert held is not None
    assert [i.path for i in held.items] == ["a.bin", "b.bin"]
    expected = _requested()
    expected.items.sort(key=lambda i: i.path)
    assert held == expected
    assert transfers.count_on("unclass") == 1


def receiving_replaces_the_items(transfers: Transfers, receipts: Receipts) -> None:
    transfers.put(_requested())
    received = _requested()
    received.state, received.result = "received", "differs"
    received.received_at = "2026-12-03T10:00:00Z"
    received.items = [
        TransferItem("a.bin", 10, HASH, HASH, "intact"),
        TransferItem("extra.bin", 5, "", "c" * 64, "not listed"),
    ]
    transfers.put(received)
    held = transfers.get("unclass-1")
    assert held == received
    assert [r for r, _ in transfers.with_hash("c" * 64)] == ["unclass-1"]


def transfers_list_the_newest_request_first(transfers: Transfers, receipts: Receipts) -> None:
    transfers.put(_requested("unclass-1", "2026-12-01T10:00:00Z"))
    transfers.put(_requested("unclass-2", "2026-12-05T10:00:00Z"))
    assert [t.reference for t in transfers.listed()] == ["unclass-2", "unclass-1"]


def a_receipt_reads_back_and_is_found_by_hash(transfers: Transfers, receipts: Receipts) -> None:
    receipts.add(_receipt())
    assert receipts.get("unclass-R1") == _receipt()
    assert receipts.count_on("unclass") == 1
    assert receipts.count_on("secret") == 0
    assert [(r, i.path) for r, i in receipts.with_hash(HASH)] == [("unclass-R1", "setup.exe")]
    assert [r.reference for r in receipts.listed()] == ["unclass-R1"]


ALL = [
    none_is_held_at_first,
    a_transfer_reads_back_with_its_items_by_path,
    receiving_replaces_the_items,
    transfers_list_the_newest_request_first,
    a_receipt_reads_back_and_is_found_by_hash,
]
