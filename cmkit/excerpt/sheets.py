"""Load the file to component map and the interfaces."""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.record import store

MAP_COLUMNS = ["Pattern", "Component"]
MAP_OPTIONAL = ("Repository",)
INTERFACE_COLUMNS = ["Interface", "Side A", "Side B"]


@dataclass
class Loaded:
    """What one load of a sheet that replaces its table read and kept."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: int = 0
    kept: int = 0
    skipped: list[tuple[int, str]] = field(default_factory=list)
    written: bool = False

    def flagged(self) -> bool:
        """Return whether a row was skipped."""
        return bool(self.skipped)


def now() -> str:
    """Return the time as the store writes it."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def text(report: Loaded) -> str:
    """Render the load report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    if report.skipped:
        lines.append(sheet.WOULD if report.dry_run else sheet.NOTHING)
    skipped = ", ".join(f"line {line} ({reason})" for line, reason in report.skipped) or "none"
    return "\n".join(
        [
            *lines,
            f"Read: {report.read}",
            *([f"Kept: {report.kept}"] if not report.skipped else []),
            f"Skipped: {skipped}",
        ]
    )


def _replace(
    loader: str,
    table: str,
    columns: list[str],
    path: Path,
    folder: Path,
    dry_run: bool,
    unique: bool,
    optional: tuple[str, ...] = (),
) -> Loaded:
    started = now()
    rows = sheet.read(path, columns, optional)
    report = Loaded(loader, started, started, dry_run, read=len(rows))
    seen: dict[str, tuple[int, str]] = {}
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(f"DELETE FROM {table}")
        for line, cells in rows:
            blank = next((c for c in columns if not cells[c]), None)
            first = cells[columns[0]]
            if blank:
                report.skipped.append((line, f"no {blank}"))
                continue
            if unique and sheet.key(first) in seen:
                at, spelled = seen[sheet.key(first)]
                report.skipped.append((line, f"{spelled} is on line {at} already"))
                continue
            seen[sheet.key(first)] = (line, first)
            report.kept += 1
            values: list[object] = [cells[c] for c in columns]
            values += [cells.get(c, "") for c in optional]
            if not unique:
                values = [report.kept, *values]
            db.execute(f"INSERT INTO {table} VALUES ({','.join('?' * len(values))})", values)
        report.finished = now()
        if not rows:
            report.skipped.append((1, "the sheet has no rows"))
        if dry_run or report.skipped:
            db.rollback()
            return report
        report.written = True
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (
                loader,
                started,
                report.finished,
                json.dumps({"read": report.read, "kept": report.kept}),
            ),
        )
        db.commit()
    return report


def load_map(settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool) -> Loaded:
    """Make the component map equal to the sheet's valid rows, in the sheet's order.

    Outcomes: each line kept with its repository, blank where the sheet has no Repository
    column or the cell is empty; a store made by an earlier kit gains the column first.
    """
    store.create(folder)
    return _replace("map", "component_map", MAP_COLUMNS, path, folder, dry_run, False, MAP_OPTIONAL)


def load_interfaces(
    settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool
) -> Loaded:
    """Make the interfaces equal to the sheet's valid rows, each interface once."""
    return _replace(
        "interfaces", "interface", INTERFACE_COLUMNS, path, folder, dry_run, unique=True
    )
