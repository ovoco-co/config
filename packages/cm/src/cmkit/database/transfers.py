"""Transfers and receipts: the ports, their records, and the SQL Server adapters.

A transfer moves a batch of items between networks: requested, approved by a data transfer
agent, and checked item by item on arrival. A receipt records software received from another
organization, file by file. A reference names its network ("unclass-7", "unclass-R2"), so it
is unique in the network's CM database.
"""

from dataclasses import dataclass, field
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


@dataclass
class TransferItem:
    """One item of a transfer: its hash before crossing, and on arrival with the result."""

    path: str
    size: int | None = None
    sha256: str | None = None
    arrived_sha256: str | None = None
    result: str | None = None


@dataclass
class Transfer:
    """One transfer, from request to arrival, with its items."""

    reference: str
    state: str
    network: str | None = None
    direction: str | None = None
    requester: str | None = None
    reviewer: str | None = None
    media: str | None = None
    classification: str | None = None
    requested_at: str | None = None
    agent: str | None = None
    approved_at: str | None = None
    received_at: str | None = None
    result: str | None = None
    manifest: str | None = None
    received_by: str | None = None
    requested_account: str | None = None
    approved_account: str | None = None
    received_account: str | None = None
    items: list[TransferItem] = field(default_factory=list)


@dataclass
class ReceiptItem:
    """One file of a receipt, with its hash."""

    path: str
    size: int | None = None
    sha256: str | None = None


@dataclass
class Receipt:
    """One receipt of software from another organization, with its files."""

    reference: str
    sender: str | None = None
    received_by: str | None = None
    accepted_against: str | None = None
    checks: str | None = None
    exception: str | None = None
    authorized_by: str | None = None
    received_at: str | None = None
    received_account: str | None = None
    items: list[ReceiptItem] = field(default_factory=list)


class Transfers(Protocol):
    """What the transfer commands and the record search need of the transfers."""

    def count_on(self, network: str) -> int:
        """Return how many transfers the network has requested."""
        ...

    def get(self, reference: str) -> Transfer | None:
        """Return the transfer with its items, or None."""
        ...

    def listed(self) -> list[Transfer]:
        """Return every transfer with its items, the newest request first."""
        ...

    def with_hash(self, sha256: str) -> list[tuple[str, TransferItem]]:
        """Return each item hashed so before crossing or on arrival, by reference and path."""
        ...

    def put(self, transfer: Transfer) -> None:
        """Keep the transfer and exactly its items, replacing what was held for it."""
        ...


class Receipts(Protocol):
    """What the receipt commands and the record search need of the receipts."""

    def count_on(self, network: str) -> int:
        """Return how many receipts the network has recorded."""
        ...

    def get(self, reference: str) -> Receipt | None:
        """Return the receipt with its files, or None."""
        ...

    def listed(self) -> list[Receipt]:
        """Return every receipt with its files, the newest first."""
        ...

    def with_hash(self, sha256: str) -> list[tuple[str, ReceiptItem]]:
        """Return each file hashed so, by reference and path."""
        ...

    def add(self, receipt: Receipt) -> None:
        """Keep a new receipt and its files."""
        ...


HEAD = (
    "state",
    "network",
    "direction",
    "requester",
    "reviewer",
    "media",
    "classification",
    "requested_at",
    "agent",
    "approved_at",
    "received_at",
    "result",
    "manifest",
    "received_by",
    "requested_account",
    "approved_account",
    "received_account",
)
TIMES = ("requested_at", "approved_at", "received_at")
ITEM = ("path", "size", "sha256", "arrived_sha256", "result")
RECEIPT = (
    "sender",
    "received_by",
    "accepted_against",
    "checks",
    "exception",
    "authorized_by",
    "received_at",
    "received_account",
)
RECEIPT_ITEM = ("path", "size", "sha256")


def _listed(names: tuple[str, ...]) -> str:
    return ", ".join(f"[{n}]" for n in names)


def _to(name: str, value: Any) -> Any:
    return convert.to_time(value) if name in TIMES else value


def _from(name: str, value: Any) -> Any:
    return convert.from_time(value) if name in TIMES else value


