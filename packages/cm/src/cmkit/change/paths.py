"""Each work item's iteration and area paths, as of its latest revision."""

from collections.abc import Sequence
from typing import Any

from cmkit.change import rule
from cmkit.errors import Failure


class UnknownIteration(Failure):
    """No work item is in the iteration path given."""


def iterations(db: Any) -> dict[int, str | None]:
    """Return each work item's iteration path as of its latest revision."""
    return {
        int(item_id): path
        for item_id, path in db.execute(
            "SELECT w.id, w.iteration_path FROM work_item w"
            " WHERE w.rev = (SELECT MAX(rev) FROM work_item WHERE id = w.id)"
        )
    }


def areas(db: Any) -> dict[int, str | None]:
    """Return each work item's area path as of its latest revision."""
    return {
        int(item_id): path
        for item_id, path in db.execute(
            "SELECT w.id, w.area_path FROM work_item w"
            " WHERE w.rev = (SELECT MAX(rev) FROM work_item WHERE id = w.id)"
        )
    }


def under(path: str | None, iteration: str) -> bool:
    """Return whether an iteration path is the iteration or one below it, ignoring capitals.

    Outcomes: the same path, or one that goes on from it after a backslash, is under it; a path
    that only starts with the same letters, or no path, is not.
    """
    if not path:
        return False
    have, wanted = path.casefold(), iteration.casefold().rstrip("\\")
    return have == wanted or have.startswith(wanted + "\\")


def planned_changes(
    items: rule.Items, paths: dict[int, str | None], iteration: str, kinds: Sequence[str]
) -> list[int]:
    """Return the ids of the changes planned for the iteration, in id order."""
    return [
        change
        for change in sorted(items)
        if rule.walk(change, items, kinds) == change and under(paths.get(change), iteration)
    ]


def known(paths: dict[int, str | None], iteration: str) -> None:
    """Raise UnknownIteration where no work item's iteration path is under the iteration."""
    if not any(under(path, iteration) for path in paths.values()):
        raise UnknownIteration(
            f"No work item is in the iteration {iteration}; give the path as the server shows"
            " it, the project's name then each level after a backslash"
        )
