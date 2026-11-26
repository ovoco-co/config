"""Acceptance of a commit on the branch, and the file a build reads."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmkit import output
from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.errors import Failure
from cmkit.governance import acceptance, close
from cmkit.store import store

FILE = "decisions.json"
TEXTS = ("commit", "by", "reason", "at")
IN_A_BUILD = "cm-decisions.json"


class Refused(Failure):
    """The commit or the file cannot be used; the message says why."""


@dataclass
class Applied:
    """What the gate read from the decisions file in its folder."""

    file: str
    controlled_from: str | None
    by: str | None
    accepted: int
    releases: int = 0

    def text(self) -> str:
        """Return the line the gate prints under its table."""
        day = (
            f"control day {self.controlled_from} by {self.by}"
            if self.controlled_from
            else "no control day"
        )
        released = f", {self.releases} releases' decisions" if self.releases else ""
        return f"{self.file}, {day}, {self.accepted} accepted{released}"


def matching(db: Any, repository: str, branch: str, commit: str) -> list[str]:
    """Return the ids of the commits on the branch that start with the commit given."""
    return [
        str(row[0])
        for row in db.execute(
            'SELECT id FROM "commit" WHERE branch = ? AND repository = ? COLLATE NOCASE'
            " AND id LIKE ?",
            (branch, repository, f"{commit}%"),
        )
    ]


def gated(db: Any, settings: settings_module.Settings, commit: str) -> tuple[list[str], str]:
    """Return the commits that start with the commit given, and the branch the gate judges them on.

    The integration branch comes first, then each release branch and protected branch of the
    repository's scheme, as the gate looks.
    """
    from cmkit import branching

    repository = settings.require_repository()
    branch = settings.integration_branch
    found = matching(db, repository, branch, commit)
    if found:
        return found, branch
    scheme = branching.of(settings, repository)
    for other in scheme.gated_branches(listing.branches_kept(db, repository)):
        found = matching(db, repository, other, commit)
        if found:
            return found, other
    return [], branch


def unfound(commit: str, found: list[str], branch: str) -> str:
    """Return why the commit given names no one commit on the branch, or blank where it does."""
    if len(commit) < 8:
        return f"Give eight characters or more of the commit; {commit} has {len(commit)}"
    if len(found) > 1:
        return f"Commit {commit} matches {len(found)} commits on {branch}; give more of it"
    if not found:
        return f"Commit {commit} is not on {branch} in the store"
    return ""


def _whole(db: Any, repository: str, branch: str, commit: str) -> str:
    found = matching(db, repository, branch, commit)
    problem = unfound(commit, found, branch)
    if problem:
        raise Refused(problem)
    return found[0]


FINDING = ("commit_id", "owner", "due", "accepted_by", "accepted_at", "reason", "updated_at")
CONFIRMATION = ("by", "reason", "at", "commit")


def _releases(db: Any) -> list[dict[str, Any]]:
    """Return each release's finding records and baseline confirmation, by tag."""
    found: dict[str, dict[str, Any]] = {}
    for row in db.execute(f"SELECT tag, {', '.join(FINDING)} FROM finding ORDER BY tag, commit_id"):
        held = found.setdefault(
            str(row[0]), {"tag": str(row[0]), "findings": [], "confirmation": None}
        )
        held["findings"].append(dict(zip(FINDING, row[1:], strict=True)))
    for tag, by, reason, at, commit in db.execute(
        "SELECT tag, decided_by, text, decided_at, commit_id FROM release_decision"
        " WHERE kind = 'baseline confirmed' ORDER BY tag"
    ):
        held = found.setdefault(str(tag), {"tag": str(tag), "findings": [], "confirmation": None})
        held["confirmation"] = dict(zip(CONFIRMATION, (by, reason, at, commit), strict=True))
    return [found[tag] for tag in sorted(found)]


def _whole_releases(releases: Any) -> bool:
    """Return whether the file's releases are as export writes them."""

    def text_or_none(value: Any) -> bool:
        return value is None or isinstance(value, str)

    return isinstance(releases, list) and all(
        isinstance(r, dict)
        and isinstance(r.get("tag"), str)
        and isinstance(r.get("findings"), list)
        and all(
            isinstance(f, dict) and all(text_or_none(f.get(k)) for k in FINDING)
            for f in r["findings"]
        )
        and (
            r.get("confirmation") is None
            or (
                isinstance(r["confirmation"], dict)
                and all(text_or_none(r["confirmation"].get(k)) for k in CONFIRMATION)
            )
        )
        for r in releases
    )


def _written(record: dict[str, Any]) -> dict[str, Any]:
    """Return an acceptance as the decisions file gives it, by `id`, without its branch."""
    return {
        "id": record["acceptance_id"],
        **{k: v for k, v in record.items() if k not in ("branch", "acceptance_id")},
    }


