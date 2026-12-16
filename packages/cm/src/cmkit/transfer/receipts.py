"""The library receipt: software received from another organization."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import settings as settings_module
from cmkit.store import store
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
    with store.connect(settings.folder) as db:
        db.execute("BEGIN IMMEDIATE")
        count = db.execute(
            "SELECT COUNT(*) FROM receipt WHERE reference LIKE ?", (f"{settings.network}-R%",)
        ).fetchone()[0]
        reference = f"{settings.network}-R{count + 1}"
        if dry_run:
            db.rollback()
            return Recorded(reference, found)
        db.execute(
            "INSERT INTO receipt VALUES (?,?,?,?,?,?,?,?,?)",
            (
                reference,
                facts["sender"],
                facts["received_by"],
                facts["accepted_against"],
                "; ".join(facts["checks"]),
                facts["exception"],
                facts["authorized_by"],
                at,
                account.signed_in(),
            ),
        )
        db.executemany(
            "INSERT INTO receipt_item VALUES (?,?,?,?)",
            [(reference, i["path"], i["size"], i["sha256"]) for i in found],
        )
        db.commit()
    return Recorded(reference, found)


def rows(folder: Path) -> list[dict[str, Any]]:
    """Return the receipts, newest first."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT r.reference, r.sender, r.received_by, r.accepted_against, r.checks,"
            " r.exception, r.authorized_by, (SELECT COUNT(*) FROM receipt_item i"
            " WHERE i.reference = r.reference), r.received_at FROM receipt r"
            " ORDER BY r.received_at DESC, r.rowid DESC"
        ).fetchall()
    return [dict(zip(COLUMNS, row, strict=True)) for row in found]


def items(folder: Path, reference: str) -> list[dict[str, Any]]:
    """Return a receipt's files with their hashes; Refused when the receipt is unknown."""
    with store.connect(folder) as db:
        if not db.execute("SELECT 1 FROM receipt WHERE reference = ?", (reference,)).fetchone():
            raise Refused(f"Receipt {reference} is not in the store")
        found = db.execute(
            "SELECT path, size, sha256 FROM receipt_item WHERE reference = ? ORDER BY path",
            (reference,),
        ).fetchall()
    return [dict(zip(ITEM_COLUMNS, row, strict=True)) for row in found]
