"""The unit test audit: each completed pull request with its review and its ATC result."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.api import Report, moment
from cmkit.atc import atc
from cmkit.change import listing, rule
from cmkit.change import review as reviews
from cmkit.database import records
from cmkit.database.code import same
from cmkit.store import store

LOAD = "code"
COLUMNS = [
    "Pull request",
    "Title",
    "Change",
    "Completed by",
    "Approvals",
    "Approvers",
    "Finding",
]
NO_COMMIT = "no commit brought"
TEAM_LEAD = "team lead"
PROJECT_LEAD = "project lead"


def columns(settings: settings_module.Settings) -> list[str]:
    """Return the audit's columns: with the ATC column where the settings file has the section."""
    if not settings.atc_evidence_store:
        return COLUMNS
    return [*COLUMNS[:-1], "ATC", COLUMNS[-1]]


@dataclass(frozen=True)
class Readiness:
    """What the code load kept for a pull request's unit test audit."""

    team_lead: bool
    project_lead: bool
    late: bool
    open_items: int | None
    unit_test: int | None


def findings(
    bypassed: bool,
    changes: list[Any],
    review: str,
    atc_result: str | None = None,
    ready: Readiness | None = None,
) -> list[str]:
    """Return each thing a person should look at on a completed pull request, in a fixed order.

    Outcomes, each where it holds: policies bypassed; no change linked; more than one change,
    naming each; self-approved; no approval; and, given what the code load kept, team lead
    approval missing, project lead approval missing, approval before the last push,
    definition of done items open, and unit test evidence missing; then ATC gates failed, or no
    ATC run. None holding gives an empty list.
    """
    found = []
    if bypassed:
        found.append("policies bypassed")
    if not changes:
        found.append("no change linked")
    if len(changes) > 1:
        found.append("more than one change: " + ", ".join(str(c) for c in changes))
    if review == reviews.SELF_APPROVED:
        found.append("self-approved")
    if review == reviews.NO_APPROVAL:
        found.append("no approval")
    if ready is not None:
        if not ready.team_lead:
            found.append("team lead approval missing")
        if not ready.project_lead:
            found.append("project lead approval missing")
        if ready.late:
            found.append("approval before the last push")
        if (ready.open_items or 0) > 0:
            found.append("definition of done items open")
        if ready.unit_test != 1:
            found.append("unit test evidence missing")
    if atc_result == "failed":
        found.append("ATC gates failed")
    if atc_result == "none":
        found.append("no ATC run")
    return found


def group_named(group: str, name: str) -> bool:
    """Say whether the server's group is the one the settings file names.

    Outcomes: the group's whole name, or the part after its backslash, is the name, ignoring
    capitals; otherwise it is another group.
    """
    found, wanted = group.casefold(), name.casefold()
    return found == wanted or found.endswith("\\" + wanted)


def roles_of(voted_for: str | None, settings: settings_module.Settings) -> list[str]:
    """Return the roles a vote counted for, by the groups the settings file names.

    Outcomes: a group named as the setting, or ending in a backslash and the setting, ignoring
    capitals, gives its role; a vote that counted for neither gives none.
    """
    groups = [g.strip() for g in (voted_for or "").split(";") if g.strip()]

    def matches(name: str) -> bool:
        return any(group_named(g, name) for g in groups)

    roles = []
    if matches(settings.team_lead_group):
        roles.append(TEAM_LEAD)
    if matches(settings.project_lead_group):
        roles.append(PROJECT_LEAD)
    return roles


def _instant(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def rows(settings: settings_module.Settings, folder: Path) -> Report:
    """Return one row per completed pull request into the integration branch, newest first."""
    settings.require_repository()
    with store.connect(folder) as db:
        as_of = moment.of(db, LOAD)
        items, _, _ = listing.facts()
        prs, brought = listing.pull_requests(settings=settings)
        votes: dict[int, list[tuple[str, int]]] = {}
        approvers: dict[int, list[tuple[str, list[str], str | None]]] = {}
        code = records.current().code
        for pr_id, reviewer, vote, voted_at, voted_for in sorted(
            (v.pull_request_id, v.reviewer, v.vote, v.voted_at, v.voted_for) for v in code.votes()
        ):
            votes.setdefault(int(pr_id), []).append((reviewer or "", int(vote or 0)))
            if int(vote or 0) >= 5:
                roles = roles_of(voted_for, settings)
                approvers.setdefault(int(pr_id), []).append((reviewer or "", roles, voted_at))
        ran = atc.of_pull_requests(db) if settings.atc_evidence_store else None
        into = [
            p
            for p in code.pull_requests()
            if p.target_branch == settings.integration_branch
            and (not p.repository or same(p.repository, settings.repository))
        ]
        completed = [
            (
                p.id,
                p.title,
                p.created_by,
                p.closed_by,
                p.bypass_policy,
                p.last_push_at,
                p.dod_open,
                p.dod_unit_test,
            )
            for p in sorted(
                (p for p in into if p.status == "completed"),
                key=lambda p: (p.closed_at or "", p.id),
                reverse=True,
            )
        ]
        open_or_dropped: dict[str, int] = {}
        for p in into:
            if p.status in ("active", "abandoned"):
                open_or_dropped[str(p.status)] = open_or_dropped.get(str(p.status), 0) + 1
    report = Report(as_of, LOAD)
    used = settings.runs_atc()
    if open_or_dropped:
        report.notes.append(
            f"Not completed: {open_or_dropped.get('active', 0)} active,"
            f" {open_or_dropped.get('abandoned', 0)} abandoned"
        )
    for pr_id, title, raised_by, closed_by, bypass, last_push, open_items, unit_test in completed:
        pr = prs[int(pr_id)]
        changes = rule.changes_of(pr, items, settings.change_types)
        change: Any = changes[0] if changes else ""
        approvals, _, review = reviews.result(raised_by or "", votes.get(pr.id, []))
        approved = approvers.get(pr.id, [])
        named = "; ".join(
            f"{name} ({', '.join(roles)})" if roles else name for name, roles, _ in approved
        )
        values = (pr.id, title or "", change, closed_by or "", approvals, named)
        row = dict(zip(COLUMNS[:-1], values, strict=True))
        ran_as = ran.get(pr.id, "none") if ran is not None else None
        if ran_as is not None:
            row["ATC"] = ran_as if used else "none"
        ready = None
        if last_push:
            leads = [
                (roles, at) for name, roles, at in approved if name != (raised_by or "") and roles
            ]
            ready = Readiness(
                team_lead=any(TEAM_LEAD in roles for roles, _ in leads),
                project_lead=any(PROJECT_LEAD in roles for roles, _ in leads),
                late=any(at and _instant(at) < _instant(last_push) for _, at in leads),
                open_items=open_items,
                unit_test=unit_test,
            )
        if not pr.merge_commit and not brought.get(pr.id):
            row["Finding"] = NO_COMMIT
        else:
            row["Finding"] = "; ".join(
                findings(bool(bypass), changes, review, ran_as if used else None, ready)
            )
        report.rows.append(row)
    return report


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a pull request has a finding."""
    return any(r["Finding"] for r in rows)
