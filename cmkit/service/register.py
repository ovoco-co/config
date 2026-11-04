"""Load the register of shared services, list it, and report support ends."""

import json
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.record import store
from cmkit.status import moment
from cmkit.status.changes import Report

LOADER = "services"
SHEET = ["Service", "Owner", "Host", "Version", "Support End", "Depends On", "Criticality"]
COLUMNS = ["Service", "Owner", "Host", "Version", "Support end", "Criticality", "Depends on"]
SUPPORT_COLUMNS = ["Service", "Owner", "Version", "Support end", "Days left", "Support"]


@dataclass
class Loaded:
    """What one load of the services sheet read and changed."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: int = 0
    added: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    unchanged: int = 0
    skipped: list[tuple[int, str]] = field(default_factory=list)
    written: bool = False
    unknown: list[str] = field(default_factory=list)

    def flagged(self) -> bool:
        """Return whether a row was skipped or a dependency is unknown."""
        return bool(self.skipped or self.unknown)


def now() -> str:
    """Return the time as the store writes it."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def text(report: Loaded) -> str:
    """Render the load report for a person."""

    def names(items: list[str]) -> str:
        return ", ".join(items) or "none"

    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    if report.skipped:
        lines.append(sheet.WOULD if report.dry_run else sheet.NOTHING)
    skipped = ", ".join(f"line {line} ({reason})" for line, reason in report.skipped) or "none"
    lines.append(f"Read: {report.read}")
    if not report.skipped:
        lines += [
            f"Added: {names(report.added)}",
            f"Changed: {names(report.changed)}",
            f"Removed: {names(report.removed)}",
            f"Unchanged: {report.unchanged}",
        ]
    lines += [
        f"Skipped: {skipped}",
        f"Unknown dependencies: {names(report.unknown)}",
    ]
    return "\n".join(lines)


def load(settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool) -> Loaded:
    """Make the service rows equal to the sheet's valid rows and report the differences."""
    started = now()
    rows = sheet.read(path, SHEET)
    report = Loaded(LOADER, started, started, dry_run, read=len(rows))
    kept: dict[str, tuple[int, tuple[str, ...]]] = {}
    seen: dict[str, tuple[int, str]] = {}
    for line, cells in rows:
        blank = next((c for c in ("Service", "Owner") if not cells[c]), None)
        fault = f"no {blank}" if blank else None
        if not fault and cells["Support End"]:
            fault = sheet.bad_day(cells["Support End"])
        at = sheet.key(cells["Service"])
        if cells["Service"] and at in seen:
            fault = f"{seen[at][1]} is on line {seen[at][0]} already"
        elif cells["Service"]:
            seen[at] = (line, cells["Service"])
        if fault:
            report.skipped.append((line, fault))
            continue
        needs = ";".join(sheet.updates(cells["Depends On"]))
        kept[at] = (
            line,
            (
                cells["Service"],
                cells["Owner"],
                cells["Host"],
                cells["Version"],
                cells["Support End"],
                needs,
                cells["Criticality"],
            ),
        )
    for at, (_, values) in kept.items():
        for need in filter(None, values[5].split(";")):
            if sheet.key(need) not in kept or sheet.key(need) == at:
                report.unknown.append(f"{values[0]} needs {need}")
    report.unknown.sort()
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        stored = {
            row[0]: tuple(row[1:])
            for row in db.execute(
                "SELECT service_key, name, owner, host, version, support_end, depends_on,"
                " criticality FROM service"
            )
        }
        for at, (_, values) in kept.items():
            if at not in stored:
                report.added.append(values[0])
                db.execute("INSERT INTO service VALUES (?,?,?,?,?,?,?,?,?)", (at, *values, started))
            elif stored[at][1:] == values[1:]:
                report.unchanged += 1
            else:
                report.changed.append(str(stored[at][0]))
                db.execute(
                    "UPDATE service SET owner = ?, host = ?, version = ?, support_end = ?,"
                    " depends_on = ?, criticality = ?, loaded_at = ? WHERE service_key = ?",
                    (*values[1:], started, at),
                )
        for at, values in stored.items():
            if at not in kept:
                report.removed.append(str(values[0]))
                db.execute("DELETE FROM service WHERE service_key = ?", (at,))
        for items in (report.added, report.changed, report.removed):
            items.sort()
        report.finished = now()
        if not rows:
            report.skipped.append((1, "the sheet has no rows"))
        if dry_run or report.skipped:
            db.rollback()
            return report
        report.written = True
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (LOADER, started, report.finished, json.dumps({"read": report.read})),
        )
        db.commit()
    return report


def rows(folder: Path) -> list[dict[str, Any]]:
    """Return the services by name."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT name, owner, host, version, support_end, criticality, depends_on FROM service"
            " ORDER BY service_key"
        ).fetchall()
    return [dict(zip(COLUMNS, row, strict=True)) for row in found]


def support(end: str, today: str, days: int) -> tuple[str, int | str]:
    """Return a service's support state on a day and the days left.

    Outcomes: ended, when the end is before the day; ends soon, when it is within the days;
    blank otherwise, and for a service with no end.
    """
    if not end:
        return "", ""
    left = (date.fromisoformat(end) - date.fromisoformat(today)).days
    if left < 0:
        return "ended", left
    return ("ends soon" if left <= days else ""), left


def ending(folder: Path, days: int) -> Report:
    """Return the services whose support ended or ends within the days, soonest first."""
    with store.connect(folder) as db:
        as_of = moment.of(db, LOADER)
        found = db.execute("SELECT name, owner, version, support_end FROM service").fetchall()
    report = Report(as_of, LOADER)
    for name, owner, version, end in found:
        state, left = support(end or "", moment.day(as_of), days)
        if state:
            values = (name, owner, version, end, left, state)
            report.rows.append(dict(zip(SUPPORT_COLUMNS, values, strict=True)))
    report.rows.sort(key=lambda r: (r["Days left"], r["Service"]))
    return report
