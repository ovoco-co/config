"""The findings of a release audit: owner, due date, acceptance, and the decision (Governance)."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.api import moment
from cmkit.errors import Failure
from cmkit.release import audit, design
from cmkit.store import store

COLUMNS = ["Commit", "Status", "Change", "Owner", "Due", "Disposition", "Accepted by", "Reason"]
STOPPING = ("open", "overdue")


class Refused(Failure):
    """The governance command cannot go on; the message says why."""


@dataclass
class Report:
    """A release's findings and whether the release may ship."""

    tag: str
    since: str | None
    as_of: str
    rows: list[dict[str, Any]] = field(default_factory=list)

    @property
    def may_ship(self) -> bool:
        """Return whether no finding is open or overdue."""
        return not any(r["Disposition"] in STOPPING for r in self.rows)


def disposition(flagged: bool, accepted_by: str, due: str, today: str) -> str:
    """Return a finding's disposition on a day.

    Outcomes: resolved, when the audit does not flag the commit; accepted, when a person
    accepted it; overdue, when it is open and its due day is past; open otherwise.
    """
    if not flagged:
        return "resolved"
    if accepted_by:
        return "accepted"
    return "overdue" if due and due < today else "open"


def _flagged(report: audit.Report) -> dict[str, dict[str, Any]]:
    return {str(r["Commit"]): r for r in report.rows if r["Status"] not in audit.PASSING}


def _short(key: str) -> str:
    """Return a commit as the audit prints it, and a design finding's id whole."""
    return key if "/" in key else key[:8]


def _recorded(db: Any, tag: str) -> dict[str, tuple[str, str, str, str]]:
    return {
        _short(str(commit)): (owner or "", due or "", accepted_by or "", reason or "")
        for commit, owner, due, accepted_by, reason in db.execute(
            "SELECT commit_id, owner, due, accepted_by, reason FROM finding WHERE tag = ?", (tag,)
        )
    }


def rows(settings: settings_module.Settings, folder: Path, tag: str, since: str | None) -> Report:
    """Return each flagged commit, kept design finding, and recorded finding, with its state."""
    audited = audit.rows(settings, folder, tag, since)
    flagged = _flagged(audited)
    statuses = {str(r["Commit"]): r for r in audited.rows}
    found_at = design.found_at_of(folder, tag)
    for kept in design.findings_of(folder, tag):
        day = found_at.get(kept.id, "")[:10]
        flagged[kept.id] = {"Status": f"{kept.detail}, found {day}", "Change": kept.change}
        statuses[kept.id] = flagged[kept.id]
    with store.connect(folder) as db:
        recorded = _recorded(db, tag)
    report = Report(tag, audited.since, audited.as_of)
    for commit in [*flagged, *(c for c in recorded if c not in flagged)]:
        owner, due, accepted_by, reason = recorded.get(commit, ("", "", "", ""))
        if commit not in flagged and not owner and not accepted_by:
            continue
        seen = statuses.get(commit, {})
        found = disposition(commit in flagged, accepted_by, due, moment.day(audited.as_of))
        values = (
            commit,
            seen.get("Status", ""),
            seen.get("Change", ""),
            owner,
            due,
            found,
            accepted_by,
            reason,
        )
        report.rows.append(dict(zip(COLUMNS, values, strict=True)))
    return report


def _finding(
    settings: settings_module.Settings, folder: Path, tag: str, since: str | None, commit: str
) -> str:
    """Return the commit as the audit prints it, or a design finding's id; Refused for neither."""
    flagged = _flagged(audit.rows(settings, folder, tag, since))
    if len(commit) == 8 and commit in flagged:
        return commit
    if commit in {found.id for found in design.findings_of(folder, tag)}:
        return commit
    with store.connect(folder) as db:
        full = [
            str(row[0])
            for row in db.execute(
                "SELECT commit_id FROM tag_commit WHERE tag = ? AND commit_id LIKE ?",
                (tag, commit + "%"),
            )
        ]
    if len(commit) >= 8 and len(full) == 1 and full[0][:8] in flagged:
        return full[0][:8]
    what = commit if "/" in commit else f"Commit {commit}"
    raise Refused(f"{what} is not a finding of the audit of {tag}")


def _write(folder: Path, tag: str, commit: str, changes: Mapping[str, str | None], at: str) -> None:
    with store.connect(folder) as db:
        db.execute(
            "INSERT OR IGNORE INTO finding (tag, commit_id, updated_at) VALUES (?,?,?)",
            (tag, commit, at),
        )
        sets = ", ".join(f"{name} = ?" for name in changes)
        db.execute(
            f"UPDATE finding SET {sets}, updated_at = ? WHERE tag = ? AND commit_id = ?",
            (*changes.values(), at, tag, commit),
        )


def assign(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    since: str | None,
    commit: str,
    owner: str,
    due: str,
    at: str,
    dry_run: bool,
) -> str:
    """Record a finding's owner and due date, and return the commit as the audit prints it."""
    fault = sheet.bad_day(due)
    if fault:
        raise Refused(fault)
    short = _finding(settings, folder, tag, since, commit)
    if not dry_run:
        _write(
            folder,
            tag,
            short,
            {"owner": owner, "due": due, "assigned_account": account.signed_in()},
            at,
        )
    return short


def accept(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    since: str | None,
    commit: str,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
) -> str:
    """Record that a person accepted a finding, with the reason."""
    short = _finding(settings, folder, tag, since, commit)
    if not dry_run:
        accepted = {
            "accepted_by": by,
            "accepted_at": at,
            "reason": reason,
            "accepted_account": account.signed_in(),
        }
        _write(folder, tag, short, accepted, at)
    return short


def withdraw(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    since: str | None,
    commit: str,
    at: str,
    dry_run: bool,
) -> str:
    """Remove a finding's acceptance, so it is open again; Refused when it has none."""
    short = _finding(settings, folder, tag, since, commit)
    with store.connect(folder) as db:
        had = db.execute(
            "SELECT accepted_by FROM finding WHERE tag = ? AND commit_id = ?", (tag, short)
        ).fetchone()
    if not had or not had[0]:
        raise Refused(f"Finding {short} of {tag} has no acceptance to withdraw")
    if not dry_run:
        gone = {"accepted_by": None, "accepted_at": None, "reason": None, "accepted_account": None}
        _write(folder, tag, short, gone, at)
    return short
