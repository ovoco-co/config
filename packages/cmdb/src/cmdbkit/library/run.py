"""The `cm cmdb library` commands: write Library Items and Receipts from cm-kit's output."""

import json
import sys
from pathlib import Path
from typing import Any

from cmdbkit import settings
from cmdbkit.library import items as library
from cmdbkit.records import commands as records
from cmdbkit.records import files
from cmdbkit.report import FAILED, FOUND, OK, show

FIRST = {"distributionStatus": "Held"}


def _names(found_records: files.Found, type_name: str) -> set[str]:
    """Return the Names of a type's records."""
    return {str(r.get("Name", "")) for r in found_records.records.get(type_name, [])}


def _held(found: settings.Settings, type_name: str) -> list[dict[str, Any]]:
    """Return a type's records as its data file has them."""
    path = found.data_folder / files.file_of(type_name)
    loaded: list[dict[str, Any]] = json.loads(path.read_text("utf-8-sig")) if path.is_file() else []
    return loaded


def _refuse(as_json: bool, why: str) -> int:
    """Print why the command refused on the error stream, and return its exit code."""
    if as_json:
        show(as_json, {"refused": why}, [])
    else:
        print(why, file=sys.stderr)
    return FAILED


def _write(
    found: settings.Settings,
    changes: list[tuple[str, str, dict[str, Any], dict[str, Any]]],
    left: list[str],
    dry_run: bool,
    as_json: bool,
) -> int:
    """Set each record to its values, write the files unless a dry run, and report each record."""
    lines, results = [], []
    for type_name, name, values, first in changes:
        updated, outcome = library.merged(_held(found, type_name), name, values, first)
        if outcome != "unchanged" and not dry_run:
            files.write(found.data_folder, type_name, updated)
        lines.append(f"{type_name} {name}: {outcome}")
        results.append({"type": type_name, "name": name, "outcome": outcome})
    lines += [f"Left for you: {entry}" for entry in left]
    if dry_run:
        lines.insert(0, "Dry run: nothing written")
    show(as_json, {"dry_run": dry_run, "records": results, "left": left}, lines)
    return FOUND if left else OK


def media(
    found: settings.Settings,
    item: str,
    listing_file: Path,
    sums_file: Path,
    zip_name: str,
    version: str,
    location: str,
    dry_run: bool,
    as_json: bool,
) -> int:
    """Write a release's Product Media item from a media listing and a sums file."""
    _, found_records, _ = records.read_records(found)
    version = library.spelled(version, _names(found_records, "Version")) or version
    if version not in _names(found_records, "Version"):
        return _refuse(as_json, f"No Version record: {version}")
    try:
        count, size = library.listing_values(json.loads(listing_file.read_text("utf-8-sig")))
        digest = library.zip_hash(sums_file.read_text("utf-8-sig"), zip_name)
    except library.Refused as refused:
        return _refuse(as_json, str(refused))
    except (KeyError, TypeError, AttributeError, ValueError):
        return _refuse(as_json, f"{listing_file} is not the output cm-kit writes")
    values = library.media_item(count, size, digest, zip_name, version, location)
    return _write(found, [("Library Item", item, values, FIRST)], [], dry_run, as_json)


def receipt(
    found: settings.Settings,
    reference: str,
    receipts_file: Path,
    items_file: Path,
    item: str,
    item_type: str,
    version: str,
    location: str,
    dry_run: bool,
    as_json: bool,
) -> int:
    """Write a received item and its Library Receipt from cm-kit's receipts and files."""
    _, found_records, _ = records.read_records(found)
    version = library.spelled(version, _names(found_records, "Version")) or version
    item_type = library.spelled(item_type, _names(found_records, "Library Item Type")) or item_type
    if version not in _names(found_records, "Version"):
        return _refuse(as_json, f"No Version record: {version}")
    if item_type not in _names(found_records, "Library Item Type"):
        return _refuse(as_json, f"No Library Item Type: {item_type}")
    try:
        found_receipt = library.receipt_of(
            json.loads(receipts_file.read_text("utf-8-sig")), reference
        )
        conflict = library.receipt_conflict(_held(found, "Library Receipt"), reference, item)
        if conflict:
            return _refuse(as_json, conflict)
        item_values, receipt_values, left = library.receipt_records(
            found_receipt,
            json.loads(items_file.read_text("utf-8-sig")),
            item,
            item_type,
            version,
            location,
            _names(found_records, "Actual Organization"),
            _names(found_records, "Actual Person"),
        )
    except library.Refused as refused:
        return _refuse(as_json, str(refused))
    except (KeyError, TypeError, AttributeError, ValueError):
        return _refuse(as_json, f"{receipts_file} or {items_file} is not the output cm-kit writes")
    changes = [
        ("Library Item", item, item_values, FIRST),
        ("Library Receipt", reference, receipt_values, {}),
    ]
    return _write(found, changes, left, dry_run, as_json)
