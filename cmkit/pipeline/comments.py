"""The findings of a pull request's check, posted as comments on the pull request."""

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Protocol

__all__ = ["Finding", "Post", "body", "identity", "markers", "plan", "post"]

MARKER = re.compile(r"<!-- cm-finding:([0-9a-f]{16}) -->")


@dataclass(frozen=True)
class Finding:
    """One finding: the step that found it, its file and the step's key, its line, and its text."""

    step: str
    path: str
    key: str
    line: int
    message: str
    fix: str


@dataclass(frozen=True)
class Post:
    """One comment to post: its text, and its file and line where it is anchored to one."""

    content: str
    path: str | None = None
    line: int | None = None


def identity(finding: Finding) -> str:
    """Return a finding's identity: a digest of its step, file, and key, without its line."""
    text = "\n".join((finding.step, finding.path, finding.key))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def body(finding: Finding) -> str:
    """Return a finding's comment: what it found, what to fix, and its identity as a marker."""
    return f"{finding.message}\n\n{finding.fix}\n\n<!-- cm-finding:{identity(finding)} -->"


def markers(thread: dict[str, Any]) -> set[str]:
    """Return the identities the comments of a thread end with."""
    return {
        found
        for comment in thread.get("comments") or []
        for found in MARKER.findall(str(comment.get("content") or ""))
    }


def plan(
    findings: list[Finding], threads: list[dict[str, Any]], changed: set[str], limit: int
) -> list[Post]:
    """Return the comments to post for the findings, by the rules of the pull request's comments.

    Outcomes: a finding with a thread already, active or closed, is not posted; one in a file
    the pull request changes is anchored to its line; one elsewhere names its file; past the
    limit, one more comment gives the count of the findings left out.
    """
    posted = set().union(*(markers(t) for t in threads)) if threads else set()
    new = [f for f in findings if identity(f) not in posted]
    posts: list[Post] = []
    for finding in new[:limit]:
        if finding.path and finding.path in changed and finding.line > 0:
            posts.append(Post(body(finding), "/" + finding.path.lstrip("/"), finding.line))
        elif finding.path:
            posts.append(Post(f"In {finding.path}: {body(finding)}"))
        else:
            posts.append(Post(body(finding)))
    left = len(new) - limit
    if left > 0:
        posts.append(
            Post(f"{left} more findings are left out here. The build's evidence lists each one.")
        )
    return posts


class Threads(Protocol):
    """The pull request calls the comments make."""

    def finding_threads(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]: ...

    def post_thread(
        self,
        project: str,
        repository_id: str,
        pr: int,
        content: str,
        path: str | None,
        line: int | None,
    ) -> None: ...


def post(
    server: Threads,
    project: str,
    repository_id: str,
    pr: int,
    findings: list[Finding],
    changed: set[str],
    limit: int,
) -> int:
    """Post the findings the pull request lacks, and return how many comments were posted."""
    threads = server.finding_threads(project, repository_id, pr)
    planned = plan(findings, threads, changed, limit)
    for one in planned:
        server.post_thread(project, repository_id, pr, one.content, one.path, one.line)
    return len(planned)
