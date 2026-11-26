"""The earlier release of a tag and the commits a release adds."""

from typing import Any

from cmkit.api import moment
from cmkit.errors import Failure

Reach = dict[str, set[str]]


class NoTag(Failure):
    """The tag is not in the store."""


def read(db: Any) -> tuple[Reach, dict[str, str]]:
    """Return the commits each tag reaches and the commit each tag marks."""
    marks = {
        str(name): str(commit) for name, commit in db.execute("SELECT name, commit_id FROM tag")
    }
    reach: Reach = {name: set() for name in marks}
    for tag, commit in db.execute("SELECT tag, commit_id FROM tag_commit"):
        reach.setdefault(str(tag), set()).add(str(commit))
    return reach, marks


def previous(tag: str, reach: Reach, marks: dict[str, str]) -> str | None:
    """Return the nearest earlier tag the tag reaches, or None.

    Outcomes: the tag with the most commits among those whose marked commit this tag reaches
    and whose commits are fewer; None when there is no such tag.
    """
    mine = reach[tag]
    inside = [
        other
        for other in reach
        if other != tag and marks.get(other) in mine and len(reach[other]) < len(mine)
    ]
    return max(inside, key=lambda other: (len(reach[other]), other), default=None)


def added(tag: str, since: str | None, reach: Reach) -> set[str]:
    """Return the commits the tag reaches that the earlier tag does not; raises NoTag."""
    for name in (tag, since):
        if name is not None and name not in reach:
            raise NoTag(f"Tag {name} is not in the store; run cm record load tags")
    if since is not None and (since == tag or not reach[since] <= reach[tag]):
        raise NoTag(f"{since} is not an earlier release of {tag}")
    if since is not None and reach[since] == reach[tag]:
        raise NoTag(f"{since} marks the commit {tag} marks, so the release adds no commit to it")
    return reach[tag] - (reach[since] if since else set())


def as_of(db: Any, loads: tuple[str, ...]) -> str:
    """Return the earliest of the loads' latest finish times; raises NoLoad for the tags first."""
    return min(moment.of(db, loader) for loader in loads)


def delivering(commits: set[str], reach: Reach) -> str | None:
    """Return the earliest tag that holds one of the commits, or None.

    Outcomes: of the tags that reach one of the commits, the one that reaches the fewest, the
    name breaking a tie; None when no tag reaches any of them.
    """
    holding = [tag for tag, reached in reach.items() if reached & commits]
    return min(holding, key=lambda tag: (len(reach[tag]), tag), default=None)
