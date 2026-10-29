"""Acceptance of a commit on the branch, and the file a build reads."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmkit import output
from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.record import store

COLUMNS = ["Commit", "Accepted by", "Reason", "Accepted at"]
FILE = "decisions.json"
TEXTS = ("commit", "by", "reason", "at")
IN_A_BUILD = "cm-decisions.json"


class Refused(Exception):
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


def record(
    settings: settings_module.Settings,
    folder: Path,
    commit: str,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
) -> str:
    """Record a person's acceptance of a flagged commit on the branch, in place of an earlier.

    Outcomes: recorded; Refused for a commit that is not on the branch, or one that passes.
    """
    branch = settings.integration_branch
    rows = {r["Commit"]: r for r in listing.rows(settings, folder)}
    with store.connect(folder) as db:
        whole = _whole(db, settings.require_repository(), branch, commit)
        reads = rows[whole[:8]]["Status"]
        if reads in listing.PASSING and reads != listing.ACCEPTED:
            raise Refused(f"Commit {whole[:8]} reads {reads}; it needs no acceptance")
        if not dry_run:
            db.execute(
                "INSERT OR REPLACE INTO commit_acceptance VALUES (?,?,?,?,?)",
                (branch, whole, by, reason, at),
            )
    return whole


def withdraw(settings: settings_module.Settings, folder: Path, commit: str, dry_run: bool) -> str:
    """Remove a commit's acceptance; Refused when it has none."""
    branch = settings.integration_branch
    with store.connect(folder) as db:
        whole = _whole(db, settings.require_repository(), branch, commit)
        had = db.execute(
            "SELECT 1 FROM commit_acceptance WHERE branch = ? AND commit_id = ?", (branch, whole)
        ).fetchone()
        if not had:
            raise Refused(f"Commit {whole[:8]} has no acceptance to withdraw")
        if not dry_run:
            db.execute(
                "DELETE FROM commit_acceptance WHERE branch = ? AND commit_id = ?", (branch, whole)
            )
    return whole


def rows(settings: settings_module.Settings, folder: Path) -> list[dict[str, Any]]:
    """Return the accepted commits of the integration branch, newest acceptance first."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT commit_id, accepted_by, reason, accepted_at FROM commit_acceptance"
            " WHERE branch = ? ORDER BY accepted_at DESC, commit_id",
            (settings.integration_branch,),
        ).fetchall()
    return [dict(zip(COLUMNS, (str(c)[:8], by, why, at), strict=True)) for c, by, why, at in found]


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


def export(settings: settings_module.Settings, folder: Path, at: str, further: str = "") -> Path:
    """Write the control day, the accepted commits, and the releases' decisions to the file.

    Outcomes: the file under output/decisions, or for a further repository under a folder of
    its name there; each release's finding records and baseline confirmation under releases.
    """
    branch = settings.integration_branch
    store.create(folder)
    with store.connect(folder) as db:
        day = db.execute(
            "SELECT controlled_from, decided_by, reason, recorded_at FROM control_change"
            " WHERE branch = ?",
            (branch,),
        ).fetchone()
        accepted = db.execute(
            "SELECT commit_id, accepted_by, reason, accepted_at FROM commit_acceptance"
            " WHERE branch = ? ORDER BY commit_id",
            (branch,),
        ).fetchall()
        commit = db.execute(
            "SELECT commit_id, decided_by, reason, recorded_at FROM control_commit"
            " WHERE branch = ?",
            (branch,),
        ).fetchone()
        releases = _releases(db)
    body = {
        "workspace": settings.name,
        "network": settings.network,
        "branch": branch,
        "written_at": at,
        "controlled_from": dict(zip(("day", "by", "reason", "at"), day, strict=True))
        if day
        else None,
        "controlled_from_commit": dict(zip(TEXTS, commit, strict=True)) if commit else None,
        "accepted": [
            dict(zip(("commit", "by", "reason", "at"), row, strict=True)) for row in accepted
        ],
        "releases": releases,
    }
    path = output.folder(settings.output_folder) / "decisions" / further / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, indent=2))
    return path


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
    if not whole or not isinstance(accepted, list) or not isinstance(body, dict):
        raise Refused(f"{path} is not a decisions file for {settings.integration_branch}")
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
    branch = settings.integration_branch
    with store.connect(folder) as db:
        db.execute("DELETE FROM control_change WHERE branch = ?", (branch,))
        db.execute("DELETE FROM commit_acceptance WHERE branch = ?", (branch,))
        db.execute("DELETE FROM control_commit WHERE branch = ?", (branch,))
        if isinstance(held, dict):
            db.execute(
                "INSERT INTO control_commit VALUES (?,?,?,?,?)",
                (branch, held["commit"], held["by"], held["reason"], held["at"]),
            )
        if isinstance(day, dict):
            db.execute(
                "INSERT INTO control_change VALUES (?,?,?,?,?)",
                (branch, day["day"], day["by"], day["reason"], day["at"]),
            )
        db.executemany(
            "INSERT INTO commit_acceptance VALUES (?,?,?,?,?)",
            [(branch, a["commit"], a["by"], a["reason"], a["at"]) for a in accepted],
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
