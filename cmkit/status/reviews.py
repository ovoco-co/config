"""The peer review report: each completed pull request with its votes."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.api import Report, moment
from cmkit.change import listing, rule
from cmkit.change.review import REVIEWED, result
from cmkit.store import store

LOAD = "code"
COLUMNS = [
    "Pull request",
    "Title",
    "Change",
    "Opened by",
    "Completed by",
    "Completed at",
    "Approvals",
    "Rejections",
    "Override",
    "Review",
]


def rows(settings: settings_module.Settings, folder: Path) -> Report:
    """Return one row per completed pull request into the integration branch, newest first."""
    settings.require_repository()
    with store.connect(folder) as db:
        as_of = moment.of(db, LOAD)
        items, _, _ = listing.facts(db)
        prs, _ = listing.pull_requests(db, settings=settings)
        votes: dict[int, list[tuple[str, int]]] = {}
        for pr_id, reviewer, vote in db.execute(
            "SELECT pull_request_id, reviewer, vote FROM pull_request_vote"
        ):
            votes.setdefault(int(pr_id), []).append((reviewer or "", int(vote or 0)))
        completed = db.execute(
            "SELECT id, title, created_by, closed_by, closed_at, bypass_policy FROM pull_request"
            " WHERE status = 'completed' AND target_branch = ?"
            " AND (repository IS NULL OR repository = ? COLLATE NOCASE)"
            " ORDER BY closed_at DESC, id DESC",
            (settings.integration_branch, settings.repository),
        ).fetchall()
    report = Report(as_of, LOAD)
    for pr_id, title, raised_by, closed_by, closed_at, bypass in completed:
        changes = (
            rule.changes_of(prs[int(pr_id)], items, settings.change_types)
            if int(pr_id) in prs
            else []
        )
        approvals, rejections, review = result(raised_by or "", votes.get(int(pr_id), []))
        report.rows.append(
            {
                "Pull request": int(pr_id),
                "Title": title or "",
                "Change": changes[0] if changes else "",
                "Opened by": raised_by or "",
                "Completed by": closed_by or "",
                "Completed at": closed_at or "",
                "Approvals": approvals,
                "Rejections": rejections,
                "Override": "yes" if bypass else "",
                "Review": review,
            }
        )
    return report


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a row is other than reviewed."""
    return any(r["Review"] != REVIEWED for r in rows)
