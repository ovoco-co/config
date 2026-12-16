"""What the database lacks or states otherwise than the files."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from cmdbkit.records.rows import Rows


@dataclass
class Changes:
    """The rows to add and change, the link lists to replace, and the rows the files lack."""

    added: dict[str, list[str]] = field(default_factory=dict)
    changed: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)
    links: dict[str, list[str]] = field(default_factory=dict)
    unrecorded: dict[str, list[str]] = field(default_factory=dict)
    # each renamed row's new Name, with the Name the database holds it under
    renamed: dict[str, dict[str, str]] = field(default_factory=dict)

    @property
    def empty(self) -> bool:
        """Return whether the load would change no row."""
        return not (self.added or self.changed or self.links or self.renamed)


def _same(first: Any, second: Any) -> bool:
    """Return whether two values are one, as the database's case-insensitive indexes hold them."""
    if isinstance(first, str) and isinstance(second, str):
        return first.casefold().rstrip() == second.casefold().rstrip()
    return bool(first == second)


def _renamed(
    added: list[str],
    unrecorded: list[str],
    rows: Mapping[str, Mapping[str, Any]],
    have: Mapping[str, Mapping[str, Any]],
    identity: Sequence[str],
) -> dict[str, str]:
    """Return each added Name that renames an unrecorded row, with that row's Name.

    Outcomes: an added row is a rename of an unrecorded one whose Name differs from its own only
    in capitals, or whose identity it states whole and equal; each unrecorded row renames once.
    """
    found: dict[str, str] = {}
    left = list(unrecorded)
    for name in added:
        row = rows[name]
        stated = bool(identity) and all(row.get(c) is not None for c in identity)
        old = next(
            (
                o
                for o in left
                if _same(o, name)
                or (stated and all(_same(row.get(c), have[o].get(c)) for c in identity))
            ),
            None,
        )
        if old is not None:
            found[name] = old
            left.remove(old)
    return found


def changes(
    wanted: Rows, held: Rows, identities: Mapping[str, Sequence[str]] | None = None
) -> Changes:
    """Return what the database lacks, or states otherwise than the files, compared by Name.

    Outcomes: a row the files add that renames a row they no longer state, by its Name in other
    capitals or by its identity in `identities`, is a rename of the held row, kept with its id,
    and changed in the values that differ; it is neither added nor removed, so the identity and
    Name indexes meet no second row, and the references to it stand.
    """
    found = Changes()
    for table, rows in wanted.rows.items():
        have = held.rows.get(table, {})
        added = [name for name in rows if name not in have]
        unrecorded = [name for name in have if name not in rows]
        renamed = _renamed(added, unrecorded, rows, have, (identities or {}).get(table, ()))
        added = [name for name in added if name not in renamed]
        unrecorded = [name for name in unrecorded if name not in renamed.values()]
        before = {
            **{n: have[n] for n in rows if n in have},
            **{n: have[o] for n, o in renamed.items()},
        }
        changed = {
            name: {c: v for c, v in row.items() if before[name].get(c) != v}
            for name, row in rows.items()
            if name in before
        }
        changed = {name: columns for name, columns in changed.items() if columns}
        if renamed:
            found.renamed[table] = renamed
        if added:
            found.added[table] = added
        if changed:
            found.changed[table] = changed
        if unrecorded:
            found.unrecorded[table] = unrecorded
    for link, sources in wanted.links.items():
        have_links = held.links.get(link, {})
        differ = [
            source for source, targets in sources.items() if have_links.get(source, []) != targets
        ]
        if differ:
            found.links[link] = differ
    return found
