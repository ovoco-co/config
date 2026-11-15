"""The approvals of changes, transfers, revisions, findings, and commits, newest first."""

import sqlite3
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.change import approval, listing, rule
from cmkit.record import store

COLUMNS = ["Kind", "Item", "Approved by", "Approved at"]
KINDS = (
    "change",
    "service change",
    "transfer",
    "document revision",
    "finding accepted",
    "commit accepted",
    "acceptance",
    "baseline confirmed",
)


def _work_items(db: Any, settings: settings_module.Settings) -> list[tuple[str, str, str, str]]:
    items, titles, _ = listing.facts(db)
    standing = approval.standing(db, settings.approved_state, settings.withdrawn_states)
    found = []
    for item_id in sorted(items):
        kind, _, _ = items[item_id]
        if item_id not in standing:
            continue
        by, at = standing[item_id]
        label = f"{item_id} {titles.get(item_id, '')}"
        if settings.service_change_type and kind == settings.service_change_type:
            found.append(("service change", label, by or "", at or ""))
        elif rule.walk(item_id, items, settings.change_types) == item_id:
            found.append(("change", label, by or "", at or ""))
    return found


def _others(db: Any) -> list[tuple[str, str, str, str]]:
    sources = (
        (
            "transfer",
            "SELECT reference, agent, approved_at FROM transfer WHERE approved_at IS NOT NULL",
        ),
        (
            "document revision",
            "SELECT document || ' ' || revision, approved_by, approved_on FROM document_revision",
        ),
        (
            "finding accepted",
            "SELECT tag || ' ' || CASE WHEN instr(commit_id, '/') THEN commit_id"
            " ELSE substr(commit_id, 1, 8) END, accepted_by, accepted_at FROM finding"
            " WHERE accepted_by IS NOT NULL",
        ),
        (
            "baseline confirmed",
            "SELECT tag, decided_by, decided_at FROM release_decision"
            " WHERE kind = 'baseline confirmed'",
        ),
        (
            "commit accepted",
            "SELECT branch || ' ' || substr(commit_id, 1, 8), accepted_by, accepted_at"
            " FROM commit_acceptance WHERE COALESCE(acceptance_id, '') = ''"
            " AND withdrawn_at IS NULL",
        ),
        (
            "acceptance",
            "SELECT a.branch || ' ' || a.acceptance_id || ', ' || CASE a.effectivity"
            " WHEN 'period' THEN 'until ' || a.until ELSE (SELECT COUNT(*) FROM commit_acceptance c"
            " WHERE c.repository = a.repository AND c.branch = a.branch"
            " AND c.acceptance_id = a.acceptance_id) || ' commits' END,"
            " a.decided_by, a.decided_at FROM acceptance a"
            " WHERE a.disposition IN ('approved', 'closed') AND a.withdrawn_at IS NULL",
        ),
    )
    found = []
    for kind, query in sources:
        try:
            found += [
                (kind, str(item), str(by or ""), str(at or ""))
                for item, by, at in db.execute(query)
            ]
        except sqlite3.OperationalError:
            continue
    return found


def rows(
    settings: settings_module.Settings, folder: Path, kind: str | None
) -> list[dict[str, Any]]:
    """Return each approval the store has, newest first, of one kind when a kind is named."""
    with store.connect(folder) as db:
        found = [*_work_items(db, settings), *_others(db)]
    found.sort(key=lambda row: (row[3], row[1]), reverse=True)
    return [dict(zip(COLUMNS, row, strict=True)) for row in found if kind is None or row[0] == kind]
