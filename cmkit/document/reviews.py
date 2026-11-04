"""Load the reviews of document revisions."""

from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.document.register import Report, finish, now
from cmkit.record import store

LOADER = "reviews"
COLUMNS = ["Document", "Revision", "Reviewer", "Reviewed On", "Comments", "Open"]


def _count(name: str, cell: str) -> tuple[int, str | None]:
    if sheet.whole(cell):
        return int(cell), None
    return 0, f"{name} {cell} is not a whole number"


def _fault(cells: dict[str, str]) -> str | None:
    blank = next((c for c in COLUMNS if not cells[c]), None)
    if blank:
        return f"no {blank}"
    comments, bad_comments = _count("Comments", cells["Comments"])
    still, bad_open = _count("Open", cells["Open"])
    fault = bad_comments or bad_open or sheet.bad_day(cells["Reviewed On"])
    if not fault and still > comments:
        return "more open than comments"
    return fault


def load(settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool) -> Report:
    """Write each review in the sheet once, keyed by document, revision, reviewer, and day."""
    started = now()
    rows = sheet.read(path, COLUMNS)
    report = Report(LOADER, started, started, dry_run, read=len(rows))
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        for line, cells in rows:
            fault = _fault(cells)
            if fault:
                report.skipped.append((line, fault))
                continue
            at = (
                sheet.key(cells["Document"]),
                cells["Revision"],
                cells["Reviewer"],
                cells["Reviewed On"],
            )
            had = db.execute(
                "SELECT comments, open FROM document_review WHERE document_key = ?"
                " AND revision = ? AND reviewer = ? AND reviewed_on = ?",
                at,
            ).fetchone()
            counts = (int(cells["Comments"]), int(cells["Open"]))
            if had and tuple(had) == counts:
                report.already += 1
                continue
            if had:
                report.corrected.append(" ".join((cells["Document"], *at[1:])))
                db.execute(
                    "UPDATE document_review SET comments = ?, open = ?, loaded_at = ?"
                    " WHERE document_key = ? AND revision = ? AND reviewer = ?"
                    " AND reviewed_on = ?",
                    (*counts, started, *at),
                )
                continue
            report.new += 1
            db.execute(
                "INSERT INTO document_review (document_key, document, revision, reviewer,"
                " reviewed_on, comments, open, loaded_at) VALUES (?,?,?,?,?,?,?,?)",
                (
                    at[0],
                    cells["Document"],
                    *at[1:],
                    int(cells["Comments"]),
                    int(cells["Open"]),
                    started,
                ),
            )
        return finish(db, report, {"read": report.read, "new": report.new})
