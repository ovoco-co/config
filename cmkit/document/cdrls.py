"""Load the CDRL list CMDB-kit's exchange writes, for the submissions load to check against."""

from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.document.register import Report as Written
from cmkit.document.register import finish, now
from cmkit.document.submissions import CDRL_LOADER as LOADER
from cmkit.document.submissions import Loaded
from cmkit.document.submissions import text as text
from cmkit.record import store

SHEET = ["CDRL", "Title"]
OPTIONAL = (
    "DID",
    "Contract",
    "Delivery Order",
    "Direction",
    "CLIN",
    "Charge Code",
    "DID Revision",
)
TABLE = "contract_deliverable"
COLUMNS = (
    "contract_key",
    "delivery_order_key",
    "cdrl_key",
    "cdrl",
    "title",
    "did",
    "contract",
    "delivery_order",
    "direction",
    "loaded_at",
    "clin",
    "charge_code",
    "did_revision",
)
INSERT = f"INSERT INTO {TABLE} ({', '.join(COLUMNS)}) VALUES ({','.join('?' * len(COLUMNS))})"


def named(cells: dict[str, str]) -> str:
    """Return a CDRL as a message names it: its contract, order, and number, blanks left out."""
    parts = (cells.get("Contract", ""), cells.get("Delivery Order", ""), cells["CDRL"])
    return " ".join(part.strip() for part in parts if part.strip())


def load(settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool) -> Loaded:
    """Make the CDRL rows equal to the sheet's valid rows, each keyed by contract, order, number."""
    started = now()
    rows = sheet.read(path, SHEET, OPTIONAL)
    report = Loaded(LOADER, started, started, dry_run, read=len(rows))
    seen: dict[tuple[str, str, str], int] = {}
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        store.rekey(db, TABLE)
        db.execute(f"DELETE FROM {TABLE}")
        for line, cells in rows:
            at = (
                sheet.key(cells.get("Contract", "")),
                sheet.key(cells.get("Delivery Order", "")),
                sheet.key(cells["CDRL"]),
            )
            fault = "no CDRL" if not at[2] else None
            if not fault and at in seen:
                fault = f"{named(cells)} is on line {seen[at]} already"
            if fault:
                report.skipped.append((line, fault))
                continue
            seen[at] = line
            report.kept += 1
            db.execute(
                INSERT,
                (
                    *at,
                    cells["CDRL"].strip(),
                    cells["Title"],
                    cells.get("DID", ""),
                    cells.get("Contract", "").strip(),
                    cells.get("Delivery Order", "").strip(),
                    cells.get("Direction", ""),
                    started,
                    cells.get("CLIN", ""),
                    cells.get("Charge Code", ""),
                    cells.get("DID Revision", ""),
                ),
            )
        if not rows:
            report.skipped.append((1, "the sheet has no rows"))
        report.written = not dry_run and not report.skipped
        written = Written(LOADER, started, started, not report.written)
        report.finished = finish(db, written, {"read": report.read, "kept": report.kept}).finished
    return report
