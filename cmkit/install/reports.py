"""Load the install reports and list the installs."""

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.install.expected import now, skips
from cmkit.record import store

LOADER = "installs"
REQUIRED = ["Site", "System", "Release", "Updates", "Media", "Date", "Installed By"]
OPTIONAL = ("Case",)
COLUMNS = ["Date", "Site", "System", "Release", "Updates", "Media", "Installed by", "Case"]


@dataclass
class Report:
    """What one load of install reports read and wrote."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: int = 0
    new: int = 0
    already: int = 0
    corrected: list[str] = field(default_factory=list)
    skipped: list[tuple[int, str]] = field(default_factory=list)

    def flagged(self) -> bool:
        """Return whether a row was skipped."""
        return bool(self.skipped)


def text(report: Report) -> str:
    """Render the report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    lines += [
        f"Read: {report.read}",
        f"New: {report.new}",
        f"Already loaded: {report.already}",
        f"Corrected: {', '.join(report.corrected) or 'none'}",
        f"Skipped: {skips(report.skipped)}",
    ]
    return "\n".join(lines)


def _fault(cells: dict[str, str]) -> str | None:
    blank = next((c for c in ("Site", "System", "Release", "Date") if not cells[c]), None)
    if blank:
        return f"no {blank}"
    try:
        valid = date.fromisoformat(cells["Date"]).isoformat() == cells["Date"]
    except ValueError:
        valid = False
    return None if valid else f"date {cells['Date']} is not year-month-day"


def load(settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool) -> Report:
    """Write each install in the table, keyed by site, system, date, and release.

    Outcomes per row: new; already loaded, when the stored install is the same; corrected, when
    the stored install has other updates, media, installer, or case, which the row replaces;
    skipped with a reason.
    """
    started = now()
    rows = sheet.read(path, REQUIRED, OPTIONAL)
    report = Report(LOADER, started, started, dry_run, read=len(rows))
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        seen: dict[tuple[str, str, str, str], int] = {}
        for line, cells in rows:
            fault = _fault(cells)
            at = (
                sheet.key(cells["Site"]),
                sheet.key(cells["System"]),
                cells["Date"],
                cells["Release"],
            )
            if not fault and at in seen:
                label = f"{cells['Site']} / {cells['System']} {cells['Date']}"
                fault = f"{label} is on line {seen[at]} already"
            if fault:
                report.skipped.append((line, fault))
                continue
            seen[at] = line
            found = db.execute(
                "SELECT updates, media, installed_by, case_name FROM install"
                " WHERE site_key = ? AND system_key = ? AND date = ? AND release = ?",
                at,
            ).fetchone()
            kept_case = str(found[3] or "") if found else ""
            rest = (
                ";".join(sheet.updates(cells["Updates"])),
                cells["Media"],
                cells["Installed By"],
                cells["Case"] if "Case" in cells else kept_case,
            )
            if found and tuple(found) == rest:
                report.already += 1
                continue
            if found:
                report.corrected.append(f"{cells['Site']} / {cells['System']} {cells['Date']}")
                db.execute(
                    "UPDATE install SET updates = ?, media = ?, installed_by = ?, case_name = ?,"
                    " loaded_at = ? WHERE site_key = ? AND system_key = ? AND date = ?"
                    " AND release = ?",
                    (*rest, started, *at),
                )
                continue
            report.new += 1
            db.execute(
                "INSERT INTO install (site_key, system_key, site, system, release, updates, media,"
                " date, installed_by, case_name, loaded_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    at[0],
                    at[1],
                    cells["Site"],
                    cells["System"],
                    cells["Release"],
                    ";".join(sheet.updates(cells["Updates"])),
                    cells["Media"],
                    cells["Date"],
                    cells["Installed By"],
                    cells.get("Case", ""),
                    started,
                ),
            )
        report.finished = now()
        if dry_run:
            db.rollback()
            return report
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (
                LOADER,
                started,
                report.finished,
                json.dumps({"read": report.read, "new": report.new}),
            ),
        )
        db.commit()
    return report


def rows(folder: Path, site: str | None) -> list[dict[str, Any]]:
    """Return the installs newest first, for one site when a site is named."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT date, site, system, release, updates, media, installed_by, case_name, site_key"
            " FROM install ORDER BY date DESC, id DESC"
        ).fetchall()
    return [
        dict(zip(COLUMNS, row[:8], strict=True))
        for row in found
        if site is None or row[8] == sheet.key(site)
    ]
