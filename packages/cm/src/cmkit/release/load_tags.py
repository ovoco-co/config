"""The tags loader, which reads each repository's tags and the commits each tag reaches."""

import json
import re
import subprocess
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from cmkit import output, signin
from cmkit import settings as settings_module
from cmkit.ado import CredentialRefused, MissingToken, ServerError, Unreachable, clients_of
from cmkit.change import listing
from cmkit.change.rule import PullRequest
from cmkit.database import records
from cmkit.database.tags import Tag, WorkItemRelease
from cmkit.errors import Failure
from cmkit.release import history

__all__ = ["Report", "TagReader", "command", "load", "text"]

LOADER = "tags"
PREFIX = "refs/tags/"


class TagReader(Protocol):
    """What the tags loader needs from the server."""

    def repository(self, project: str, name: str) -> tuple[str, str]:
        """Return the repository id and the project id."""
        ...

    def tags(self, project: str, repository_id: str) -> list[dict[str, Any]]:
        """Return every tag ref with its peeled id."""
        ...

    def annotated_tag(self, project: str, repository_id: str, object_id: str) -> dict[str, Any]:
        """Return an annotated tag."""
        ...

    def tag_commits(self, project: str, repository_id: str, tag: str) -> list[dict[str, Any]]:
        """Return the commits the tag reaches."""
        ...


@dataclass
class Report:
    """What one tag load read, wrote, and found to flag."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: dict[str, int] = field(default_factory=dict)
    new: dict[str, int] = field(default_factory=dict)
    moved: list[str] = field(default_factory=list)
    absent: list[str] = field(default_factory=list)
    closed_moved: list[str] = field(default_factory=list)
    inside: list[str] = field(default_factory=list)

    def flagged(self) -> bool:
        """Return whether a tag moved, is absent from the server, or a closed release's moved."""
        return bool(self.moved or self.absent or self.closed_moved)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _names(names: list[str]) -> str:
    return ", ".join(names) or "none"


