"""Acceptances of flagged commits: proposed with their fields, decided, withdrawn, and listed."""

import json
import re
import sqlite3
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Protocol

from kitcore import account

from cmkit import output, sheet
from cmkit import settings as settings_module
from cmkit.change import flags, listing
from cmkit.governance import settle
from cmkit.store import store

PROPOSED, APPROVED, DEFERRED, DISAPPROVED, CLOSED = (
    "proposed",
    "approved",
    "deferred",
    "disapproved",
    "closed",
)
IN_EFFECT = (APPROVED, CLOSED)
CLASSES = ("minor", "major")
COMMITS, PERIOD = "commits", "period"
IDENTIFIER = re.compile(r"^A-\d+$")
COLUMNS = (
    "branch",
    "acceptance_id",
    "classification",
    "description",
    "justification",
    "effectivity",
    "until",
    "limitations",
    "cause",
    "action",
    "owner",
    "due",
    "closure",
    "proposed_by",
    "proposed_at",
    "evidence",
    "disposition",
    "decided_by",
    "decided_at",
    "decision_reason",
    "withdrawn_by",
    "withdrawn_at",
    "closed_by",
    "closed_at",
    "closed_reason",
    "due_note",
)
FROM = {
    PROPOSED: (),
    APPROVED: (PROPOSED, DEFERRED),
    DEFERRED: (PROPOSED,),
    DISAPPROVED: (PROPOSED, DEFERRED),
    CLOSED: (APPROVED,),
}


@dataclass(frozen=True)
class Fields:
    """The fields a person gives an acceptance when proposing it."""

    classification: str
    justification: str
    cause: str
    action: str
    owner: str
    due: str
    description: str = ""
    limitations: str = ""
    closure: str = "When the corrective action is done"


@dataclass
class Proposal:
    """A proposed acceptance: its identifier, its commits as the branch list reads them."""

    id: str
    rows: list[dict[str, Any]]
    evidence: Path


def is_identifier(text: str) -> bool:
    """Return whether the text is an acceptance's identifier, `A-` and a number."""
    return bool(IDENTIFIER.match(text))


def ready(db: sqlite3.Connection) -> None:
    """Key the commits of an acceptance by their acceptance, an earlier kit's row under none."""
    store.rekey(db, "commit_acceptance", keep=True)
    db.execute("UPDATE commit_acceptance SET acceptance_id = '' WHERE acceptance_id IS NULL")


class Reach(Protocol):
    """The server's history: the commits a commit reaches."""

    def commit_reach(self, project: str, repository_id: str, commit: str) -> list[str]:
        """Return the id of each commit the commit reaches, its own first."""
        ...


def run(reader: Reach, project: str, repository_id: str, start: str, through: str) -> list[str]:
    """Return the commits the through commit reaches that the start commit does not, with start.

    Outcomes: the commits in the server's order, newest first; Refused where the through commit
    does not reach the start commit.
    """
    reached = reader.commit_reach(project, repository_id, through)
    if start not in reached:
        raise settle.Refused(
            f"Commit {through[:8]} does not reach commit {start[:8]}; give the older first"
        )
    before = set(reader.commit_reach(project, repository_id, start)) - {start}
    return [c for c in reached if c not in before]


def _wholes(db: Any, settings: settings_module.Settings, commits: list[str]) -> list[str]:
    return [whole for whole, _ in _wholes_on(db, settings, commits)]


def _wholes_on(
    db: Any, settings: settings_module.Settings, commits: list[str]
) -> list[tuple[str, str]]:
    """Return each commit given, whole, with the branch the gate judges it on."""
    found = []
    for commit in commits:
        named, branch = settle.gated(db, settings, commit)
        problem = settle.unfound(commit, named, branch)
        if problem:
            raise settle.Refused(problem)
        found.append((named[0], branch))
    return found


