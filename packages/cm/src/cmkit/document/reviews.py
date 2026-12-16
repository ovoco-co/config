"""Load the reviews of document revisions."""

from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.database import records
from cmkit.document.register import Report, finish, now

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
    facts = records.current().facts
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
        where = dict(zip(("document_key", "revision", "reviewer", "reviewed_on"), at, strict=True))
        held = facts.rows("document_review", where)
        had = (int(held[0]["comments"]), int(held[0]["open"])) if held else None
        counts = (int(cells["Comments"]), int(cells["Open"]))
        if had and had == counts:
            report.already += 1
            continue
        if had:
            report.corrected.append(" ".join((cells["Document"], *at[1:])))
            if not dry_run:
                facts.update(
                    "document_review",
                    where,
                    {"comments": counts[0], "open": counts[1], "loaded_at": started},
                )
            continue
        report.new += 1
        if not dry_run:
            facts.add(
                "document_review",
                [
                    {
                        **where,
                        "document": cells["Document"],
                        "comments": counts[0],
                        "open": counts[1],
                        "loaded_at": started,
                    }
                ],
            )
    return finish(report, {"read": report.read, "new": report.new})
