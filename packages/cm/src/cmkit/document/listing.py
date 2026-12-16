"""List the registered revisions with the state of their reviews."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.database import records
from cmkit.document import register

COLUMNS = [
    "Document",
    "Title",
    "Revision",
    "Approved on",
    "Approved by",
    "Reviewers",
    "Open comments",
    "Review state",
]
REVIEWED = "reviewed"


def state(reviews: list[tuple[str, str, int]]) -> tuple[int, int, str]:
    """Return the count of reviewers, the comments still open, and the review state.

    Outcomes: no review; open comments, when a reviewer's latest review has one open;
    reviewed otherwise. Each review is its reviewer, its day, and its open count.
    """
    latest: dict[str, tuple[str, int]] = {}
    for reviewer, day, still in reviews:
        if reviewer not in latest or day >= latest[reviewer][0]:
            latest[reviewer] = (day, still)
    still_open = sum(count for _, count in latest.values())
    if not reviews:
        return 0, 0, "no review"
    return len(latest), still_open, "open comments" if still_open else REVIEWED


def rows(settings: settings_module.Settings, folder: Path, latest: bool) -> list[dict[str, Any]]:
    """Return one row per registered revision, or per document's latest when latest is set."""
    revisions = [
        (r.key, r.document, r.title, r.revision, r.approved_on, r.approved_by)
        for r in register.registered(settings)
    ]
    reviews: dict[tuple[str, str], list[tuple[str, str, int]]] = {}
    held = sorted(
        records.current().facts.rows("document_review"),
        key=lambda r: (str(r["reviewed_on"]), int(r["id"])),
    )
    for key, revision, reviewer, day, still in (
        (r["document_key"], r["revision"], r["reviewer"], r["reviewed_on"], r["open"]) for r in held
    ):
        reviews.setdefault((key, revision), []).append((reviewer, day, int(still)))
    if latest:
        last = {row[0]: row for row in revisions}
        revisions = list(last.values())
    result = []
    for key, document, title, revision, approved_on, approved_by in revisions:
        count, still_open, found = state(reviews.get((key, revision), []))
        values = (document, title, revision, approved_on, approved_by, count, still_open, found)
        result.append(dict(zip(COLUMNS, values, strict=True)))
    return result


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a revision has no review or a comment still open."""
    return any(r["Review state"] != REVIEWED for r in rows)
