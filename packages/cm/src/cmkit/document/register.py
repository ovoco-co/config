"""Register the CMDB's approved document revisions with a checksum, and check the files."""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.checksum import of as checksum_of
from cmkit.database import cmdb, records
from cmkit.database.document_checksums import DocumentChecksum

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


@dataclass(frozen=True)
class Revision:
    """An approved revision the CMDB keeps, with its checksum where it is registered."""

    key: str
    document: str
    title: str
    revision: str
    approved_on: str
    approved_by: str
    file: str
    sha256: str | None = None


def revisions(settings: settings_module.Settings) -> list[Revision]:
    """Return the CMDB's approved revisions by document and day, each with its checksum.

    Outcomes: a row with a blank column, or an approval day that is no day, is left out; a file
    named relative to nothing is taken from the workspace folder; a revision keeps the checksum
    registered for it, or none.
    """
    registered = {
        (c.document_key, c.revision): c.sha256
        for c in records.current().document_checksums.listed()
    }
    found = []
    for cells in records.current().cmdb.sheet(cmdb.REVISIONS):
        if any(not cells[c] for c in COLUMNS) or sheet.bad_day(cells["Approved On"]):
            continue
        file = Path(cells["File"])
        file = file if file.is_absolute() else settings.folder / file
        key = sheet.key(cells["Document"])
        found.append(
            Revision(
                key,
                cells["Document"],
                cells["Title"],
                cells["Revision"],
                cells["Approved On"],
                cells["Approved By"],
                str(file),
                registered.get((key, cells["Revision"])),
            )
        )
    return sorted(found, key=lambda r: (r.key, r.approved_on, r.revision))


def registered(settings: settings_module.Settings) -> list[Revision]:
    """Return the CMDB's approved revisions that are registered, by document and day."""
    return [r for r in revisions(settings) if r.sha256 is not None]


def registration(
    settings: settings_module.Settings, key: str, revision: str
) -> tuple[str, str, str, str] | None:
    """Return a registered revision's approval, its file as registered, and its checksum.

    Outcomes: the approval day and approver, the file, and the checksum; None where the CMDB
    approves no such revision, or it isn't registered.
    """
    places = {
        (c.document_key, c.revision): (str(c.file), c.sha256)
        for c in records.current().document_checksums.listed()
    }
    for found in registered(settings):
        if (found.key, found.revision) == (key, revision):
            file, sha = places[(key, revision)]
            return found.approved_on, found.approved_by, file, sha
    return None


def load(settings: settings_module.Settings, dry_run: bool) -> Report:
    """Register each of the CMDB's approved revisions once, with the checksum of its file.

    Outcomes per revision: new; already registered; changed, when the file differs from the
    one registered, whose checksum stays; moved, when the same file is at another place, which
    the registration takes; skipped, naming the revision, when its file is not there.
    """
    started = now()
    held = {(c.document_key, c.revision): c for c in records.current().document_checksums.listed()}
    found = revisions(settings)
    report = Report(LOADER, started, started, dry_run, read=len(found))
    session = records.current()
    for at, revision in enumerate(found, start=1):
        file = Path(revision.file)
        if not file.is_file():
            report.skipped.append((at, f"{revision.document} {revision.revision}: no file {file}"))
            continue
        sha = checksum(file)
        had = held.get((revision.key, revision.revision))
        if had is None:
            report.new += 1
            if not dry_run:
                session.document_checksums.put(
                    DocumentChecksum(
                        revision.key, revision.revision, sha, revision.document, str(file), started
                    )
                )
            continue
        report.already += 1
        if had.sha256 != sha:
            report.changed.append(f"{revision.document} {revision.revision} (file)")
        elif had.file != str(file):
            report.moved.append(f"{revision.document} {revision.revision}")
            had.file = str(file)
            if not dry_run:
                session.document_checksums.put(had)
    report.changed.sort()
    report.moved.sort()
    report.finished = now()
    if not dry_run:
        session.commit()
    return report


def verify() -> list[dict[str, Any]]:
    """Return each registered revision with its file's state: intact, altered, or missing."""
    rows = []
    for c in records.current().document_checksums.listed():
        path = Path(str(c.file))
        if not path.is_file():
            result = "missing"
        else:
            result = "intact" if checksum(path) == c.sha256 else "altered"
        values = (c.document, c.revision, c.file, result)
        rows.append(dict(zip(VERIFY_COLUMNS, values, strict=True)))
    return rows


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a file is altered or missing."""
    return any(r["Result"] != "intact" for r in rows)
