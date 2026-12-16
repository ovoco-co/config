"""The peer review report: each completed pull request with its votes."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.api import Report, moment
from cmkit.change import listing, rule
from cmkit.change.review import REVIEWED, result
from cmkit.database import records
from cmkit.database.code import same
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
        items, _, _ = listing.facts()
        prs, _ = listing.pull_requests(settings=settings)
        votes: dict[int, list[tuple[str, int]]] = {}
        code = records.current().code
        for held in code.votes():
            votes.setdefault(held.pull_request_id, []).append(
                (held.reviewer or "", int(held.vote or 0))
            )
        completed = [
            (p.id, p.title, p.created_by, p.closed_by, p.closed_at, p.bypass_policy)
            for p in sorted(
                (
                    p
                    for p in code.pull_requests()
                    if p.status == "completed"
                    and p.target_branch == settings.integration_branch
                    and (not p.repository or same(p.repository, settings.repository))
                ),
                key=lambda p: (p.closed_at or "", p.id),
                reverse=True,
            )
        ]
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
