"""The library receipt: software received from another organization."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import settings as settings_module
from cmkit.database import records
from cmkit.database.transfers import Receipt, ReceiptItem
from cmkit.transfer import manifest
from cmkit.transfer.book import Refused

COLUMNS = [
    "Receipt",
    "Sender",
    "Received by",
    "Accepted against",
    "Checks",
    "Exception",
    "Authorized by",
    "Items",
    "Received at",
]
ITEM_COLUMNS = ["Item", "Size", "Hash"]


@dataclass
class Recorded:
    """A receipt as recorded: its reference and its items."""

    reference: str
    items: list[dict[str, Any]]


def record(
    settings: settings_module.Settings, folder: Path, facts: dict[str, Any], at: str, dry_run: bool
) -> Recorded:
    """Record a receipt of the folder's files, each with its hash.

    Outcomes: recorded with the next receipt reference of this network, with the account that
    ran the command; Refused when an
    exception names no person who authorized it, or a person is named with no exception;
    NoItems for a missing or empty folder.
    """
    if facts["exception"] and not facts["authorized_by"]:
        raise Refused("An exception needs --authorized-by")
    if facts["authorized_by"] and not facts["exception"]:
        raise Refused("--authorized-by goes with --exception")
    found = manifest.items(folder)
    session = records.current()
    reference = f"{settings.network}-R{session.receipts.count_on(settings.network) + 1}"
    if dry_run:
        return Recorded(reference, found)
    session.receipts.add(
        Receipt(
            reference,
            sender=facts["sender"],
            received_by=facts["received_by"],
            accepted_against=facts["accepted_against"],
            checks="; ".join(facts["checks"]),
            exception=facts["exception"],
            authorized_by=facts["authorized_by"],
            received_at=at,
            received_account=account.signed_in(),
            items=[ReceiptItem(i["path"], i["size"], i["sha256"]) for i in found],
        )
    )
    session.commit()
    return Recorded(reference, found)


def rows() -> list[dict[str, Any]]:
    """Return the receipts, newest first."""
    found = [
        (
            r.reference,
            r.sender,
            r.received_by,
            r.accepted_against,
            r.checks,
            r.exception,
            r.authorized_by,
            len(r.items),
            r.received_at,
        )
        for r in records.current().receipts.listed()
    ]
    return [dict(zip(COLUMNS, row, strict=True)) for row in found]


def items(reference: str) -> list[dict[str, Any]]:
    """Return a receipt's files with their hashes; Refused when the receipt is unknown."""
    held = records.current().receipts.get(reference)
    if held is None:
        raise Refused(f"Receipt {reference} is not in the CM database")
    return [dict(zip(ITEM_COLUMNS, (i.path, i.size, i.sha256), strict=True)) for i in held.items]