class SqlServerTransfers:
    """The transfers in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def count_on(self, network: str) -> int:
        """Return how many transfers the network has requested."""
        rows = sqlserver.query(
            self._connection,
            "SELECT COUNT(*) FROM [records].[transfer] WHERE [network] = %s;",
            (network,),
        )
        return int(rows[0][0])

    def _read(self, where: str, values: tuple[str, ...]) -> list[Transfer]:
        heads = sqlserver.query(
            self._connection,
            f"SELECT [reference], {_listed(HEAD)} FROM [records].[transfer] WHERE {where}"
            " ORDER BY [requested_at] DESC, [reference] DESC;",
            values,
        )
        items = sqlserver.query(
            self._connection,
            f"SELECT i.[reference], {', '.join(f'i.[{n}]' for n in ITEM)}"
            " FROM [records].[transfer_item] i JOIN [records].[transfer] t"
            f" ON t.[reference] = i.[reference] WHERE {where.replace('[', 't.[')}"
            " ORDER BY i.[path];",
            values,
        )
        found = []
        for reference, *rest in heads:
            held = {n: _from(n, v) for n, v in zip(HEAD, rest, strict=True)}
            listed = [
                TransferItem(**dict(zip(ITEM, values_of, strict=True)))
                for of, *values_of in items
                if of == reference
            ]
            found.append(Transfer(reference, **held, items=listed))
        return found

    def get(self, reference: str) -> Transfer | None:
        """Return the transfer with its items, or None."""
        found = self._read("[reference] = %s", (reference,))
        return found[0] if found else None

    def listed(self) -> list[Transfer]:
        """Return every transfer with its items, the newest request first."""
        return self._read("1 = 1", ())

    def with_hash(self, sha256: str) -> list[tuple[str, TransferItem]]:
        """Return each item hashed so before crossing or on arrival, by reference and path."""
        rows = sqlserver.query(
            self._connection,
            f"SELECT [reference], {_listed(ITEM)} FROM [records].[transfer_item]"
            " WHERE [sha256] = %s OR [arrived_sha256] = %s ORDER BY [reference], [path];",
            (sha256, sha256),
        )
        return [
            (str(reference), TransferItem(**dict(zip(ITEM, rest, strict=True))))
            for reference, *rest in rows
        ]

    def put(self, transfer: Transfer) -> None:
        """Keep the transfer and exactly its items, replacing what was held for it."""
        values = tuple(_to(n, getattr(transfer, n)) for n in HEAD)
        sets = ", ".join(f"[{n}] = %s" for n in HEAD)
        sqlserver.execute(
            self._connection,
            f"UPDATE [records].[transfer] SET {sets} WHERE [reference] = %s;",
            (*values, transfer.reference),
        )
        held = sqlserver.query(
            self._connection,
            "SELECT COUNT(*) FROM [records].[transfer] WHERE [reference] = %s;",
            (transfer.reference,),
        )
        if not held[0][0]:
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[transfer] ([reference], {_listed(HEAD)})"
                f" VALUES ({', '.join(['%s'] * (1 + len(HEAD)))});",
                (transfer.reference, *values),
            )
        sqlserver.execute(
            self._connection,
            "DELETE FROM [records].[transfer_item] WHERE [reference] = %s;",
            (transfer.reference,),
        )
        for item in transfer.items:
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[transfer_item] ([reference], {_listed(ITEM)})"
                f" VALUES ({', '.join(['%s'] * (1 + len(ITEM)))});",
                (transfer.reference, *(getattr(item, n) for n in ITEM)),
            )


class SqlServerReceipts:
    """The receipts in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def count_on(self, network: str) -> int:
        """Return how many receipts the network has recorded."""
        rows = sqlserver.query(
            self._connection,
            "SELECT COUNT(*) FROM [records].[receipt] WHERE [reference] LIKE %s;",
            (f"{network}-R%",),
        )
        return int(rows[0][0])

    def _read(self, where: str, values: tuple[str, ...]) -> list[Receipt]:
        heads = sqlserver.query(
            self._connection,
            f"SELECT [reference], {_listed(RECEIPT)} FROM [records].[receipt] WHERE {where}"
            " ORDER BY [received_at] DESC, [reference] DESC;",
            values,
        )
        items = sqlserver.query(
            self._connection,
            f"SELECT i.[reference], {', '.join(f'i.[{n}]' for n in RECEIPT_ITEM)}"
            " FROM [records].[receipt_item] i JOIN [records].[receipt] r"
            f" ON r.[reference] = i.[reference] WHERE {where.replace('[', 'r.[')}"
            " ORDER BY i.[path];",
            values,
        )
        found = []
        for reference, *rest in heads:
            held = {n: _from(n, v) for n, v in zip(RECEIPT, rest, strict=True)}
            listed = [
                ReceiptItem(**dict(zip(RECEIPT_ITEM, values_of, strict=True)))
                for of, *values_of in items
                if of == reference
            ]
            found.append(Receipt(reference, **held, items=listed))
        return found

    def get(self, reference: str) -> Receipt | None:
        """Return the receipt with its files, or None."""
        found = self._read("[reference] = %s", (reference,))
        return found[0] if found else None

    def listed(self) -> list[Receipt]:
        """Return every receipt with its files, the newest first."""
        return self._read("1 = 1", ())

    def with_hash(self, sha256: str) -> list[tuple[str, ReceiptItem]]:
        """Return each file hashed so, by reference and path."""
        rows = sqlserver.query(
            self._connection,
            f"SELECT [reference], {_listed(RECEIPT_ITEM)} FROM [records].[receipt_item]"
            " WHERE [sha256] = %s ORDER BY [reference], [path];",
            (sha256,),
        )
        return [
            (str(reference), ReceiptItem(**dict(zip(RECEIPT_ITEM, rest, strict=True))))
            for reference, *rest in rows
        ]

    def add(self, receipt: Receipt) -> None:
        """Keep a new receipt and its files."""
        sqlserver.execute(
            self._connection,
            f"INSERT INTO [records].[receipt] ([reference], {_listed(RECEIPT)})"
            f" VALUES ({', '.join(['%s'] * (1 + len(RECEIPT)))});",
            (receipt.reference, *(_to(n, getattr(receipt, n)) for n in RECEIPT)),
        )
        for item in receipt.items:
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[receipt_item] ([reference], {_listed(RECEIPT_ITEM)})"
                f" VALUES ({', '.join(['%s'] * (1 + len(RECEIPT_ITEM)))});",
                (receipt.reference, *(getattr(item, n) for n in RECEIPT_ITEM)),
            )
