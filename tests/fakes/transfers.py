"""In-memory Transfers and Receipts, for unit tests of the transfer commands."""

from copy import deepcopy

from cmkit.database.transfers import Receipt, ReceiptItem, Transfer, TransferItem


class FakeTransfers:
    """Transfers kept by reference."""

    def __init__(self) -> None:
        self.held: dict[str, Transfer] = {}

    def count_on(self, network: str) -> int:
        return sum(1 for t in self.held.values() if t.network == network)

    def _sorted(self, transfer: Transfer) -> Transfer:
        copy = deepcopy(transfer)
        copy.items.sort(key=lambda i: i.path)
        return copy

    def get(self, reference: str) -> Transfer | None:
        found = self.held.get(reference)
        return self._sorted(found) if found else None

    def listed(self) -> list[Transfer]:
        ordered = sorted(
            self.held.values(), key=lambda t: (t.requested_at or "", t.reference), reverse=True
        )
        return [self._sorted(t) for t in ordered]

    def with_hash(self, sha256: str) -> list[tuple[str, TransferItem]]:
        return sorted(
            (
                (t.reference, deepcopy(i))
                for t in self.held.values()
                for i in t.items
                if sha256 in (i.sha256, i.arrived_sha256)
            ),
            key=lambda found: (found[0], found[1].path),
        )

    def put(self, transfer: Transfer) -> None:
        self.held[transfer.reference] = deepcopy(transfer)


class FakeReceipts:
    """Receipts kept by reference."""

    def __init__(self) -> None:
        self.held: dict[str, Receipt] = {}

    def count_on(self, network: str) -> int:
        return sum(1 for r in self.held if r.startswith(f"{network}-R"))

    def _sorted(self, receipt: Receipt) -> Receipt:
        copy = deepcopy(receipt)
        copy.items.sort(key=lambda i: i.path)
        return copy

    def get(self, reference: str) -> Receipt | None:
        found = self.held.get(reference)
        return self._sorted(found) if found else None

    def listed(self) -> list[Receipt]:
        ordered = sorted(
            self.held.values(), key=lambda r: (r.received_at or "", r.reference), reverse=True
        )
        return [self._sorted(r) for r in ordered]

    def with_hash(self, sha256: str) -> list[tuple[str, ReceiptItem]]:
        return sorted(
            (
                (r.reference, deepcopy(i))
                for r in self.held.values()
                for i in r.items
                if i.sha256 == sha256
            ),
            key=lambda found: (found[0], found[1].path),
        )

    def add(self, receipt: Receipt) -> None:
        assert receipt.reference not in self.held, "a receipt's reference is used once"
        self.held[receipt.reference] = deepcopy(receipt)
