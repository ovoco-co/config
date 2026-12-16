"""The record a file is: every stored SHA-256 the file's checksum matches."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.database import fact_rows, records
from cmkit.store import store

HEX = re.compile(r"^[0-9a-fA-F]{64}$")


@dataclass(frozen=True)
class Match:
    """One record whose stored checksum is the one looked up."""

    kind: str
    record: str


def checksum_of(value: str) -> str | None:
    """Return the SHA-256 of the file the value names, or the value as a checksum, or None.

    Outcomes: a file that exists gives its checksum; otherwise 64 hexadecimal letters give
    themselves in small letters; anything else gives None.
    """
    path = Path(value)
    if path.is_file():
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
        return digest.hexdigest()
    return value.lower() if HEX.match(value) else None


def matches(settings: settings_module.Settings, folder: Path, checksum: str) -> list[Match]:
    """Return each record whose stored SHA-256 is the checksum, in a fixed order.

    Outcomes: a document revision, with each submission it went out in; a transfer item before
    crossing and on arrival; a receipt item; a release media file; a delivery bundle; a file an
    ATC run record lists in the evidence store; no match gives an empty list.
    """
    found: list[Match] = []
    with store.connect(folder) as db:
        for registered in records.current().document_checksums.with_hash(checksum):
            key, revision = registered.document_key, registered.revision
            found.append(Match("document revision", f"{registered.document} rev {revision}"))
            for deliverable, due in db.execute(
                "SELECT deliverable, due FROM submission WHERE document_key = ? AND revision = ?"
                " ORDER BY due, deliverable",
                (key, revision),
            ):
                found.append(Match("submission", f"{deliverable} due {due}"))
        held = records.current()
        for reference, item in held.transfers.with_hash(checksum):
            if item.sha256 == checksum:
                found.append(Match("transfer item", f"{reference} {item.path} (before crossing)"))
            if item.arrived_sha256 == checksum:
                found.append(Match("transfer item", f"{reference} {item.path} (on arrival)"))
        for reference, receipt_item in held.receipts.with_hash(checksum):
            found.append(Match("receipt item", f"{reference} {receipt_item.path}"))
        for table, first, second in (
            ("release_media", "tag", "path"),
            ("delivery_bundle", "tag", "file"),
        ):
            pairs = (
                sorted(
                    (str(r[first]), str(r[second]))
                    for r in held.facts.rows(table, {"sha256": checksum})
                )
                if table in fact_rows.MOVED
                else db.execute(
                    f"SELECT {first}, {second} FROM {table} WHERE sha256 = ? ORDER BY 1, 2",
                    (checksum,),
                )
            )
            for a, b in pairs:
                found.append(Match(table.replace("_", " "), f"{a} {b}"))
        runs = sorted(str(r["folder"]) for r in records.current().facts.rows("atc_run"))
    found += _runs(settings, runs, checksum)
    return found


def _runs(settings: settings_module.Settings, runs: list[str], checksum: str) -> list[Match]:
    if not settings.atc_evidence_store:
        return []
    root = Path(settings.atc_evidence_store)
    root = root if root.is_absolute() else settings.folder / root
    found = []
    for run in runs:
        try:
            body: Any = json.loads((root / run / "run.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        listed = (body.get("evidence") or {}).get("files") or [] if isinstance(body, dict) else []
        found += [
            Match("ATC run", f"{run}: {f.get('path')}")
            for f in listed
            if isinstance(f, dict) and str(f.get("sha256", "")).lower() == checksum
        ]
    return found


def text(match: Match) -> str:
    """Render a match for a person."""
    return f"{match.kind} {match.record}"
