"""The rule: a commit's change through its pull request's links."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum

Items = dict[int, tuple[str, int | None, str]]
Approvals = dict[int, tuple[str, str]]
WALK_LIMIT = 20
FEATURE = "Feature"
BUG = "Bug"


@dataclass
class PullRequest:
    """What the rule needs of one pull request."""

    id: int
    status: str
    merge_commit: str | None
    bypass_policy: bool
    links: list[int] = field(default_factory=list)


class Status(StrEnum):
    """The statuses the rule gives a commit; each is equal to its text."""

    UNAUTHORIZED = "unauthorized"
    AUTHORIZED = "authorized"
    BYPASSED = "bypassed"
    UNAPPROVED = "unapproved"
    UNLINKED = "unlinked"


@dataclass
class Result:
    """What the rule says of one commit."""

    status: Status
    pull_request: int | None = None
    change: int | None = None


def named(kind: str) -> str:
    """Return the work item type with its article, as "a Bug", "an Epic", or "a User Story"."""
    vowel = kind[:1] in {"A", "E", "I", "O", "U"} and not kind.startswith("Us")
    return f"{'an' if vowel else 'a'} {kind}"


def walk(work_item_id: int, items: Items, kinds: Sequence[str]) -> int | None:
    """Walk up the parents to a work item of a change type or a parentless Bug; else None."""
    current = work_item_id
    for _ in range(WALK_LIMIT):
        item = items.get(current)
        if item is None:
            return None
        kind, parent, _ = item
        if kind in kinds or (kind == BUG and parent is None):
            return current
        if parent is None:
            return None
        current = parent
    return None


def tie(prs: dict[int, PullRequest], brought: dict[int, list[str]]) -> dict[str, list[int]]:
    """Return commit id to the completed pull requests that tie it."""
    ties: dict[str, list[int]] = {}
    for pr in prs.values():
        if pr.status != "completed":
            continue
        commits = ([pr.merge_commit] if pr.merge_commit else []) + brought.get(pr.id, [])
        for commit in commits:
            ties.setdefault(commit, [])
            if pr.id not in ties[commit]:
                ties[commit].append(pr.id)
    return ties


def changes_of(pr: PullRequest, items: Items, kinds: Sequence[str]) -> list[int]:
    """Return the changes the pull request's links walk to, without repeats."""
    found: list[int] = []
    for link in pr.links:
        change = walk(link, items, kinds)
        if change is not None and change not in found:
            found.append(change)
    return found


def status(
    prs: list[PullRequest], items: Items, approvals: Approvals, kinds: Sequence[str]
) -> Result:
    """Return a commit's status: unauthorized, authorized, bypassed, unapproved, or unlinked."""
    completed = [pr for pr in prs if pr.status == "completed"]
    if not completed:
        return Result(Status.UNAUTHORIZED)
    found: list[tuple[PullRequest, int]] = []
    for pr in completed:
        for change in changes_of(pr, items, kinds):
            found.append((pr, change))
    for pr, change in found:
        if change in approvals:
            return Result(Status.AUTHORIZED, pr.id, change)
    for pr in completed:
        if pr.bypass_policy:
            first = next((c for p, c in found if p.id == pr.id), None)
            return Result(Status.BYPASSED, pr.id, first)
    if found:
        pr, change = found[0]
        return Result(Status.UNAPPROVED, pr.id, change)
    return Result(Status.UNLINKED, completed[0].id, None)
