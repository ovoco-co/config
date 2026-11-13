"""Load the sheet of what each site system should run."""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.record import store

LOADER = "expected"
COLUMNS = ["Site", "System", "Release", "Updates"]


@dataclass
class Report:
    """What one load of the sheet read and changed."""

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

    def flagged(self) -> bool:
        """Return whether a row was skipped."""
        return bool(self.skipped)


def now() -> str:
    """Return the time as the store writes it."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def names(items: list[str]) -> str:
    """Return a list for a report line, or none."""
    return ", ".join(items) or "none"


def skips(items: list[tuple[int, str]]) -> str:
    """Return the skipped rows for a report line, or none."""
    return ", ".join(f"line {line} ({reason})" for line, reason in items) or "none"


def text(report: Report) -> str:
    """Render the report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    if report.skipped:
        lines.append(sheet.WOULD if report.dry_run else sheet.NOTHING)
    lines.append(f"Read: {report.read}")
    if not report.skipped:
        lines += [
            f"Added: {names(report.added)}",
            f"Changed: {names(report.changed)}",
            f"Removed: {names(report.removed)}",
            f"Unchanged: {report.unchanged}",
        ]
    lines += [
        f"Skipped: {skips(report.skipped)}",
    ]
    return "\n".join(lines)


def load(
    settings: settings_module.Settings,
    path: Path,
    folder: Path,
    dry_run: bool,
    keep: Callable[[Report], None] | None = None,
) -> Report:
    """Make the site_expected rows equal to the sheet's valid rows.

    Outcomes per row: added, changed, unchanged, or skipped with a reason; a stored site system
    the sheet lacks is removed. A load that writes the store calls keep with its report first,
    and writes nothing where keep raises.
    """
    started = now()
    rows = sheet.read(path, COLUMNS)
    report = Report(LOADER, started, started, dry_run, read=len(rows))
    seen: dict[tuple[str, str], int] = {}
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        stored = {
            (site_key, system_key): (site, system, release, updates)
            for site_key, system_key, site, system, release, updates in db.execute(
                "SELECT site_key, system_key, site, system, release, updates FROM site_expected"
            )
        }
        for line, cells in rows:
            blank = next((c for c in ("Site", "System", "Release") if not cells[c]), None)
            if blank:
                report.skipped.append((line, f"no {blank}"))
                continue
            at = (sheet.key(cells["Site"]), sheet.key(cells["System"]))
            label = f"{cells['Site']} / {cells['System']}"
            if at in seen:
                first = stored.get(at, (cells["Site"], cells["System"]))
                label = f"{first[0]} / {first[1]}"
                report.skipped.append((line, f"{label} is on line {seen[at]} already"))
                continue
            seen[at] = line
            updates = ";".join(sheet.updates(cells["Updates"]))
            if at not in stored:
                report.added.append(label)
                db.execute(
                    "INSERT INTO site_expected VALUES (?,?,?,?,?,?,?)",
                    (*at, cells["Site"], cells["System"], cells["Release"], updates, started),
                )
                stored[at] = (cells["Site"], cells["System"], cells["Release"], updates)
                continue
            site, system, release, had = stored[at]
            if release == cells["Release"] and set(had.split(";")) == set(updates.split(";")):
                report.unchanged += 1
                continue
            report.changed.append(f"{site} / {system}")
            db.execute(
                "UPDATE site_expected SET release = ?, updates = ?, loaded_at = ?"
                " WHERE site_key = ? AND system_key = ?",
                (cells["Release"], updates, started, *at),
            )
        for at, (site, system, _, _) in stored.items():
            if at not in seen:
                report.removed.append(f"{site} / {system}")
                db.execute("DELETE FROM site_expected WHERE site_key = ? AND system_key = ?", at)
        for items in (report.added, report.changed, report.removed):
            items.sort()
        report.finished = now()
        if not rows:
            report.skipped.append((1, "the sheet has no rows"))
        if dry_run or report.skipped:
            db.rollback()
            return report
        report.written = True
        counts = {"read": report.read, "added": len(report.added), "changed": len(report.changed)}
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (LOADER, started, report.finished, json.dumps(counts)),
        )
        if keep is not None:
            try:
                keep(report)
            except BaseException:
                db.rollback()
                raise
        db.commit()
    return report
