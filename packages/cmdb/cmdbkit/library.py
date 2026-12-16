"""Library records from cm-kit's media record and receipts."""

import re
from typing import Any

Record = dict[str, Any]


class Refused(Exception):
    """A file or a value the library command cannot take."""


def listing_values(listing: Record) -> tuple[int, int]:
    """Return the count of a media listing's files and their size in bytes.

    Outcomes: the count and the size for an intact listing; refused for one that differs.
    """
    if listing.get("result") != "intact":
        raise Refused(f"The listing reads {listing.get('result')}, not intact")
    rows = listing.get("rows") or []
    return len(rows), sum(int(row["Size"]) for row in rows)


def zip_hash(sums: str, zip_name: str) -> str:
    """Return the hash a sums file gives the zip.

    Outcomes: the hash on the zip's line, in small letters, whether the line marks the file in
    binary mode or names it from the folder; refused where no line names the zip.
    """
    for line in sums.splitlines():
        found = re.match(r"^\s*([0-9A-Fa-f]+)\s+\*?(?:\./)?(.+?)\s*$", line)
        if found and found.group(2) == zip_name:
            return found.group(1).lower()
    raise Refused(f"The sums file has no line for {zip_name}")


def media_item(
    count: int, size: int, digest: str, zip_name: str, version: str, location: str
) -> Record:
    """Return the values of a release's Product Media item."""
    return {
        "libraryItemType": "Product Media",
        "productVersion": version,
        "checksum": f"sha256:{digest}",
        "digestFileName": zip_name,
        "fileCount": count,
        "totalSize": f"{size} bytes",
        "libraryLocation": location,
    }


def receipt_of(receipts: list[Record], reference: str) -> Record:
    """Return the receipt of a reference.

    Outcomes: the receipt; refused where no receipt has the reference.
    """
    for receipt in receipts:
        if receipt.get("Receipt") == reference:
            return receipt
    raise Refused(f"The receipts file has no receipt {reference}")


def items_values(items: list[Record]) -> tuple[int, int]:
    """Return the count of a receipt's files and their size in bytes."""
    return len(items), sum(int(item["Size"]) for item in items)


def spelled(name: str, names: set[str] | dict[str, str]) -> str:
    """Return the Name a record spells, matched with case folded, or an empty string."""
    for held in names:
        if held.casefold() == name.casefold() and name:
            return held
    return ""


def receipt_records(
    receipt: Record,
    items: list[Record],
    item_name: str,
    item_type: str,
    version: str,
    location: str,
    organizations: set[str] | dict[str, str],
    people: set[str] | dict[str, str],
) -> tuple[Record, Record, list[str]]:
    """Return a received item's values, its receipt's values, and the values left for a person.

    Outcomes: accepted, or accepted with an exception; the sender and the authorizer named, as
    their records spell them, where a record of that name exists, and left for a person where
    none does; refused where the receipt has no day it was received.
    """
    count, size = items_values(items)
    day = str(receipt.get("Received at") or "")[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", day):
        raise Refused(f"The receipt {receipt.get('Receipt')} has no day it was received")
    item = {
        "libraryItemType": item_type,
        "productVersion": version,
        "fileCount": count,
        "totalSize": f"{size} bytes",
        "libraryLocation": location,
        "receivedDate": day,
    }
    found: Record = {
        "description": f"Intake checks: {receipt['Checks']}." if receipt.get("Checks") else "",
        "libraryItem": item_name,
        "receivedDate": day,
        "acceptedAgainst": receipt["Accepted against"],
        "outcome": "Accepted with exception" if receipt.get("Exception") else "Accepted",
    }
    left: list[str] = []
    sender = str(receipt.get("Sender") or "")
    if spelled(sender, organizations):
        found["receivedFrom"] = spelled(sender, organizations)
    elif sender:
        left.append(f"receivedFrom: {sender}, which has no Actual Organization record")
    if receipt.get("Exception"):
        found["exception"] = receipt["Exception"]
        authorizer = str(receipt.get("Authorized by") or "")
        if spelled(authorizer, people):
            found["exceptionAuthorizedBy"] = spelled(authorizer, people)
        elif authorizer:
            left.append(f"exceptionAuthorizedBy: {authorizer}, which has no Actual Person record")
    if not found["description"]:
        del found["description"]
    return item, found, left


def merged(
    held: list[Record], name: str, values: Record, first: Record
) -> tuple[list[Record], str]:
    """Return a type's records with one record set to the values, and what happened to it.

    Outcomes: new, with the first values added; changed, keeping the values it has that these
    do not set; unchanged, where it has the values already.
    """
    records = [dict(record) for record in held]
    for record in records:
        if str(record.get("Name", "")).casefold() == name.casefold():
            if all(record.get(key) == value for key, value in values.items()):
                return held, "unchanged"
            record.update(values)
            return records, "changed"
    return [*records, {"Name": name, **values, **first}], "new"


def receipt_conflict(held: list[Record], reference: str, item_name: str) -> str | None:
    """Return why a receipt of the reference cannot name the item, or None where it can.

    Outcomes: None where no receipt has the reference, or its receipt names the item already or
    names none; the reason where it names another item.
    """
    for record in held:
        if (
            isinstance(record, dict)
            and str(record.get("Name", "")).casefold() == reference.casefold()
        ):
            named = str(record.get("libraryItem") or "")
            if named and named.casefold() != item_name.casefold():
                return f"Library Receipt {reference} names {named}; give --item {named}"
    return None
