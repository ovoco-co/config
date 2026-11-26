"""What the database lacks or states otherwise than the files."""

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

    @property
    def empty(self) -> bool:
        """Return whether the load would change no row."""
        return not (self.added or self.changed or self.links)


def changes(wanted: Rows, held: Rows) -> Changes:
    """Return what the database lacks, or states otherwise than the files, compared by Name."""
    found = Changes()
    for table, rows in wanted.rows.items():
        have = held.rows.get(table, {})
        added = [name for name in rows if name not in have]
        changed = {
            name: {c: v for c, v in row.items() if have[name].get(c) != v}
            for name, row in rows.items()
            if name in have
        }
        changed = {name: columns for name, columns in changed.items() if columns}
        unrecorded = [name for name in have if name not in rows]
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
