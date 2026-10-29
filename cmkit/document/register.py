"""Register approved document revisions with a checksum, and check the copies."""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.checksum import of as checksum_of
from cmkit.record import store

LOADER = "revisions"
COLUMNS = ["Document", "Title", "Revision", "Approved On", "Approved By", "File"]
VERIFY_COLUMNS = ["Document", "Revision", "File", "Result"]


@dataclass
class Report:
    """What one load of a sheet that is written once read and wrote."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: int = 0
    new: int = 0
    already: int = 0
    changed: list[str] = field(default_factory=list)
    moved: list[str] = field(default_factory=list)
    corrected: list[str] = field(default_factory=list)
    skipped: list[tuple[int, str]] = field(default_factory=list)

    def flagged(self) -> bool:
        """Return whether a row was skipped or a registered revision differs."""
        return bool(self.skipped or self.changed)


def now() -> str:
    """Return the time as the store writes it."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def text(report: Report, have: str = "Already registered", changed: bool = True) -> str:
    """Render the report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    skipped = ", ".join(f"line {line} ({reason})" for line, reason in report.skipped) or "none"
    lines += [f"Read: {report.read}", f"New: {report.new}", f"{have}: {report.already}"]
    if changed:
        lines.append(f"Changed: {', '.join(report.changed) or 'none'}")
        lines.append(f"Moved: {', '.join(report.moved) or 'none'}")
    else:
        lines.append(f"Corrected: {', '.join(report.corrected) or 'none'}")
    return "\n".join([*lines, f"Skipped: {skipped}"])


def checksum(path: Path) -> str:
    """Return the SHA-256 of the file's bytes."""
    return checksum_of(path)


def finish(db: Any, report: Report, counts: dict[str, int]) -> Report:
    """Record the load run and commit, or roll back a dry run."""
    report.finished = now()
    if report.dry_run:
        db.rollback()
        return report
    db.execute(
        "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
        (report.loader, report.started, report.finished, json.dumps(counts)),
    )
    db.commit()
    return report


def load(settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool) -> Report:
    """Write each revision in the sheet once with the checksum of its file.

    Outcomes per row: new; already registered; changed, when the file or the approval differs
    from the registered row, which stays; moved, when the same file is at another path, which
    the row takes; skipped with a reason.
    """
    started = now()
    rows = sheet.read(path, COLUMNS)
    report = Report(LOADER, started, started, dry_run, read=len(rows))
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        for line, cells in rows:
            blank = next((c for c in COLUMNS if not cells[c]), None)
            fault = f"no {blank}" if blank else sheet.bad_day(cells["Approved On"])
            file = Path(cells["File"])
            file = (file if file.is_absolute() else path.parent / file).resolve()
            if not fault and not file.is_file():
                fault = f"no file {file}"
            if fault:
                report.skipped.append((line, fault))
                continue
            at = (sheet.key(cells["Document"]), cells["Revision"])
            found = checksum(file)
            had = db.execute(
                "SELECT document, approved_on, approved_by, sha256, file FROM document_revision"
                " WHERE document_key = ? AND revision = ?",
                at,
            ).fetchone()
            if had is None:
                report.new += 1
                db.execute(
                    "INSERT INTO document_revision VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        at[0],
                        cells["Document"],
                        cells["Title"],
                        at[1],
                        cells["Approved On"],
                        cells["Approved By"],
                        str(file),
                        found,
                        started,
                    ),
                )
                continue
            report.already += 1
            if had[3] != found:
                report.changed.append(f"{had[0]} {at[1]} (file)")
            elif (had[1], had[2]) != (cells["Approved On"], cells["Approved By"]):
                report.changed.append(f"{had[0]} {at[1]} (approval)")
            elif had[4] != str(file):
                report.moved.append(f"{had[0]} {at[1]}")
                db.execute(
                    "UPDATE document_revision SET file = ? WHERE document_key = ? AND revision = ?",
                    (str(file), *at),
                )
        report.changed.sort()
        report.moved.sort()
        return finish(db, report, {"read": report.read, "new": report.new})


def verify(folder: Path) -> list[dict[str, Any]]:
    """Return each registered revision with its file's state: intact, altered, or missing."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT document, revision, file, sha256 FROM document_revision"
            " ORDER BY document_key, approved_on, revision"
        ).fetchall()
    rows = []
    for document, revision, file, sha256 in found:
        path = Path(file)
        if not path.is_file():
            result = "missing"
        else:
            result = "intact" if checksum(path) == sha256 else "altered"
        rows.append(dict(zip(VERIFY_COLUMNS, (document, revision, file, result), strict=True)))
    return rows


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a file is altered or missing."""
    return any(r["Result"] != "intact" for r in rows)
