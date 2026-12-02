"""A closed release: the team's internal baseline of a release whose audit is decided."""

import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Protocol

from kitcore import account

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.governance import acceptance, findings, settle
from cmkit.store import store

COLUMNS = (
    "branch",
    "tag",
    "commit_id",
    "decided_by",
    "reason",
    "acceptance_id",
    "recorded_at",
    "withdrawn_by",
    "withdrawn_at",
)


@dataclass(frozen=True)
class Closed:
    """A close: the tag, the commit it marked, and the acceptance of its accepted findings."""

    tag: str
    commit: str
    acceptance: str


def close(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    by: str,
    reason: str,
    classification: str,
    at: str,
    dry_run: bool,
) -> Closed:
    """Record the release as closed once its findings let it ship.

    Outcomes: the close recorded under the integration branch with the commit the tag marks,
    and the findings accepted at the audit made one acceptance, approved and closed; Refused for
    a tag the store lacks, a finding open or overdue, or accepted findings with no
    classification given.
    """
    line = listing.line_of(settings)
    with store.connect(folder) as db:
        store.require_later_keys(db)
        marked = db.execute("SELECT commit_id FROM tag WHERE name = ?", (tag,)).fetchone()
    if marked is None:
        raise settle.Refused(f"No tag {tag} in the store; run cm record load tags")
    report = findings.rows(settings, folder, tag, None)
    if not report.may_ship:
        still = sum(1 for r in report.rows if r["Disposition"] in findings.STOPPING)
        raise settle.Refused(
            f"Release {tag} may not ship: {still} findings open or overdue; decide each first"
        )
    judged = {r["Commit"]: r["Status"] for r in listing.rows(settings, folder)}
    accepted = [
        r
        for r in report.rows
        if r["Disposition"] == "accepted"
        and "/" not in str(r["Commit"])
        and judged.get(str(r["Commit"])) not in listing.PASSING
    ]
    if accepted and not classification:
        raise settle.Refused(
            f"Give --classification for the {len(accepted)} findings accepted at the audit;"
            " the close makes them an acceptance"
        )
    made = ""
    if accepted:
        fields = acceptance.Fields(
            classification=classification,
            justification="; ".join(sorted({str(r["Reason"]) for r in accepted})),
            cause=f"Findings of the release audit of {tag}",
            action=f"The release audit of {tag} decided them",
            owner=str(accepted[0]["Owner"] or by),
            due=str(accepted[0]["Due"] or date.today().isoformat()),
            description=f"The findings accepted at the release audit of {tag}",
            closure=f"Closed with release {tag}",
        )
        commits = [str(r["Commit"]) for r in accepted]
        proposal = acceptance.propose(settings, folder, commits, fields, by, at, dry_run)
        made = proposal.id
        if not dry_run:
            approver = str(accepted[0]["Accepted by"] or by)
            acceptance.decide(
                settings, folder, made, acceptance.APPROVED, approver, reason, at, False
            )
            acceptance.decide(
                settings,
                folder,
                made,
                acceptance.CLOSED,
                by,
                f"Closed with release {tag}",
                at,
                False,
            )
    if not dry_run:
        with store.connect(folder) as db:
            store.require_later_keys(db)
            db.execute(
                "INSERT OR REPLACE INTO closed_release"
                " (repository, branch, tag, commit_id, decided_by, reason, acceptance_id,"
                " recorded_at, decided_account) VALUES (?,?,?,?,?,?,?,?,?)",
                (*line, tag, marked[0], by, reason, made, at, account.signed_in()),
            )
    return Closed(tag, str(marked[0]), made)


def withdraw(
    settings: settings_module.Settings, folder: Path, tag: str, by: str, at: str, dry_run: bool
) -> None:
    """Mark a close withdrawn and keep it; Refused where the release is not closed."""
    line = listing.line_of(settings)
    with store.connect(folder) as db:
        store.require_later_keys(db)
        held = db.execute(
            f"SELECT 1 FROM closed_release WHERE {listing.ON_LINE} AND tag = ?"
            " AND withdrawn_at IS NULL",
            (*line, tag),
        ).fetchone()
        if not held:
            raise settle.Refused(f"Release {tag} is not closed on {line.branch}")
        if not dry_run:
            db.execute(
                "UPDATE closed_release SET withdrawn_by = ?, withdrawn_at = ?,"
                f" withdrawn_account = ? WHERE {listing.ON_LINE} AND tag = ?",
                (by, at, account.signed_in(), *line, tag),
            )


def newest(db: Any, line: listing.Line) -> tuple[str, str] | None:
    """Return the tag and commit of the branch's newest close not withdrawn, or None."""
    try:
        found = db.execute(
            f"SELECT tag, commit_id FROM closed_release WHERE {listing.ON_LINE}"
            " AND withdrawn_at IS NULL ORDER BY recorded_at DESC, tag DESC LIMIT 1",
            line,
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    return (str(found[0]), str(found[1])) if found else None


def records(db: Any, line: listing.Line) -> list[dict[str, Any]]:
    """Return the branch's closes, withdrawn ones too, oldest first."""
    try:
        found = db.execute(
            f"SELECT {', '.join(COLUMNS)} FROM closed_release WHERE {listing.ON_LINE}"
            " ORDER BY recorded_at, tag",
            line,
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    return [dict(zip(COLUMNS, row, strict=True)) for row in found]


class TagReader(Protocol):
    """The server's tags, each with the commit it marks."""

    def tags(self, project: str, repository_id: str) -> list[dict[str, Any]]:
        """Return each tag ref, with its peeled id where it is annotated."""
        ...


def fault(
    db: Any,
    branch: str,
    repository: str,
    reader: TagReader | None,
    project: str,
    repository_id: str,
) -> str:
    """Return why the newest closed release no longer holds, or blank where it does.

    Outcomes: its commit is not on the branch in the store; its tag marks another commit on the
    server, where a reader is given; blank otherwise, and with no close.
    """
    held = newest(db, listing.Line(repository, branch))
    if held is None:
        return ""
    tag, commit = held
    on_branch = db.execute(
        'SELECT 1 FROM "commit" WHERE branch = ? AND repository = ? COLLATE NOCASE AND id = ?',
        (branch, repository, commit),
    ).fetchone()
    if not on_branch:
        return f"Closed release {tag}: its commit {commit[:8]} is not on {branch}"
    if reader is None:
        return ""
    ref = next(
        (r for r in reader.tags(project, repository_id) if r.get("name") == f"refs/tags/{tag}"),
        None,
    )
    if ref is None:
        return f"Closed release {tag}: its tag is not on the server"
    marks = str(ref.get("peeledObjectId") or ref.get("objectId"))
    if marks != commit:
        return f"Closed release {tag}: its tag marks {marks[:8]} on the server, not {commit[:8]}"
    return ""
