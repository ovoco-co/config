"""Load the install reports and list the installs."""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.database import records
from cmkit.install.expected import now, skips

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
    session = records.current()
    facts = session.facts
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
        where = dict(zip(("site_key", "system_key", "date", "release"), at, strict=True))
        held = facts.rows("install", where)
        found = (
            (
                held[0]["updates"],
                held[0]["media"],
                held[0]["installed_by"],
                held[0]["case_name"],
            )
            if held
            else None
        )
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
            if not dry_run:
                names = ("updates", "media", "installed_by", "case_name")
                facts.update(
                    "install",
                    where,
                    {**dict(zip(names, rest, strict=True)), "loaded_at": started},
                )
            continue
        report.new += 1
        if not dry_run:
            facts.add(
                "install",
                [
                    {
                        "site_key": at[0],
                        "system_key": at[1],
                        "site": cells["Site"],
                        "system": cells["System"],
                        "release": cells["Release"],
                        "updates": ";".join(sheet.updates(cells["Updates"])),
                        "media": cells["Media"],
                        "date": cells["Date"],
                        "installed_by": cells["Installed By"],
                        "case_name": cells.get("Case", ""),
                        "loaded_at": started,
                    }
                ],
            )
    report.finished = now()
    if dry_run:
        return report
    session.load_runs.record(
        LOADER, started, report.finished, {"read": report.read, "new": report.new}
    )
    session.commit()
    return report


def rows(folder: Path, site: str | None) -> list[dict[str, Any]]:
    """Return the installs newest first, for one site when a site is named."""
    names = (
        "date",
        "site",
        "system",
        "release",
        "updates",
        "media",
        "installed_by",
        "case_name",
        "site_key",
    )
    found = [
        tuple(r[n] for n in names)
        for r in sorted(
            records.current().facts.rows("install"),
            key=lambda r: (str(r["date"]), int(r["id"])),
            reverse=True,
        )
    ]
    return [
        dict(zip(COLUMNS, row[:8], strict=True))
        for row in found
        if site is None or row[8] == sheet.key(site)
    ]
