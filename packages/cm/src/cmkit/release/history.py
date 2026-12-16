"""The earlier release of a tag and the commits a release adds."""

from datetime import UTC, datetime
from functools import reduce
from typing import Any

from cmkit.api import moment
from cmkit.errors import Failure

Reach = dict[str, set[str]]
Made = dict[str, str | None]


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


def made(db: Any) -> Made:
    """Return when each tag was made: its tagger's time, or a lightweight tag's first load.

    Outcomes: a lightweight tag's own time is its commit's, so its first load stands for it; a
    tag the load read in its repository's first tag load, or a store before the field, has none.
    """
    columns = {r[1] for r in db.execute("PRAGMA table_info(tag)")}
    first = "first_loaded_at" if "first_loaded_at" in columns else "NULL"
    return {
        str(name): (str(at) if at else None) if annotated else (str(loaded) if loaded else None)
        for name, annotated, at, loaded in db.execute(
            f"SELECT name, annotated, tagged_at, {first} FROM tag"
        )
    }


def _utc(at: str | None) -> datetime | None:
    """Return a time in UTC to the second, reading one with no zone as UTC; None for none."""
    if not at:
        return None
    try:
        when = datetime.fromisoformat(at)
    except ValueError:
        return None
    when = when.replace(tzinfo=UTC) if when.tzinfo is None else when.astimezone(UTC)
    return when.replace(microsecond=0)


def earlier(first: str, second: str, times: Made) -> bool | None:
    """Say whether the first tag was made before the second.

    Outcomes: True or False from the two times in UTC; None where either has no time or both
    were made in the same second, so history alone decides between them.
    """
    one, two = _utc(times.get(first)), _utc(times.get(second))
    if one is None or two is None or one == two:
        return None
    return one < two


def previous(
    tag: str, reach: Reach, marks: dict[str, str], times: Made | None = None
) -> str | None:
    """Return the nearest earlier tag the tag reaches, made before it, or None.

    Outcomes: the tag with the most commits among those whose marked commit this tag reaches,
    whose commits are fewer, and that were not made after it; with no times, history alone.
    """
    mine = reach[tag]
    inside = [
        other
        for other in reach
        if other != tag
        and marks.get(other) in mine
        and len(reach[other]) < len(mine)
        and (times is None or earlier(other, tag, times) is not False)
    ]
    return max(inside, key=lambda other: (len(reach[other]), other), default=None)


def inside(tag: str, reach: Reach, marks: dict[str, str], times: Made) -> str | None:
    """Return a tag made before this one that holds its commit, the one with fewest commits."""
    holding = [
        other
        for other in reach
        if other != tag and marks.get(tag) in reach[other] and earlier(other, tag, times) is True
    ]
    return min(holding, key=lambda other: (len(reach[other]), other), default=None)


def added(tag: str, since: str | None, reach: Reach) -> set[str]:
    """Return the commits the tag reaches that the earlier tag does not; raises NoTag."""
    for name in (tag, since):
        if name is not None and name not in reach:
            raise NoTag(f"Tag {name} is not in the store; run cm record load tags")
    if since is not None and (since == tag or not reach[since] <= reach[tag]):
        raise NoTag(f"{since} is not a release {tag} builds on")
    if since is not None and reach[since] == reach[tag]:
        raise NoTag(f"{since} marks the commit {tag} marks, so the release adds no commit to it")
    return reach[tag] - (reach[since] if since else set())


def as_of(db: Any, loads: tuple[str, ...]) -> str:
    """Return the earliest of the loads' latest finish times; raises NoLoad for the tags first."""
    return min(moment.of(db, loader) for loader in loads)


def delivering(commits: set[str], reach: Reach, times: Made | None = None) -> str | None:
    """Return the earliest tag that holds one of the commits, or None.

    Outcomes: of the tags that reach one of the commits, the earliest made; where the times say
    nothing between two, the one that reaches the fewest, the name breaking a tie; None when no
    tag reaches any of them.
    """
    holding = sorted(tag for tag, reached in reach.items() if reached & commits)
    if not holding:
        return None

    def first(one: str, two: str) -> str:
        before = earlier(one, two, times) if times is not None else None
        if before is None:
            return min(one, two, key=lambda tag: (len(reach[tag]), tag))
        return one if before else two

    return reduce(first, holding)