def _judged(
    settings: settings_module.Settings,
    folder: Path,
    db: Any,
    commits: list[str],
    integration: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """Return the gate's rows by short commit.

    The rows are the integration branch's, and each other branch's the gate judges one of the
    commits on.
    """
    judged = dict(
        integration
        if integration is not None
        else {r["Commit"]: r for r in listing.rows(settings, folder)}
    )
    others = {settle.gated(db, settings, c)[1] for c in commits if c[:8] not in judged} - {
        settings.integration_branch
    }
    for other in sorted(others):
        judged |= {r["Commit"]: r for r in listing.rows_on(settings, folder, other)}
    return judged


def _next_id(db: Any) -> str:
    numbers = [int(str(i)[2:]) for (i,) in db.execute("SELECT acceptance_id FROM acceptance")]
    return f"A-{max(numbers, default=0) + 1}"


def _covering(db: Any, line: listing.Line, commit: str) -> str | None:
    found = db.execute(
        "SELECT a.acceptance_id FROM commit_acceptance c JOIN acceptance a"
        " ON a.repository = c.repository AND a.branch = c.branch"
        " AND a.acceptance_id = c.acceptance_id"
        " WHERE c.repository = ? COLLATE NOCASE AND c.branch = ? AND c.commit_id = ?"
        " AND a.withdrawn_at IS NULL AND a.disposition IN (?, ?)",
        (*line, commit, *IN_EFFECT),
    ).fetchone()
    return str(found[0]) if found else None


def _check_until(until: str, today: str, days: int) -> None:
    fault = sheet.bad_day(until)
    if fault:
        raise settle.Refused(fault)
    if until < today:
        raise settle.Refused(f"End day {until} is before {today}")
    limit = (date.fromisoformat(today) + timedelta(days=days)).isoformat()
    if until > limit:
        raise settle.Refused(
            f"End day {until} is more than {days} days after {today}, which the settings file's"
            " report_period_days line allows; a period meant to last is a change to the"
            " branch's policy"
        )


def period(folder: Path, line: listing.Line) -> tuple[str, str] | None:
    """Return the approved period of the branch with the latest end day, and that day, or None."""
    with store.connect(folder) as db:
        try:
            found = db.execute(
                f"SELECT acceptance_id, until FROM acceptance WHERE {listing.ON_LINE}"
                " AND effectivity = ? AND disposition = ? AND withdrawn_at IS NULL"
                " ORDER BY until DESC LIMIT 1",
                (*line, PERIOD, APPROVED),
            ).fetchone()
        except sqlite3.OperationalError:
            return None
    return (str(found[0]), str(found[1])) if found else None


def _check_fields(fields: Fields) -> None:
    if fields.classification not in CLASSES:
        raise settle.Refused(f"Classification {fields.classification} is not minor or major")
    fault = sheet.bad_day(fields.due)
    if fault:
        raise settle.Refused(fault)
    for name in ("justification", "cause", "action", "owner"):
        if not str(getattr(fields, name)).strip():
            raise settle.Refused(f"Give the acceptance its {name}")


def propose(
    settings: settings_module.Settings,
    folder: Path,
    commits: list[str],
    fields: Fields,
    by: str,
    at: str,
    dry_run: bool,
    until: str = "",
    today: str = "",
) -> Proposal:
    """Propose an acceptance of the flagged commits given, or of a period ending on a day.

    Outcomes: the next identifier, recorded as proposed with the commits that do not pass and
    their list written as evidence, unless a dry run; Refused where no commit needs one, a
    commit is covered by an acceptance in effect, a field is missing, or a period's end day is
    before today or further ahead than the settings file's report_period_days allows.
    """
    _check_fields(fields)
    if until:
        _check_until(until, today or date.today().isoformat(), settings.report_period_days)
    line = listing.line_of(settings)
    branch = line.branch
    integration = {r["Commit"]: r for r in listing.rows(settings, folder)}
    with store.connect(folder) as db:
        store.require_later_keys(db)
        ready(db)
        wholes = _wholes(db, settings, commits)
        judged = _judged(settings, folder, db, wholes, integration)
        for commit in wholes:
            held = _covering(db, line, commit)
            if held:
                raise settle.Refused(
                    f"Commit {commit[:8]} is covered by {held}, which is in effect"
                )
        flagged = [
            (c, judged[c[:8]]) for c in wholes if judged[c[:8]]["Status"] not in listing.PASSING
        ]
        if commits and not flagged:
            raise settle.Refused("No commit of these needs an acceptance; each passes")
        identifier = _next_id(db)
    rows = [row for _, row in flagged]
    evidence = output.evidence_path(settings.output_folder, f"acceptance-{identifier}", at)
    if dry_run:
        return Proposal(identifier, rows, evidence)
    description = fields.description or (
        f"The gate flags {len(rows)} commits on {branch}"
        if rows
        else f"The gate reports and does not stop on {branch} until {until}"
    )
    evidence.write_text(
        json.dumps(
            {
                "workspace": settings.name,
                "network": settings.network,
                "branch": branch,
                "acceptance": identifier,
                "proposed_by": by,
                "proposed_at": at,
                "fields": asdict(fields),
                "until": until,
                "commits": rows,
            },
            indent=2,
        ),
        encoding="utf-8",
        newline="\n",
    )
    record = {
        "repository": line.repository,
        "branch": branch,
        "acceptance_id": identifier,
        **asdict(fields),
        "description": description,
        "effectivity": PERIOD if until else COMMITS,
        "until": until or None,
        "proposed_by": by,
        "proposed_at": at,
        "proposed_account": account.signed_in(),
        "evidence": output.shown(evidence, folder),
        "disposition": PROPOSED,
    }
    with store.connect(folder) as db:
        store.require_later_keys(db)
        names = ", ".join(record)
        db.execute(
            f"INSERT INTO acceptance ({names}) VALUES ({', '.join('?' for _ in record)})",
            tuple(record.values()),
        )
        db.executemany(
            "INSERT INTO commit_acceptance"
            " (repository, branch, commit_id, acceptance_id, status, reason)"
            " VALUES (?,?,?,?,?,?)",
            [(*line, c, identifier, row["Status"], fields.justification) for c, row in flagged],
        )
    return Proposal(identifier, rows, evidence)


def _record(db: Any, line: listing.Line, identifier: str) -> dict[str, Any]:
    found = db.execute(
        f"SELECT {', '.join(COLUMNS)} FROM acceptance WHERE {listing.ON_LINE}"
        " AND acceptance_id = ?",
        (*line, identifier),
    ).fetchone()
    if found is None:
        raise settle.Refused(f"No acceptance {identifier} on {line.branch}")
    return dict(zip(COLUMNS, found, strict=True))


def _changed(
    settings: settings_module.Settings, folder: Path, db: Any, line: listing.Line, identifier: str
) -> list[str]:
    held = [
        str(c)
        for (c,) in db.execute(
            "SELECT commit_id FROM commit_acceptance"
            f" WHERE {listing.ON_LINE} AND acceptance_id = ?",
            (*line, identifier),
        )
    ]
    judged = {c: r["Status"] for c, r in _judged(settings, folder, db, held).items()}
    return [
        f"{str(c)[:8]} reads {judged.get(str(c)[:8], 'off the branch')}, proposed {was}"
        for c, was in db.execute(
            "SELECT commit_id, status FROM commit_acceptance"
            f" WHERE {listing.ON_LINE} AND acceptance_id = ? ORDER BY commit_id",
            (*line, identifier),
        )
        if judged.get(str(c)[:8]) != was
    ]


def decide(
    settings: settings_module.Settings,
    folder: Path,
    identifier: str,
    disposition: str,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
) -> None:
    """Record an acceptance's disposition.

    Outcomes: recorded where the disposition follows the one it has; Refused for a withdrawn
    acceptance, a disposition that does not follow, or an approval of commits that read
    otherwise than when proposed. The signed-in account is kept beside the name given. A close
    is kept in fields of its own, so the approval it follows stays on record.
    """
    signed = account.signed_in()
    line = listing.line_of(settings)
    with store.connect(folder) as db:
        store.require_later_keys(db)
        ready(db)
        held = _record(db, line, identifier)
        if held["withdrawn_at"]:
            raise settle.Refused(f"{identifier} is withdrawn")
        if held["disposition"] not in FROM[disposition]:
            raise settle.Refused(
                f"{identifier} is {held['disposition']}; it cannot be {disposition}"
            )
        if disposition == APPROVED:
            changed = _changed(settings, folder, db, line, identifier)
            if changed:
                raise settle.Refused(
                    f"{identifier}'s commits changed since it was proposed: {'; '.join(changed)}."
                    " Propose it again"
                )
        if dry_run:
            return
        held_by = "closed" if disposition == CLOSED else "decided"
        why = "closed_reason" if disposition == CLOSED else "decision_reason"
        db.execute(
            f"UPDATE acceptance SET disposition = ?, {held_by}_by = ?, {held_by}_at = ?,"
            f" {why} = ?, {held_by}_account = ? WHERE {listing.ON_LINE}"
            " AND acceptance_id = ?",
            (disposition, by, at, reason, signed, *line, identifier),
        )
        if disposition == APPROVED:
            db.execute(
                "UPDATE commit_acceptance SET accepted_by = ?, accepted_at = ?,"
                f" accepted_account = ? WHERE {listing.ON_LINE} AND acceptance_id = ?",
                (by, at, signed, *line, identifier),
            )
    if disposition == APPROVED:
        judged = listing.rows(settings, folder)
        with store.connect(folder) as db:
            store.require_later_keys(db)
            flags.note(db, line, judged, at)


def reschedule(
    settings: settings_module.Settings,
    folder: Path,
    identifier: str,
    due: str,
    by: str,
    at: str,
    dry_run: bool,
) -> None:
    """Set a new due day for an acceptance's corrective action, noted apart from the decision.

    Outcomes: the due day and its note set; Refused for a bad day, or a closed or withdrawn
    acceptance.
    """
    fault = sheet.bad_day(due)
    if fault:
        raise settle.Refused(fault)
    line = listing.line_of(settings)
    with store.connect(folder) as db:
        store.require_later_keys(db)
        ready(db)
        held = _record(db, line, identifier)
        if held["withdrawn_at"] or held["disposition"] == CLOSED:
            raise settle.Refused(
                f"{identifier} is {'withdrawn' if held['withdrawn_at'] else CLOSED}"
            )
        if not dry_run:
            db.execute(
                f"UPDATE acceptance SET due = ?, due_note = ? WHERE {listing.ON_LINE}"
                " AND acceptance_id = ?",
                (
                    due,
                    f"Due day set to {due} by {by} ({account.signed_in()}) at {at}",
                    *line,
                    identifier,
                ),
            )


def withdraw(
    settings: settings_module.Settings,
    folder: Path,
    named: str,
    by: str,
    at: str,
    dry_run: bool,
) -> str:
    """Mark an acceptance withdrawn, or an earlier kit's accepted commit; keep the record.

    Outcomes: the identifier or the commit's whole id; Refused where there is nothing to withdraw.
    """
    line = listing.line_of(settings)
    with store.connect(folder) as db:
        store.require_later_keys(db)
        ready(db)
        if is_identifier(named):
            held = _record(db, line, named)
            if held["withdrawn_at"]:
                raise settle.Refused(f"{named} is withdrawn")
            if not dry_run:
                db.execute(
                    "UPDATE acceptance SET withdrawn_by = ?, withdrawn_at = ?,"
                    f" withdrawn_account = ? WHERE {listing.ON_LINE} AND acceptance_id = ?",
                    (by, at, account.signed_in(), *line, named),
                )
            return named
        whole = _wholes(db, settings, [named])[0]
        had = db.execute(
            f"SELECT 1 FROM commit_acceptance WHERE {listing.ON_LINE} AND commit_id = ?"
            " AND acceptance_id = '' AND withdrawn_at IS NULL",
            (*line, whole),
        ).fetchone()
        if not had:
            raise settle.Refused(f"Commit {whole[:8]} has no acceptance to withdraw")
        if not dry_run:
            db.execute(
                "UPDATE commit_acceptance SET withdrawn_by = ?, withdrawn_at = ?,"
                f" withdrawn_account = ? WHERE {listing.ON_LINE} AND commit_id = ?"
                " AND acceptance_id = ''",
                (by, at, account.signed_in(), *line, whole),
            )
        return whole


def action(record: dict[str, Any], today: str) -> str:
    """Return the corrective action's state: closed, overdue past its due day, or open."""
    if record["disposition"] == CLOSED:
        return "closed"
    return "overdue" if record["due"] and str(record["due"]) < today else "open"


def records(folder: Path, line: listing.Line) -> list[dict[str, Any]]:
    """Return the branch's acceptances, each with its commits, by identifier."""
    with store.connect(folder) as db:
        ready(db)
        found = [
            dict(zip(COLUMNS, row, strict=True))
            for row in db.execute(
                f"SELECT {', '.join(COLUMNS)} FROM acceptance WHERE {listing.ON_LINE}", line
            )
        ]
        for record in found:
            record["commits"] = [
                str(c)
                for (c,) in db.execute(
                    f"SELECT commit_id FROM commit_acceptance WHERE {listing.ON_LINE}"
                    " AND acceptance_id = ? ORDER BY commit_id",
                    (*line, record["acceptance_id"]),
                )
            ]
    return sorted(found, key=lambda r: int(str(r["acceptance_id"])[2:]))


def rows(settings: settings_module.Settings, folder: Path, today: str) -> list[dict[str, Any]]:
    """Return one row for each acceptance of the integration branch, by identifier."""
    return [
        {
            "Acceptance": r["acceptance_id"],
            "Class": r["classification"],
            "Disposition": r["disposition"],
            "Covers": f"until {r['until']}"
            if r["effectivity"] == PERIOD
            else f"{len(r['commits'])} commits",
            "Owner": r["owner"],
            "Due": r["due"],
            "Action": action(r, today),
            "Withdrawn by": r["withdrawn_by"] or "",
        }
        for r in records(folder, listing.line_of(settings))
    ]


def earlier(settings: settings_module.Settings, folder: Path) -> list[dict[str, Any]]:
    """Return the commits an earlier kit accepted, with no acceptance, newest first."""
    with store.connect(folder) as db:
        ready(db)
        found = db.execute(
            "SELECT commit_id, accepted_by, reason, accepted_at, withdrawn_by"
            f" FROM commit_acceptance WHERE {listing.ON_LINE} AND acceptance_id = ''"
            " ORDER BY accepted_at DESC, commit_id",
            listing.line_of(settings),
        ).fetchall()
    names = ("Commit", "Accepted by", "Reason", "Accepted at", "Withdrawn by")
    return [
        dict(zip(names, (str(c)[:8], by, why, at, gone or ""), strict=True))
        for c, by, why, at, gone in found
    ]
