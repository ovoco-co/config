"""Load the deliverable submissions and report the delivery status."""

import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.document.register import Report as Written
from cmkit.document.register import finish, now
from cmkit.record import store
from cmkit.status import moment
from cmkit.status.changes import Report

LOADER = "submissions"
CDRL_LOADER = "cdrls"
SHEET = ["Deliverable", "Document", "Revision", "Due", "Submitted", "Letter", "Tracking"]
DECIDED = ("Decision", "Decided", "Decision Letter")
PLACED = ("Contract", "Delivery Order")
OPTIONAL = (*DECIDED, *PLACED)
COLUMNS = [SHEET[0], *PLACED, *SHEET[1:], *DECIDED, "Registered", "Status"]
TABLE = "submission"
STORED = (
    "deliverable_key",
    "deliverable",
    "document_key",
    "document",
    "revision",
    "due",
    "submitted",
    "letter",
    "tracking",
    "loaded_at",
    "decision",
    "decided",
    "decision_letter",
    "contract_key",
    "contract",
    "delivery_order_key",
    "delivery_order",
)
INSERT = f"INSERT INTO {TABLE} ({', '.join(STORED)}) VALUES ({','.join('?' * len(STORED))})"
DECISIONS = ("approved", "approved with comments", "disapproved")
ALL = "all"


@dataclass
class Loaded:
    """What one load of the submissions sheet read and kept."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: int = 0
    kept: int = 0
    skipped: list[tuple[int, str]] = field(default_factory=list)
    written: bool = False
    checks_cdrls: bool = False
    cdrls: int = 0

    def flagged(self) -> bool:
        """Return whether a row was skipped."""
        return bool(self.skipped)


def text(report: Loaded) -> str:
    """Render the load report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    if report.skipped:
        lines.append(sheet.WOULD if report.dry_run else sheet.NOTHING)
    skipped = ", ".join(f"line {line} ({reason})" for line, reason in report.skipped) or "none"
    if report.checks_cdrls:
        lines.append(
            f"CDRL list: {report.cdrls} CDRLs, each deliverable checked"
            if report.cdrls
            else "CDRL list: not loaded; deliverables not checked"
        )
    return "\n".join(
        [
            *lines,
            f"Read: {report.read}",
            *([f"Kept: {report.kept}"] if not report.skipped else []),
            f"Skipped: {skipped}",
        ]
    )


def status(due: str, submitted: str, today: str) -> str:
    """Return a deliverable's status on a day.

    Outcomes: submitted, on or before the due day; late, after it; due, not submitted and the
    due day is today or later; overdue, not submitted and the due day is past.
    """
    if submitted:
        return "submitted" if submitted <= due else "late"
    return "due" if due >= today else "overdue"


def cdrls_by_number(db: sqlite3.Connection) -> dict[str, list[tuple[str, str]]] | None:
    """Return each CDRL number's contracts and orders, or None when no list has been loaded."""
    loaded = db.execute(
        "SELECT 1 FROM load_run WHERE loader = ? AND dry_run = 0", (CDRL_LOADER,)
    ).fetchone()
    if loaded is None:
        return None
    found: dict[str, list[tuple[str, str]]] = {}
    for number, contract, order in db.execute(
        "SELECT cdrl_key, contract, delivery_order FROM contract_deliverable"
        " ORDER BY contract_key, delivery_order_key"
    ):
        found.setdefault(str(number), []).append((str(contract or ""), str(order or "")))
    return found


def chosen(current: str, option: str | None) -> str | None:
    """Return the contract a report lists, or None for every contract.

    Outcomes: every contract for the option all; the option where given; else the settings
    file's current contract; else every contract.
    """
    picked = (option if option is not None else current).strip()
    return None if not picked or sheet.key(picked) == ALL else picked


def where(contract: str, order: str) -> str:
    """Return a contract and order as a message names them, blanks left out."""
    return " ".join(part for part in (contract, order) if part) or "no contract"


def joined(names: list[str]) -> str:
    """Return names as a sentence lists them: two with and, more with commas and a last and."""
    if len(names) < 3:
        return " and ".join(names)
    return ", ".join(names[:-1]) + ", and " + names[-1]


def matched(
    cells: dict[str, str], listed: dict[str, list[tuple[str, str]]] | None
) -> tuple[str, str, str | None]:
    """Return the contract and order a row's deliverable is on, and the fault of none or several.

    Outcomes: the row's own contract and order with no list loaded; the list's, where one CDRL
    has the number and the contract and order the row gives; not on the CDRL list, where none
    has; on the CDRL list under each, where several have, asking for the contract and order.
    """
    contract = cells.get("Contract", "").strip()
    order = cells.get("Delivery Order", "").strip()
    if listed is None:
        return contract, order, None
    deliverable = cells["Deliverable"].strip()
    found = [
        (c, o)
        for c, o in listed.get(sheet.key(deliverable), [])
        if (not contract or sheet.key(c) == sheet.key(contract))
        and (not order or sheet.key(o) == sheet.key(order))
    ]
    if len(found) == 1:
        return *found[0], None
    if not found:
        of = f" of {where(contract, order)}" if contract or order else ""
        return contract, order, f"{deliverable}{of} is not on the CDRL list"
    under = joined([where(c, o) for c, o in found])
    return (
        contract,
        order,
        f"{deliverable} is on the CDRL list under {under}; give its Contract and Delivery Order",
    )


