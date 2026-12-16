"""One change with its pull requests, votes, and commits."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.change import listing, rule
from cmkit.errors import Failure
from cmkit.store import store


class NotAChange(Failure):
    """The id is a work item that is not a change; the message says what it walks to."""


class NotInStore(Failure):
    """The id is not in the store."""


@dataclass
class PullRequestView:
    """One pull request tied to the change."""

    id: int
    status: str
    closed_by: str | None
    closed_at: str | None
    bypass_policy: bool
    via: int
    votes: list[tuple[str, int, bool]] = field(default_factory=list)
    commits: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FileChange:
    """One file a change altered, with its latest change and the commit that made it."""

    path: str
    change: str
    commit: str


@dataclass
class Change:
    """The change and what is tied to it."""

    id: int
    kind: str
    title: str
    state: str
    pull_requests: list[PullRequestView] = field(default_factory=list)
    files: list[FileChange] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)


def files_of(db: Any, commits: list[str]) -> tuple[list[FileChange], list[str]]:
    """Return the files the commits on the integration branch altered, and those commits unread.

    Outcomes: a path once, with the change of its latest commit by commit time, sorted by path;
    a renamed file under each path; a commit on the branch whose files the files load has not
    read is listed as unread; a commit not on the branch is left out.
    """
    if not commits:
        return [], []
    marks = ",".join("?" * len(commits))
    on_branch = [
        str(r[0])
        for r in db.execute(
            f'SELECT id FROM "commit" WHERE id IN ({marks}) ORDER BY committer_date, id', commits
        )
    ]
    scanned = {str(r[0]) for r in db.execute("SELECT commit_id FROM commit_scan")}
    latest: dict[str, FileChange] = {}
    for commit in on_branch:
        for path, kind in db.execute(
            "SELECT path, change FROM commit_file WHERE commit_id = ? ORDER BY path", (commit,)
        ):
            latest[str(path)] = FileChange(str(path), str(kind or ""), commit)
    unread = list(dict.fromkeys(c for c in on_branch if c not in scanned))
    return sorted(latest.values(), key=lambda f: f.path), unread


def change(settings: settings_module.Settings, folder: Path, work_item_id: int) -> Change:
    """Return the change with its pull requests, raising NotAChange or NotInStore."""
    with store.connect(folder) as db:
        items, titles, _ = listing.facts(db)
        if work_item_id not in items:
            raise NotInStore(f"Work item {work_item_id} is not in the store")
        kind, _, state = items[work_item_id]
        if rule.walk(work_item_id, items, settings.change_types) != work_item_id:
            walked = rule.walk(work_item_id, items, settings.change_types)
            raise NotAChange(
                f"{work_item_id} is {rule.named(kind)}; its change is {walked or 'none'}"
            )
        prs, brought = listing.pull_requests(db, settings=settings)
        result = Change(work_item_id, kind, titles[work_item_id], state)
        for pr in sorted(prs.values(), key=lambda p: p.id):
            via = next(
                (
                    link
                    for link in pr.links
                    if rule.walk(link, items, settings.change_types) == work_item_id
                ),
                None,
            )
            if via is None:
                continue
            closed_by, closed_at = db.execute(
                "SELECT closed_by, closed_at FROM pull_request WHERE id = ?", (pr.id,)
            ).fetchone()
            votes = [
                (str(r), int(v), bool(q))
                for r, v, q in db.execute(
                    "SELECT reviewer, vote, required FROM pull_request_vote"
                    " WHERE pull_request_id = ? ORDER BY reviewer",
                    (pr.id,),
                )
            ]
            commits = sorted(c for c in brought.get(pr.id, []) if c != pr.merge_commit) + (
                [pr.merge_commit] if pr.merge_commit else []
            )
            result.pull_requests.append(
                PullRequestView(
                    pr.id, pr.status, closed_by, closed_at, pr.bypass_policy, via, votes, commits
                )
            )
        commits = list(dict.fromkeys(c for p in result.pull_requests for c in p.commits))
        result.files, result.unread = files_of(db, commits)
        return result


def text(result: Change) -> str:
    """Render the change for a person."""
    lines = [f"{result.id} {result.kind} {result.state}: {result.title}"]
    for pr in result.pull_requests:
        closed = (
            f", {pr.status} by {pr.closed_by} at {pr.closed_at}"
            if pr.closed_by
            else f", {pr.status}"
        )
        bypass = ", policy bypassed" if pr.bypass_policy else ""
        lines.append(f"Pull request {pr.id} via work item {pr.via}{closed}{bypass}")
        for reviewer, vote, required in pr.votes:
            lines.append(f"  vote {vote} {reviewer}{' (required)' if required else ''}")
        for commit in pr.commits:
            lines.append(f"  commit {commit[:8]}")
    if not any(pr.status == "completed" for pr in result.pull_requests):
        lines.append("No completed pull request is tied to it")
    if result.files:
        lines.append("Files:")
        lines += [f"  {f.change} {f.path} in {f.commit[:8]}" for f in result.files]
    lines += [f"Files not read for commit {c[:8]}; run cm record load files" for c in result.unread]
    return "\n".join(lines)
