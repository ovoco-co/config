"""The files loader: the files each integration branch commit changed."""

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from cmkit import output, signin
from cmkit import settings as settings_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.api import moment
from cmkit.database import records
from cmkit.database.code import CommitFile, CommitScan
from cmkit.database.excerpt_marks import collection_of
from cmkit.errors import Failure
from cmkit.record import numstat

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


def _count(count: Counter, commits: list[str]) -> tuple[int, list[str]]:
    """Write each commit's line counts and mark it counted; return the count and those missing."""
    code = records.current().code
    missing: list[str] = []
    for commit_id in commits:
        found = count(commit_id)
        if found is None:
            missing.append(commit_id)
            continue
        code.count_lines(commit_id, {path: (c.added, c.removed) for path, c in found.items()})
    return len(commits) - len(missing), missing


def load(
    settings: settings_module.Settings,
    reader: FileReader,
    dry_run: bool,
    count: Counter | None = None,
) -> Report:
    """Read the changed files of each integration branch commit not yet read, and write them.

    With a counter, also read the line counts of each commit read and not yet counted.
    """
    _, default = settings.require_work_tracking()
    repository = settings.require_repository()
    project = settings.project_of(repository) or default
    started = _now()
    session = records.current()
    # the repository's files are kept with its commits, under its own collection
    code = session.code_in(collection_of(settings.server_of(repository)[0]))
    moment.of("code")
    on_branch = sorted(
        code.commits(repository, settings.integration_branch),
        key=lambda c: (c.author_date or "", c.id),
    )
    scanned = {s.commit_id for s in code.scans()}
    commits = [c.id for c in on_branch if c.id not in scanned]
    total = len(on_branch)
    repository_id = reader.repository(project, repository)[0] if commits else ""
    files = 0
    for commit_id in commits:
        changes = [
            (str(c["item"]["path"]).lstrip("/"), str(c.get("changeType", "")))
            for c in reader.commit_changes(project, repository_id, commit_id)
            if (c.get("item") or {}).get("gitObjectType") == "blob"
        ]
        code.add_files(
            CommitScan(commit_id, len(changes), started),
            [CommitFile(commit_id, path, change) for path, change in changes],
        )
        files += len(changes)
    counted: int | None = None
    missing: list[str] = []
    if count is not None:
        uncounted_scans = {s.commit_id for s in code.scans() if s.counted != 1}
        uncounted = [c.id for c in on_branch if c.id in uncounted_scans]
        counted, missing = _count(count, uncounted)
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
        session.rollback()
        return result
    session.load_runs.record(
        LOADER, started, result.finished, {"read": result.read, "new": result.new}
    )
    session.commit()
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
    header = signin.git_header(settings.auth, token)
    return lambda commit: numstat.counts(clone, commit, header)


def command(settings: settings_module.Settings, dry_run: bool, as_json: bool) -> tuple[int, str]:
    """Run the files load from the command."""
    try:
        settings.require_work_tracking()
        repository = settings.require_repository()
        collection, variable = settings.server_of(repository)
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = signin.token(settings.auth, variable)
    if not token:
        raise Failure(signin.missing(settings.auth, variable))
    count = _counter(settings, token)
    try:
        result = load(
            settings, Client(collection, token, bearer=signin.bearer(settings.auth)), dry_run, count
        )
    except (
        CredentialRefused,
        Unreachable,
        ServerError,
        moment.NoLoad,
    ) as error:
        raise Failure(str(error)) from error
    body = json.dumps(asdict(result), indent=2)
    note = ""
    if not dry_run:
        note = output.keep(settings.output_folder, LOADER, result.started, body)
    code = 1 if result.not_counted else 0
    return code, body if as_json else output.with_note(text(result), note)