def decision_fault(cells: dict[str, str]) -> str | None:
    """Return the fault of a row's decision and its day, or None for a valid pair."""
    decision, decided = cells.get("Decision", ""), cells.get("Decided", "")
    if cells.get("Decision Letter", "") and not decision:
        return "a Decision Letter with no Decision"
    if decision and not cells["Submitted"]:
        return "a decision with no Submitted day"
    if decided and not decision:
        return "a Decided day with no Decision"
    if decision and sheet.key(decision) not in DECISIONS:
        return f"decision {decision} is not approved, approved with comments, or disapproved"
    if decided:
        fault = sheet.bad_day(decided)
        if fault:
            return fault
        if decided < cells["Submitted"]:
            return f"decided {decided}, before it was submitted"
    return None


def load(settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool) -> Loaded:
    """Make the submission rows equal to the sheet's valid rows."""
    started = now()
    rows = sheet.read(path, SHEET, OPTIONAL)
    report = Loaded(LOADER, started, started, dry_run, read=len(rows), checks_cdrls=True)
    seen: dict[tuple[str, str, str, str], tuple[int, str]] = {}
    with store.connect(folder) as db:
        listed = cdrls_by_number(db)
        report.cdrls = sum(len(found) for found in (listed or {}).values())
        db.execute("BEGIN IMMEDIATE")
        store.rekey(db, TABLE)
        db.execute(f"DELETE FROM {TABLE}")
        for line, cells in rows:
            blank = next(
                (c for c in ("Deliverable", "Document", "Revision", "Due") if not cells[c]), None
            )
            fault = f"no {blank}" if blank else sheet.bad_day(cells["Due"])
            if not fault and cells["Submitted"]:
                fault = sheet.bad_day(cells["Submitted"])
            contract, order = "", ""
            if not fault:
                contract, order, fault = matched(cells, listed)
            if not fault:
                fault = decision_fault(cells)
            at = (
                sheet.key(contract),
                sheet.key(order),
                sheet.key(cells["Deliverable"]),
                cells["Due"],
            )
            if not fault and at in seen:
                first_line, spelled = seen[at]
                of = f" of {where(contract, order)}" if contract or order else ""
                fault = f"{spelled}{of} due {cells['Due']} is on line {first_line} already"
            if fault:
                report.skipped.append((line, fault))
                continue
            seen[at] = (line, cells["Deliverable"])
            report.kept += 1
            db.execute(
                INSERT,
                (
                    at[2],
                    cells["Deliverable"],
                    sheet.key(cells["Document"]),
                    cells["Document"],
                    cells["Revision"],
                    cells["Due"],
                    cells["Submitted"],
                    cells["Letter"],
                    cells["Tracking"],
                    started,
                    sheet.key(cells.get("Decision", "")),
                    cells.get("Decided", ""),
                    cells.get("Decision Letter", ""),
                    at[0],
                    contract,
                    at[1],
                    order,
                ),
            )
        if not rows:
            report.skipped.append((1, "the sheet has no rows"))
        report.written = not dry_run and not report.skipped
        written = Written(LOADER, started, started, not report.written)
        report.finished = finish(db, written, {"read": report.read, "kept": report.kept}).finished
    return report


def deliveries(folder: Path, contract: str | None = None) -> Report:
    """Return each submission of a contract, or of every contract, with its status, by due day."""
    with store.connect(folder) as db:
        as_of = moment.of(db, LOADER)
        registered = set(db.execute("SELECT document_key, revision FROM document_revision"))
        found = db.execute(
            "SELECT deliverable, document, revision, due, submitted, letter, tracking,"
            " decision, decided, decision_letter, contract, delivery_order, document_key"
            " FROM submission"
            " WHERE ? IS NULL OR contract_key = ?"
            " ORDER BY due, deliverable_key, contract_key, delivery_order_key",
            (contract and sheet.key(contract),) * 2,
        ).fetchall()
    report = Report(as_of, LOADER)
    for *shown, key in found:
        given: dict[str, Any] = dict(zip([*SHEET, *OPTIONAL], shown, strict=True))
        row = {column: given.get(column) or "" for column in COLUMNS}
        row["Decision"] = decision_of(row["Submitted"], row["Decision"])
        row["Registered"] = "yes" if (key, row["Revision"]) in registered else "no"
        row["Status"] = status(row["Due"], row["Submitted"], moment.day(as_of))
        report.rows.append(row)
    return report


def decision_of(submitted: str, decision: str) -> str:
    """Return a submission's decision: as recorded; awaiting, submitted with none; blank before."""
    return decision or ("awaiting" if submitted else "")


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a deliverable is overdue, or its latest row is disapproved."""
    latest = {
        tuple(sheet.key(str(r[c])) for c in ("Contract", "Delivery Order", "Deliverable")): r
        for r in sorted(rows, key=lambda r: r["Due"])
    }
    return any(r["Status"] == "overdue" for r in rows) or any(
        r["Decision"] == "disapproved" for r in latest.values()
    )