def _whole_acceptances(given: Any) -> bool:
    """Return whether the file's acceptances are as export writes them."""
    return isinstance(given, list) and all(
        isinstance(r, dict)
        and isinstance(r.get("id"), str)
        and isinstance(r.get("disposition"), str)
        and isinstance(r.get("commits"), list)
        and all(isinstance(c, str) for c in r["commits"])
        and all(
            r.get(c) is None or isinstance(r.get(c), str)
            for c in acceptance.COLUMNS
            if c not in ("branch", "acceptance_id")
        )
        for r in given
    )


def in_effect(path: Path, accepted: list[dict[str, Any]], given: list[dict[str, Any]]) -> None:
    """Refuse an accepted commit whose acceptance the file does not give as approved or closed."""
    named = {r["id"]: r for r in given}
    for entry in accepted:
        identifier = entry.get("acceptance") or ""
        if not identifier:
            continue
        record = named.get(identifier)
        if record is None:
            reads = "which the file does not give"
        elif record.get("withdrawn_at"):
            reads = "which is withdrawn"
        elif record["disposition"] not in acceptance.IN_EFFECT:
            reads = f"which is {record['disposition']}"
        else:
            continue
        raise Refused(
            f"{path} accepts commit {entry['commit'][:8]} under acceptance {identifier}, {reads};"
            " write the file again with cm governance decisions"
        )


def _text(value: Any) -> str | None:
    """Return the value where it is text, and None for an entry an earlier kit did not write."""
    return value if isinstance(value, str) else None


def _whole_closes(closes: Any) -> bool:
    """Return whether the file's closed releases are as export writes them."""
    return isinstance(closes, list) and all(
        isinstance(c, dict)
        and isinstance(c.get("tag"), str)
        and isinstance(c.get("commit"), str)
        and all(v is None or isinstance(v, str) for v in c.values())
        for c in closes
    )


def _reporting(path: Path, until: Any, given: list[dict[str, Any]]) -> None:
    """Refuse a report period the file does not give as an approved acceptance."""
    if until is None:
        return
    if not (
        isinstance(until, dict)
        and isinstance(until.get("acceptance"), str)
        and isinstance(until.get("until"), str)
    ):
        raise Refused(f"{path} has a report_until the kit did not write")
    record = next((r for r in given if r["id"] == until["acceptance"]), None)
    if record is None:
        reads = "which the file does not give"
    elif record.get("withdrawn_at"):
        reads = "which is withdrawn"
    elif record["disposition"] != acceptance.APPROVED:
        reads = f"which is {record['disposition']}"
    else:
        return
    raise Refused(
        f"{path} gives report period {until['acceptance']}, {reads}; write the file again"
        " with cm governance decisions"
    )


def export(
    settings: settings_module.Settings,
    folder: Path,
    at: str,
    repository: str = "",
    target: Path | None = None,
) -> Path:
    """Write the control day, the accepted commits, and the releases' decisions to the file.

    Outcomes: the file at the target where one is given, such as the top of the repository's
    clone; else under output/decisions, or for another code repository under a folder of its
    name there; each release's finding records and baseline confirmation under releases; no
    control commit where the branch's one is withdrawn.
    """
    line = listing.line_of(settings)
    branch = line.branch
    store.create(folder, store.branch_owners(settings.repositories()))
    with store.connect(folder) as db:
        day = db.execute(
            "SELECT controlled_from, decided_by, reason, recorded_at, plan FROM control_change"
            f" WHERE {listing.ON_LINE}",
            line,
        ).fetchone()
        in_effect = listing.accepted_commits(db, line)
        accepted = db.execute(
            "SELECT c.commit_id, c.accepted_by, c.reason, c.accepted_at,"
            " COALESCE(c.acceptance_id, '') FROM commit_acceptance c LEFT JOIN acceptance a"
            " ON a.repository = c.repository AND a.branch = c.branch"
            " AND a.acceptance_id = c.acceptance_id"
            " WHERE c.repository = ? COLLATE NOCASE AND c.branch = ?"
            " AND ((COALESCE(c.acceptance_id, '') = ''"
            " AND c.withdrawn_at IS NULL) OR (a.disposition IN ('approved', 'closed')"
            " AND a.withdrawn_at IS NULL)) ORDER BY c.commit_id",
            line,
        ).fetchall()
        standing = listing.control_commit(db, line)
        commit = tuple(standing[k] for k in listing.CONTROL) if standing else None
        releases = _releases(db)
        closes = [
            {k: v for k, v in r.items() if k != "branch"} | {"commit": r["commit_id"]}
            for r in close.records(db, line)
        ]
    held_period = acceptance.period(folder, line)
    body = {
        "workspace": settings.name,
        "network": settings.network,
        "repository": line.repository,
        "branch": branch,
        "written_at": at,
        "controlled_from": dict(zip(("day", "by", "reason", "at", "plan"), day, strict=True))
        if day
        else None,
        "controlled_from_commit": dict(
            zip((*TEXTS, "kind", "tag", "audit", "plan"), commit, strict=True)
        )
        if commit
        else None,
        "accepted": [
            dict(zip(("commit", "by", "reason", "at", "acceptance"), row, strict=True))
            for row in accepted
            if row[0] in in_effect
        ],
        "acceptances": [_written(r) for r in acceptance.records(folder, line)],
        "report_until": dict(zip(("acceptance", "until"), held_period, strict=True))
        if held_period
        else None,
        "releases": releases,
        "closed_releases": [{k: v for k, v in c.items() if k != "commit_id"} for c in closes],
    }
    path = target or output.folder(settings.output_folder) / "decisions" / repository / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, indent=2), encoding="utf-8", newline="\n")
    return path


