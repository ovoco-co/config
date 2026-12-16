"""Assemble the evidence behind a deliverable from the document records."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import checksum, sheet
from cmkit import settings as settings_module
from cmkit.api import csvfile, moment
from cmkit.document import listing, submissions
from cmkit.errors import Failure
from cmkit.store import store

COLUMNS = ["Item", "State", "Detail"]
GAPS = {
    "Submission": ("overdue",),
    "Decision": ("disapproved",),
    "Revision": ("not registered",),
    "Library copy": ("altered", "missing"),
    "Reviews": ("open comments", "no review"),
    "CDRL": ("not listed",),
}


class NoDeliverable(Failure):
    """The deliverable is not in the submissions."""


class Ambiguous(Failure):
    """The deliverable's number is on more than one contract or order, and none was chosen."""


@dataclass
class Assembled:
    """A deliverable's evidence: its rows, the moment, and the checksum of its file."""

    deliverable: str
    as_of: str
    sha256: str = ""
    contract: str = ""
    delivery_order: str = ""
    rows: list[dict[str, Any]] = field(default_factory=list)


def rows(
    folder: Path, deliverable: str, contract: str | None = None, order: str | None = None
) -> Assembled:
    """Return the state of a deliverable's submission, decision, revision, copy, reviews, CDRL.

    Outcomes: one row for each of the six, from the latest due row of the deliverable on the
    contract and order, or on any where none is given; NoDeliverable when the submissions lack
    it; Ambiguous when it is on more than one contract or order; NoLoad when no submissions
    load has run.
    """
    with store.connect(folder) as db:
        as_of = moment.of(db, submissions.LOADER)
        found = db.execute(
            "SELECT deliverable, document_key, document, revision, due, submitted, letter,"
            " tracking, decision, decided, contract, delivery_order FROM submission"
            " WHERE deliverable_key = ? AND (? IS NULL OR contract_key = ?)"
            " AND (? IS NULL OR delivery_order_key = ?) ORDER BY due DESC",
            (
                sheet.key(deliverable),
                *(contract and sheet.key(contract),) * 2,
                *(order and sheet.key(order),) * 2,
            ),
        ).fetchall()
        if not found:
            raise NoDeliverable(f"Deliverable {deliverable.strip()} is not in the submissions")
        places = sorted({(str(r[10] or ""), str(r[11] or "")) for r in found})
        if len(places) > 1:
            on = submissions.joined([submissions.where(c, o) for c, o in places])
            wanted = "--contract" if len({c for c, _ in places}) > 1 else "--order"
            raise Ambiguous(f"Deliverable {deliverable.strip()} is on {on}; give {wanted}")
        (name, key, document, revision, due, submitted, letter, tracking, decision, decided) = (
            found[0][:10]
        )
        on_contract, on_order = places[0]
        listed = cdrl_row(db, on_contract, on_order, str(name))
        registered = db.execute(
            "SELECT approved_on, approved_by, file, sha256 FROM document_revision"
            " WHERE document_key = ? AND revision = ?",
            (key, revision),
        ).fetchone()
        reviewed = [
            (str(reviewer), str(day), int(still))
            for reviewer, day, still in db.execute(
                "SELECT reviewer, reviewed_on, open FROM document_review"
                " WHERE document_key = ? AND revision = ? ORDER BY reviewed_on, id",
                (key, revision),
            )
        ]
    result = Assembled(str(name), as_of, contract=on_contract, delivery_order=on_order)
    state = submissions.status(due, submitted or "", moment.day(as_of))
    detail = f"due {due}"
    if submitted:
        detail += (
            f", submitted {submitted}, letter {letter or 'none'}, tracking {tracking or 'none'}"
        )
    result.rows.append(dict(zip(COLUMNS, ("Submission", state, detail), strict=True)))
    decided_row = (
        "Decision",
        submissions.decision_of(submitted or "", decision or ""),
        f"decided {decided}" if decided else "",
    )
    result.rows.append(dict(zip(COLUMNS, decided_row, strict=True)))
    copy_state, copy_detail = "", ""
    if registered:
        approved_on, approved_by, file, sha256 = registered
        result.sha256 = str(sha256)
        revision_row = (
            "Revision",
            "registered",
            f"{document} {revision}, approved {approved_on} by {approved_by}",
        )
        path = Path(file)
        copy_detail = str(file)
        if not path.is_file():
            copy_state = "missing"
        else:
            copy_state = "intact" if checksum.of(path) == sha256 else "altered"
    else:
        revision_row = ("Revision", "not registered", f"{document} {revision}")
    result.rows.append(dict(zip(COLUMNS, revision_row, strict=True)))
    result.rows.append(dict(zip(COLUMNS, ("Library copy", copy_state, copy_detail), strict=True)))
    count, still_open, review_state = listing.state(reviewed)
    review_row = ("Reviews", review_state, f"{count} reviewers, {still_open} comments open")
    result.rows.append(dict(zip(COLUMNS, review_row, strict=True)))
    result.rows.append(dict(zip(COLUMNS, listed, strict=True)))
    return result


def cdrl_row(db: Any, contract: str, order: str, number: str) -> tuple[str, str, str]:
    """Return the CDRL row: listed with the CDRL's values, not listed, or not checked."""
    if submissions.cdrls_by_number(db) is None:
        return ("CDRL", "not checked", "")
    found = db.execute(
        "SELECT cdrl, title, did, did_revision, clin, charge_code, direction"
        " FROM contract_deliverable WHERE contract_key = ? AND delivery_order_key = ?"
        " AND cdrl_key = ?",
        (sheet.key(contract), sheet.key(order), sheet.key(number)),
    ).fetchone()
    placed = " ".join(part for part in (contract, order) if part)
    if found is None:
        return ("CDRL", "not listed", f"{placed} {number.strip()}".strip())
    cdrl, title, did, did_revision, clin, charge_code, direction = (str(v or "") for v in found)
    did_text = f"{did} revision {did_revision}" if did_revision else did
    parts = [
        f"{placed} {cdrl} {title}".strip(),
        f"DID {did_text}" if did else "",
        f"CLIN {clin}" if clin else "",
        f"charge code {charge_code}" if charge_code else "",
        direction,
    ]
    return ("CDRL", "listed", ", ".join(part for part in parts if part))


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a piece of the deliverable's evidence has a gap."""
    return any(r["State"] in GAPS.get(str(r["Item"]), ()) for r in rows)


def write(settings: settings_module.Settings, found: Assembled, at: str) -> Path:
    """Write the deliverable's evidence file under the output folder and return its path."""
    folder = settings.output_folder / "evidence"
    folder.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "._-" else "-" for c in found.deliverable)
    path = folder / f"deliverable-{safe}-{csvfile.stamp(at)}.json"
    body = {
        "workspace": settings.name,
        "network": settings.network,
        "project": settings.project,
        "deliverable": found.deliverable,
        "contract": found.contract,
        "delivery_order": found.delivery_order,
        "as_of": found.as_of,
        "assembled_at": at,
        "sha256": found.sha256,
        "complete": not flagged(found.rows),
        "rows": found.rows,
    }
    path.write_text(json.dumps(body, indent=2), encoding="utf-8", newline="\n")
    return path
