"""The files loader: the files each integration branch commit changed."""

import base64
import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from kitcore import credentials

from cmkit import output
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.api import moment
from cmkit.errors import Failure
from cmkit.record import numstat
from cmkit.store import store

__all__ = ["Client", "Counter", "FileReader", "Report", "command", "load", "text"]

LOADER = "files"

Counter = Callable[[str], dict[str, numstat.Count] | None]


class FileReader(Protocol):
    """What the files loader needs from the server."""

    def repository(self, project: str, name: str) -> tuple[str, str]:
        """Return the repository id and the project id."""
        ...

    def commit_changes(
        self, project: str, repository_id: str, commit_id: str
    ) -> list[dict[str, Any]]:
        """Return the changes a commit made."""
        ...


@dataclass
class Report:
    """What one files load read and wrote."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: dict[str, int] = field(default_factory=dict)
    new: dict[str, int] = field(default_factory=dict)
    counted: int | None = None
    not_counted: list[str] = field(default_factory=list)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def text(report: Report) -> str:
    """Render the report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    lines += [
        "Read: " + ", ".join(f"{k} {v}" for k, v in report.read.items()),
        "New: " + ", ".join(f"{k} {v}" for k, v in report.new.items()),
    ]
    if report.counted is not None:
        lines.append(f"Counted: {report.counted}")
        lines.append("Not counted: " + (", ".join(c[:8] for c in report.not_counted) or "none"))
    return "\n".join(lines)


def _count(db: Any, count: Counter, commits: list[str]) -> tuple[int, list[str]]:
    """Write each commit's line counts and mark it counted; return the count and those missing."""
    missing: list[str] = []
    for commit_id in commits:
        found = count(commit_id)
        if found is None:
            missing.append(commit_id)
            continue
        db.executemany(
            "UPDATE commit_file SET lines_added = ?, lines_removed = ?"
            " WHERE commit_id = ? AND path = ?",
            [(c.added, c.removed, commit_id, path) for path, c in found.items()],
        )
        db.execute("UPDATE commit_scan SET counted = 1 WHERE commit_id = ?", (commit_id,))
    return len(commits) - len(missing), missing


def load(
    settings: settings_module.Settings,
    reader: FileReader,
    folder: Path,
    dry_run: bool,
    count: Counter | None = None,
) -> Report:
    """Read the changed files of each integration branch commit not yet read, and write them.

    With a counter, also read the line counts of each commit read and not yet counted.
    """
    _, project = settings.require_work_tracking()
    repository = settings.require_repository()
    started = _now()
    with store.connect(folder) as db:
        moment.of(db, "code")
        db.execute("BEGIN IMMEDIATE")
        commits = [
            row[0]
            for row in db.execute(
                'SELECT id FROM "commit" WHERE branch = ? AND repository = ? COLLATE NOCASE'
                " AND id NOT IN (SELECT commit_id FROM commit_scan) ORDER BY author_date",
                (settings.integration_branch, repository),
            )
        ]
        total = db.execute(
            'SELECT COUNT(*) FROM "commit" WHERE branch = ? AND repository = ? COLLATE NOCASE',
            (settings.integration_branch, repository),
        ).fetchone()[0]
        repository_id = reader.repository(project, repository)[0] if commits else ""
        files = 0
        for commit_id in commits:
            changes = [
                (str(c["item"]["path"]).lstrip("/"), str(c.get("changeType", "")))
                for c in reader.commit_changes(project, repository_id, commit_id)
                if (c.get("item") or {}).get("gitObjectType") == "blob"
            ]
            db.executemany(
                "INSERT OR IGNORE INTO commit_file (commit_id, path, change) VALUES (?,?,?)",
                [(commit_id, path, change) for path, change in changes],
            )
            db.execute(
                "INSERT INTO commit_scan (commit_id, files, scanned_at) VALUES (?,?,?)",
                (commit_id, len(changes), started),
            )
            files += len(changes)
        counted: int | None = None
        missing: list[str] = []
        if count is not None:
            uncounted = [
                row[0]
                for row in db.execute(
                    'SELECT s.commit_id FROM commit_scan s JOIN "commit" c ON c.id = s.commit_id'
                    " WHERE c.branch = ? AND c.repository = ? COLLATE NOCASE"
                    " AND s.counted IS NOT 1 ORDER BY c.author_date",
                    (settings.integration_branch, repository),
                )
            ]
            counted, missing = _count(db, count, uncounted)
        result = Report(
            LOADER,
            started,
            _now(),
            dry_run,
            read={"commit": total},
            new={"commit_scan": len(commits), "commit_file": files},
            counted=counted,
            not_counted=missing,
        )
        if dry_run:
            db.rollback()
            return result
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (
                LOADER,
                started,
                result.finished,
                json.dumps({"read": result.read, "new": result.new}),
            ),
        )
        db.commit()
    return result


def _counter(settings: settings_module.Settings, token: str) -> Counter | None:
    """Return the counter the clone gives, or None with no clone; raise Failure for a non-clone."""
    if not settings.code_clone:
        return None
    clone = Path(settings.code_clone)
    clone = clone if clone.is_absolute() else settings.folder / clone
    try:
        numstat.check(clone)
    except numstat.NotAClone as error:
        raise Failure(str(error)) from error
    header = "Authorization: Basic " + base64.b64encode(f":{token}".encode()).decode()
    return lambda commit: numstat.counts(clone, commit, header)


def command(settings: settings_module.Settings, dry_run: bool, as_json: bool) -> tuple[int, str]:
    """Run the files load from the command."""
    try:
        collection, _ = settings.require_work_tracking()
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = credentials.secret(settings.token_variable)
    if not token:
        raise Failure(credentials.missing(settings.token_variable))
    count = _counter(settings, token)
    try:
        if workspace_module.store(settings.folder).is_file():
            store.create(settings.folder)
        result = load(settings, Client(collection, token), settings.folder, dry_run, count)
    except (
        CredentialRefused,
        Unreachable,
        ServerError,
        moment.NoLoad,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
    ) as error:
        raise Failure(str(error)) from error
    body = json.dumps(asdict(result), indent=2)
    note = ""
    if not dry_run:
        note = output.keep(settings.output_folder, LOADER, result.started, body)
    code = 1 if result.not_counted else 0
    return code, body if as_json else output.with_note(text(result), note)