def missing(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Return each decision the earlier decisions file has that the new one lacks.

    Outcomes: the control day, each accepted commit, each acceptance, each release and its
    confirmation, each closed release, and the report period, in that order; empty where the
    new file has each decision of the earlier one.
    """
    lost: list[str] = []
    if old.get("controlled_from") and not new.get("controlled_from"):
        lost.append(f"the control day {old['controlled_from'].get('day', '')}")
    have = {a.get("commit") for a in new.get("accepted") or []}
    lost += [
        f"the accepted commit {str(a.get('commit', ''))[:8]}"
        for a in old.get("accepted") or []
        if a.get("commit") not in have
    ]
    ids = {a.get("id") for a in new.get("acceptances") or []}
    lost += [
        f"the acceptance {a.get('id')}"
        for a in old.get("acceptances") or []
        if a.get("id") not in ids
    ]
    releases = {r.get("tag"): r for r in new.get("releases") or []}
    for release in old.get("releases") or []:
        tag = release.get("tag")
        if tag not in releases:
            lost.append(f"the release {tag}")
        elif release.get("confirmation") and not releases[tag].get("confirmation"):
            lost.append(f"the confirmation of {tag}")
    closed = {c.get("tag") for c in new.get("closed_releases") or []}
    lost += [
        f"the closed release {c.get('tag')}"
        for c in old.get("closed_releases") or []
        if c.get("tag") not in closed
    ]
    period = old.get("report_until")
    if period and not new.get("report_until"):
        lost.append(f"the report period of {period.get('acceptance')} until {period.get('until')}")
    return lost


Reader = Callable[[str, str, str, str], str | None]


def take(settings: settings_module.Settings, folder: Path, read: Reader) -> str:
    """Write the repository's decisions file from its integration branch into the folder.

    A build reads the decisions from the integration branch, never from the branch it builds,
    since a release branch has no decisions file of its own. Outcomes: the file written, or a
    copy in the folder removed where the integration branch has none.
    """
    branch = settings.integration_branch
    text = read(settings.project or "", settings.repository or "", "/" + IN_A_BUILD, branch)
    path = folder / IN_A_BUILD
    if text is None:
        path.unlink(missing_ok=True)
        return f"{branch} of {settings.repository} has no {IN_A_BUILD}"
    path.write_text(text, encoding="utf-8", newline="\n")
    return f"Took {IN_A_BUILD} from {branch} of {settings.repository}"


def apply(settings: settings_module.Settings, folder: Path) -> Applied | None:
    """Copy the decisions from the file in the workspace folder into the store, when it is there.

    Outcomes: None with no file; what was read, once the store has the file's control day and
    accepted commits for the branch in place of its own; Refused for a file the kit did not
    write, or one written for another workspace or network.
    """
    path = folder / IN_A_BUILD
    if not path.is_file():
        return None
    try:
        body = json.loads(path.read_text())
    except ValueError:
        body = None
    day = body.get("controlled_from") if isinstance(body, dict) else 0
    accepted = body.get("accepted") if isinstance(body, dict) else None
    held = body.get("controlled_from_commit") if isinstance(body, dict) else 0
    texts = TEXTS
    whole = (
        isinstance(body, dict)
        and body.get("branch") == settings.integration_branch
        and settings_module.folded(str(body.get("repository", settings.repository)))
        == settings_module.folded(str(settings.repository))
        and (
            day is None
            or (
                isinstance(day, dict)
                and all(isinstance(day.get(k), str) for k in ("day", "by", "reason", "at"))
            )
        )
        and (
            held is None
            or (isinstance(held, dict) and all(isinstance(held.get(k), str) for k in texts))
        )
        and isinstance(accepted, list)
        and all(
            isinstance(a, dict) and all(isinstance(a.get(k), str) for k in texts) for a in accepted
        )
    )
    releases = body.get("releases") if isinstance(body, dict) else None
    whole = whole and (releases is None or _whole_releases(releases))
    given = body.get("acceptances", []) if isinstance(body, dict) else None
    whole = whole and _whole_acceptances(given)
    if (
        not whole
        or not isinstance(accepted, list)
        or not isinstance(body, dict)
        or not isinstance(given, list)
    ):
        raise Refused(f"{path} is not a decisions file for {settings.integration_branch}")
    in_effect(path, accepted, given)
    closes = body.get("closed_releases", [])
    if not _whole_closes(closes):
        raise Refused(f"{path} has closed_releases the kit did not write")
    _reporting(path, body.get("report_until"), given)
    if "workspace" not in body:
        raise Refused(
            f"{path} names no workspace, so an earlier version of the kit wrote it; write it again"
            " with cm governance decisions"
        )
    if (body.get("workspace"), body.get("network")) != (settings.name, settings.network):
        raise Refused(
            f"{path} is a decisions file for workspace {body.get('workspace')}, network"
            f" {body.get('network')}; this folder is workspace {settings.name}, network"
            f" {settings.network}"
        )
    line = listing.line_of(settings)
    with store.connect(folder) as db:
        store.require_later_keys(db)
        for table in ("control_change", "commit_acceptance", "acceptance", "control_commit"):
            if table == "commit_acceptance":
                acceptance.ready(db)
            db.execute(f"DELETE FROM {table} WHERE {listing.ON_LINE}", line)
        if isinstance(held, dict):
            db.execute(
                "INSERT INTO control_commit (repository, branch, commit_id, decided_by, reason,"
                " recorded_at, kind, tag, audit, plan) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    *line,
                    held["commit"],
                    held["by"],
                    held["reason"],
                    held["at"],
                    _text(held.get("kind")) or "converted",
                    _text(held.get("tag")),
                    _text(held.get("audit")),
                    _text(held.get("plan")),
                ),
            )
        if isinstance(day, dict):
            db.execute(
                "INSERT INTO control_change (repository, branch, controlled_from, decided_by,"
                " reason, recorded_at, plan) VALUES (?,?,?,?,?,?,?)",
                (*line, day["day"], day["by"], day["reason"], day["at"], _text(day.get("plan"))),
            )
        db.executemany(
            "INSERT INTO commit_acceptance"
            " (repository, branch, commit_id, accepted_by, reason, accepted_at, acceptance_id)"
            " VALUES (?,?,?,?,?,?,?)",
            [
                (*line, a["commit"], a["by"], a["reason"], a["at"], a.get("acceptance") or "")
                for a in accepted
            ],
        )
        db.execute(f"DELETE FROM closed_release WHERE {listing.ON_LINE}", line)
        db.executemany(
            "INSERT INTO closed_release (repository, branch, tag, commit_id, decided_by, reason,"
            " acceptance_id, recorded_at, withdrawn_by, withdrawn_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    *line,
                    c["tag"],
                    c["commit"],
                    c.get("decided_by"),
                    c.get("reason"),
                    c.get("acceptance_id"),
                    c.get("recorded_at"),
                    c.get("withdrawn_by"),
                    c.get("withdrawn_at"),
                )
                for c in closes
            ],
        )
        for record in given:
            columns = [c for c in acceptance.COLUMNS if c not in ("branch", "acceptance_id")]
            db.execute(
                f"INSERT INTO acceptance (repository, branch, acceptance_id, {', '.join(columns)})"
                f" VALUES (?, ?, ?, {', '.join('?' for _ in columns)})",
                (*line, record["id"], *(record.get(c) for c in columns)),
            )
            db.executemany(
                "INSERT OR IGNORE INTO commit_acceptance"
                " (repository, branch, commit_id, acceptance_id) VALUES (?,?,?,?)",
                [(*line, c, record["id"]) for c in record["commits"]],
            )
        for release in releases or []:
            tag = release["tag"]
            db.execute("DELETE FROM finding WHERE tag = ?", (tag,))
            db.executemany(
                f"INSERT INTO finding (tag, {', '.join(FINDING)}) VALUES (?,?,?,?,?,?,?,?)",
                [(tag, *(f.get(k) for k in FINDING)) for f in release["findings"]],
            )
            db.execute(
                "DELETE FROM release_decision WHERE tag = ? AND kind = 'baseline confirmed'",
                (tag,),
            )
            held = release.get("confirmation")
            if held:
                db.execute(
                    "INSERT INTO release_decision"
                    " (tag, kind, decided_by, text, decided_at, commit_id)"
                    " VALUES (?, 'baseline confirmed', ?, ?, ?, ?)",
                    (tag, held["by"], held["reason"], held["at"], held["commit"]),
                )
    return Applied(
        IN_A_BUILD,
        day["day"] if isinstance(day, dict) else None,
        day["by"] if isinstance(day, dict) else None,
        len(accepted),
        len(releases or []),
    )