def text(report: Report) -> str:
    """Render the report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    lines += [
        "Read: " + ", ".join(f"{k} {v}" for k, v in report.read.items()),
        "New: " + ", ".join(f"{k} {v}" for k, v in report.new.items()),
        f"Moved tags: {_names(report.moved)}",
        f"Tags inside an earlier release: {_names(report.inside)}",
        f"Absent from the server: {_names(report.absent)}",
    ]
    if report.closed_moved:
        lines.append(f"Closed releases whose tag moved: {_names(report.closed_moved)}")
    return "\n".join(lines)


ZONE = re.compile(r"(Z|[+-]\d\d:\d\d)$")


def inside_earlier(
    added: list[str], reach: history.Reach, marks: dict[str, str], times: history.Made
) -> list[tuple[str, str]]:
    """Return each tag the load added whose commit another tag holds, with that tag.

    Outcomes: a tag already in the store that holds the commit names the added tag; a tag the
    same load added names it only where it was made before, since a later release holding an
    earlier one's commit is ordinary history; the holder with fewest commits is named.
    """
    new = set(added)
    found = []
    for tag in sorted(new):
        holding = [
            other
            for other in reach
            if other != tag
            and marks.get(tag) in reach[other]
            and (other not in new or history.earlier(other, tag, times) is True)
        ]
        if holding:
            found.append((tag, min(holding, key=lambda other: (len(reach[other]), other))))
    return found


def zoned(at: str | None) -> bool:
    """Return whether a time names its zone, as `Z` or an offset."""
    return bool(at and ZONE.search(at))


def _in_utc(text: str) -> str:
    return datetime.fromisoformat(text).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def tagger_time(at: str | None, clone: Path | None, name: str) -> str | None:
    """Return a tagger's time in UTC with `Z`.

    The server gives an annotated tag's time in the tagger's local time with no zone. The clone,
    where there is one that has the tag, gives its offset; without it the time is kept as given.
    """
    if not at or zoned(at):
        return _in_utc(at) if at else at
    if clone is None:
        return at
    try:
        found = subprocess.run(
            ["git", "-C", str(clone), "for-each-ref", f"refs/tags/{name}"]
            + ["--format=%(taggerdate:iso-strict)"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return at
    return _in_utc(found) if zoned(found) else at


def _clone(settings: settings_module.Settings) -> Path | None:
    if not settings.code_clone:
        return None
    clone = Path(settings.code_clone)
    return clone if clone.is_absolute() else settings.folder / clone


def deliveries(
    prs: dict[int, PullRequest],
    brought: dict[int, list[str]],
    reach: dict[str, set[str]],
    times: history.Made | None = None,
) -> dict[int, str]:
    """Return the earliest release that delivers each work item a completed pull request links.

    Outcomes: a work item's commits are those its completed pull requests brought, with their
    merge commits; its release is the earliest made of the tags that hold one of them, by
    history.delivering; a work item no tag delivers has none.
    """
    commits: dict[int, set[str]] = {}
    for pr in prs.values():
        if pr.status != "completed":
            continue
        held = set(brought.get(pr.id, [])) | ({pr.merge_commit} if pr.merge_commit else set())
        for item in pr.links:
            commits.setdefault(item, set()).update(held)
    found = {item: history.delivering(held, reach, times) for item, held in commits.items()}
    return {item: tag for item, tag in found.items() if tag}


def _keep_deliveries(settings: settings_module.Settings | None = None) -> None:
    """Replace the delivering releases with those the tags and pull requests give."""
    reach, _ = history.read()
    times = history.made()
    prs, brought = listing.pull_requests(settings=settings)
    held = records.current().tags
    tags = {t.name: (t.repository, t.tagged_at) for t in held.tags()}
    held.replace_releases(
        [
            WorkItemRelease(item, tag, *tags.get(tag, (None, None)))
            for item, tag in sorted(deliveries(prs, brought, reach, times).items())
        ]
    )


def load(
    settings: settings_module.Settings, readers: Callable[[str], TagReader], dry_run: bool
) -> Report:
    """Read each repository's tags, and write each tag once with the commits it reaches.

    Outcomes: a tag the store lacks is written with its commits; a stored tag on the same
    commit is kept as it is, and its commits are not read again; a tag on another commit is
    replaced and named moved; a tag stored under one repository the settings file names and
    read from another is named moved and is not counted among the tags added; a tag stored
    under a repository the settings file does not name, read on the same commit, is written
    under the repository it was read from, and is neither named moved nor counted; a tag absent
    from the server is named and taken out of the store; a tag name two repositories have is
    refused before the load writes anything.
    """
    _, default = settings.require_work_tracking()
    settings.require_repository()
    started = _now()
    read = []
    owners: dict[str, str] = {}
    marks: dict[str, str] = {}

    def where(name: str) -> str:
        return name if len(settings.projects()) < 2 else f"{name} of {settings.project_of(name)}"

    for repository, _ in settings.repositories():
        project = settings.project_of(repository) or default
        reader = readers(repository)
        repository_id, _ = reader.repository(project, repository)
        refs = reader.tags(project, repository_id)
        for ref in refs:
            name = str(ref.get("name", "")).removeprefix(PREFIX)
            if name in owners:
                raise Failure(
                    f"The tag {name} is in {where(owners[name])} and in {where(repository)};"
                    " give the tag a name no other repository has"
                )
            owners[name] = repository
            marks[name] = str(ref.get("peeledObjectId") or ref.get("objectId"))
        read.append((repository, repository_id, refs))
    named = len(read) > 1
    counted = {f"tag in {name}" if named else "tag": len(refs) for name, _, refs in read}
    result = Report(LOADER, started, started, dry_run, read=counted)
    session = records.current()
    held = session.tags
    for repository, _, _ in read:
        held.respell(repository)
    stored = {tag.name: (tag.repository, tag.commit_id) for tag in held.tags()}
    for name, repository in owners.items():
        if name not in stored or stored[name][0] == repository:
            continue
        was, commit = stored[name]
        if settings.branch_of(was or "") is None and commit == marks[name]:
            held.move(name, repository)
        else:
            result.moved.append(name)
            held.remove(name)
    tags = commits = 0
    written: list[str] = []
    for repository, repository_id, refs in read:
        clone = _clone(settings.as_code(repository))
        project = settings.project_of(repository) or default
        added, reached = _write(
            readers(repository),
            project,
            repository,
            repository_id,
            refs,
            result,
            clone,
            started,
            written,
        )
        tags += added
        commits += reached
    result.new = {"tag": tags, "tag_commit": commits}
    reach, stored_marks = history.read()
    result.inside = [
        f"{tag} in {holder}"
        for tag, holder in inside_earlier(written, reach, stored_marks, history.made())
    ]
    result.closed_moved = _closed_moved([name for name, _, _ in read], marks)
    _keep_deliveries(settings)
    result.finished = _now()
    if dry_run:
        session.rollback()
        return result
    session.load_runs.record(
        LOADER, started, result.finished, {"read": result.read, "new": result.new}
    )
    session.commit()
    return result


def _closed_moved(repositories: list[str], marks: dict[str, str]) -> list[str]:
    """Return the closed releases, not withdrawn, whose tag marks another commit on the server.

    Outcomes: only the closes of the repositories the load read, so another team's release of
    the same tag name in the CM database is not compared.
    """
    held = records.current().closed_releases
    found = {
        c.tag: c.commit_id
        for repository in repositories
        for c in held.in_repository(repository)
        if not c.withdrawn_at
    }
    return sorted(tag for tag, commit in found.items() if marks.get(tag, commit) != commit)


def _write(
    reader: TagReader,
    project: str,
    repository: str,
    repository_id: str,
    refs: list[dict[str, Any]],
    result: Report,
    clone: Path | None = None,
    loaded: str | None = None,
    written: list[str] | None = None,
) -> tuple[int, int]:
    """Write one repository's tags, name each moved and absent tag, and return the counts.

    Outcomes: each tag written gets `loaded` as its first_loaded_at, apart from the tags of a
    repository the store has no tag of yet, whose first load reads every tag at once; each
    tag written is added to `written`.
    """
    held = records.current().tags
    stored = {
        t.name: t.commit_id for t in held.tags() if t.repository.casefold() == repository.casefold()
    }
    first_load = not stored
    tags = commits = 0
    for ref in refs:
        name = str(ref.get("name", "")).removeprefix(PREFIX)
        commit = str(ref.get("peeledObjectId") or ref.get("objectId"))
        if stored.get(name) == commit:
            continue
        if name in stored:
            result.moved.append(name)
            held.remove(name)
        elif name not in result.moved:
            tags += 1
        reached = reader.tag_commits(project, repository_id, name)
        by = (ref.get("creator") or {}).get("displayName")
        at = next(
            ((c.get("committer") or {}).get("date") for c in reached if c["commitId"] == commit),
            None,
        )
        message = None
        annotated = bool(ref.get("peeledObjectId"))
        if annotated:
            tag = reader.annotated_tag(project, repository_id, str(ref["objectId"]))
            tagger = tag.get("taggedBy") or {}
            by, at, message = (
                tagger.get("name") or by,
                tagger_time(tagger.get("date"), clone, name) or at,
                tag.get("message"),
            )
        commits += held.put(
            Tag(
                name,
                repository,
                commit,
                1 if annotated else 0,
                by,
                at,
                message,
                None if first_load else loaded,
            ),
            [str(c["commitId"]) for c in reached],
        )
        if written is not None:
            written.append(name)
    seen = {str(r.get("name", "")).removeprefix(PREFIX) for r in refs}
    absent = sorted(name for name in stored if name not in seen)
    result.absent = sorted([*result.absent, *absent])
    for name in absent:
        held.remove(name)
    return tags, commits


def command(settings: settings_module.Settings, dry_run: bool, as_json: bool) -> tuple[int, str]:
    """Run the tag load from the command, and exit 1 when a tag moved or is absent."""
    try:
        settings.require_work_tracking()
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    try:
        result = load(
            settings,
            clients_of(
                settings.server_of,
                lambda variable: signin.token(settings.auth, variable),
                signin.bearer(settings.auth),
            ),
            dry_run,
        )
    except MissingToken as error:
        raise Failure(signin.missing(settings.auth, str(error))) from error
    except (CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error
    body = json.dumps(asdict(result), indent=2)
    note = ""
    if not dry_run:
        note = output.keep(settings.output_folder, LOADER, result.started, body)
    return (1 if result.flagged() else 0), body if as_json else output.with_note(text(result), note)
