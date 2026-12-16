"""The approvals of changes, transfers, revisions, findings, and commits, newest first."""

import sqlite3
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.change import approval, listing, rule
from cmkit.database import acceptances, records
from cmkit.database.release_decisions import BASELINE_CONFIRMED
from cmkit.store import store

COLUMNS = ["Kind", "Item", "Approved by", "Approved at"]


def _work_items(db: Any, settings: settings_module.Settings) -> list[tuple[str, str, str, str]]:
    items, titles, _ = listing.facts(db)
    standing = approval.standing(db, settings.approved_state, settings.withdrawn_states)
    found = []
    for item_id in sorted(items):
        kind, _, _ = items[item_id]
        if item_id not in standing:
            continue
        by, at, _ = standing[item_id]
        label = f"{item_id} {titles.get(item_id, '')}"
        if settings.service_change_type and kind == settings.service_change_type:
            found.append(("service change", label, by or "", at or ""))
        elif rule.walk(item_id, items, settings.change_types) == item_id:
            found.append(("change", label, by or "", at or ""))
    return found


def _others(db: Any) -> list[tuple[str, str, str, str]]:
    sources = (
        (
            "document revision",
            "SELECT document || ' ' || revision, approved_by, approved_on FROM document_revision",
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


def _acceptances(settings: settings_module.Settings) -> list[tuple[str, str, str, str]]:
    """Return each acceptance in effect on each repository's integration branch."""
    found = []
    for repository, branch in settings.repositories():
        for held in records.current().acceptances.on_branch(repository, branch):
            if held.disposition not in acceptances.IN_EFFECT or held.withdrawn_at:
                continue
            covers = (
                f"until {held.until}"
                if held.effectivity == "period"
                else f"{len(held.commits)} commits"
            )
            item = f"{branch} {held.acceptance_id}, {covers}"
            found.append(
                ("acceptance", item, str(held.decided_by or ""), str(held.decided_at or ""))
            )
    return found


def _confirmations(settings: settings_module.Settings) -> list[tuple[str, str, str, str]]:
    """Return each release baseline confirmed in each repository."""
    return [
        ("baseline confirmed", d.tag, str(d.decided_by or ""), str(d.decided_at or ""))
        for repository, _ in settings.repositories()
        for d in records.current().release_decisions.in_repository(repository)
        if d.kind == BASELINE_CONFIRMED
    ]


def _transfers() -> list[tuple[str, str, str, str]]:
    """Return each transfer a data transfer agent approved."""
    return [
        ("transfer", t.reference, str(t.agent or ""), str(t.approved_at or ""))
        for t in records.current().transfers.listed()
        if t.approved_at
    ]


def _findings(settings: settings_module.Settings) -> list[tuple[str, str, str, str]]:
    """Return each accepted finding of each repository's releases."""
    return [
        (
            "finding accepted",
            f"{f.tag} {f.finding if '/' in f.finding else f.finding[:8]}",
            str(f.accepted_by),
            str(f.accepted_at or ""),
        )
        for repository, _ in settings.repositories()
        for f in records.current().findings.in_repository(repository)
        if f.accepted_by
    ]


def rows(
    settings: settings_module.Settings, folder: Path, kind: str | None
) -> list[dict[str, Any]]:
    """Return each approval the records have, newest first, of one kind when a kind is named."""
    with store.connect(folder) as db:
        found = [
            *_work_items(db, settings),
            *_others(db),
            *_acceptances(settings),
            *_findings(settings),
            *_confirmations(settings),
            *_transfers(),
        ]
    found.sort(key=lambda row: (row[3], row[1]), reverse=True)
    return [dict(zip(COLUMNS, row, strict=True)) for row in found if kind is None or row[0] == kind]
