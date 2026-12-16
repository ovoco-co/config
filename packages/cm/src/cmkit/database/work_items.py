"""Work item facts: the port, its records, and the in-memory adapter.

The work item load reads Azure DevOps and keeps each revision of each work item, each change of
state with who made it, the values of the fields the settings name, the category of each
state, and the project's iterations. The readers ask for the latest revision of each item and
the like. Every fact is kept for its collection, since work item numbers are unique only within
one; the port is opened for one collection and answers for it alone.

`MemoryWorkItems` holds the facts for the length of one command: a build loads into it, and the
unit tests use it. `SqlServerWorkItems` (in `work_items_sqlserver`) keeps them in the CM
database's facts schema.
"""

from dataclasses import dataclass, replace
from typing import Protocol


@dataclass(frozen=True)
class Revision:
    """One revision of a work item, with the values the kit reads of it."""

    id: int
    rev: int
    type: str | None = None
    title: str | None = None
    state: str | None = None
    parent_id: int | None = None
    created: str | None = None
    changed: str | None = None
    iteration_path: str | None = None
    area_path: str | None = None
    story_points: float | None = None
    severity: str | None = None
    state_category: str | None = None
    planned_increment: str | None = None
    change_type: str | None = None
    cause: str | None = None
    board_priority: str | None = None
    found_in_release: str | None = None
    duplicate_of: int | None = None


# The values a reload fills on revisions already kept, in this order.
FILLED = (
    "area_path",
    "story_points",
    "severity",
    "state_category",
    "planned_increment",
    "change_type",
    "cause",
    "board_priority",
    "found_in_release",
    "duplicate_of",
)


@dataclass(frozen=True)
class StateChange:
    """A revision at which a work item's state changed, with who changed it."""

    work_item_id: int
    rev: int
    state: str | None = None
    changed_by: str | None = None
    changed_at: str | None = None
    changed_account: str | None = None


@dataclass(frozen=True)
class FieldValue:
    """The value of one named field of a work item, as of a revision."""

    work_item_id: int
    field: str
    value: str
    rev: int | None = None


@dataclass(frozen=True)
class Iteration:
    """An iteration of the project, by its path, with its days."""

    path: str
    start: str | None = None
    finish: str | None = None


class WorkItems(Protocol):
    """The work item facts of one collection: what the load writes and the readers ask."""

    def revisions(self) -> list[Revision]:
        """Return every revision kept, by item and revision."""
        ...

    def latest(self) -> list[Revision]:
        """Return each item's latest revision, by item."""
        ...

    def states(self) -> list[StateChange]:
        """Return every change of state kept, by item and revision."""
        ...

    def fields(self, name: str | None = None) -> list[FieldValue]:
        """Return the field values kept, of one field where a name is given, by item."""
        ...

    def categories(self) -> dict[tuple[str, str], str]:
        """Return the category of each state of each work item type."""
        ...

    def iterations(self) -> list[Iteration]:
        """Return the iterations, by path."""
        ...

    def add(self, revisions: list[Revision], states: list[StateChange]) -> None:
        """Keep the revisions and changes of state not kept already."""
        ...

    def fill(self, revisions: list[Revision], states: list[StateChange]) -> tuple[int, int]:
        """Fill kept revisions' values and states' accounts from a reload; return the counts.

        A revision kept takes the reload's values of `FILLED` where they differ; a change of
        state kept with no account takes the reload's.
        """
        ...

    def fill_iteration_paths(self, latest: dict[tuple[int, int], str]) -> None:
        """Give each kept revision with no iteration path the path the listing gives it."""
        ...

    def replace_fields(self, names: list[str], items: set[int], values: list[FieldValue]) -> None:
        """Make the named fields' values of the items those given."""
        ...

    def put_categories(self, categories: dict[tuple[str, str], str]) -> None:
        """Keep each state's category, in place of one held."""
        ...

    def replace_iterations(self, project: str, iterations: list[Iteration]) -> None:
        """Make the project's iterations those given: the project's path and those under it."""
        ...


def under(path: str | None, project: str) -> bool:
    """Return whether the path is the project's or under it, in any capitals."""
    if not path:
        return False
    folded, top = path.casefold(), project.casefold()
    return folded == top or folded.startswith(top + "\\")


class MemoryWorkItems:
    """The work item facts held for one command: a build's, and the unit tests'."""

    def __init__(self) -> None:
        """Hold no facts yet."""
        self.held_revisions: dict[tuple[int, int], Revision] = {}
        self.held_states: dict[tuple[int, int], StateChange] = {}
        self.held_fields: dict[tuple[int, str], FieldValue] = {}
        self.held_categories: dict[tuple[str, str], str] = {}
        self.held_iterations: dict[str, Iteration] = {}

    def revisions(self) -> list[Revision]:
        """Return every revision kept, by item and revision."""
        return [self.held_revisions[k] for k in sorted(self.held_revisions)]

    def latest(self) -> list[Revision]:
        """Return each item's latest revision, by item."""
        found: dict[int, Revision] = {}
        for revision in self.revisions():
            found[revision.id] = revision
        return [found[k] for k in sorted(found)]

    def states(self) -> list[StateChange]:
        """Return every change of state kept, by item and revision."""
        return [self.held_states[k] for k in sorted(self.held_states)]

    def fields(self, name: str | None = None) -> list[FieldValue]:
        """Return the field values kept, of one field where a name is given, by item."""
        return [v for k, v in sorted(self.held_fields.items()) if name is None or v.field == name]

    def categories(self) -> dict[tuple[str, str], str]:
        """Return the category of each state of each work item type."""
        return dict(self.held_categories)

    def iterations(self) -> list[Iteration]:
        """Return the iterations, by path."""
        return [self.held_iterations[k] for k in sorted(self.held_iterations)]

    def add(self, revisions: list[Revision], states: list[StateChange]) -> None:
        """Keep the revisions and changes of state not kept already."""
        for revision in revisions:
            self.held_revisions.setdefault((revision.id, revision.rev), revision)
        for state in states:
            self.held_states.setdefault((state.work_item_id, state.rev), state)

    def fill(self, revisions: list[Revision], states: list[StateChange]) -> tuple[int, int]:
        """Fill kept revisions' values and states' accounts from a reload; return the counts."""
        filled = accounts = 0
        for revision in revisions:
            kept = self.held_revisions.get((revision.id, revision.rev))
            if kept is None:
                continue
            values = {name: getattr(revision, name) for name in FILLED}
            if any(getattr(kept, name) != value for name, value in values.items()):
                self.held_revisions[(revision.id, revision.rev)] = replace(kept, **values)
                filled += 1
        for state in states:
            had = self.held_states.get((state.work_item_id, state.rev))
            if had is not None and not had.changed_account and state.changed_account:
                key = (state.work_item_id, state.rev)
                self.held_states[key] = replace(had, changed_account=state.changed_account)
                accounts += 1
        return filled, accounts

    def fill_iteration_paths(self, latest: dict[tuple[int, int], str]) -> None:
        """Give each kept revision with no iteration path the path the listing gives it."""
        for key, path in latest.items():
            kept = self.held_revisions.get(key)
            if kept is not None and kept.iteration_path is None:
                self.held_revisions[key] = replace(kept, iteration_path=path)

    def replace_fields(self, names: list[str], items: set[int], values: list[FieldValue]) -> None:
        """Make the named fields' values of the items those given."""
        for key in [k for k in self.held_fields if k[1] in names and k[0] in items]:
            del self.held_fields[key]
        for value in values:
            self.held_fields[(value.work_item_id, value.field)] = value

    def put_categories(self, categories: dict[tuple[str, str], str]) -> None:
        """Keep each state's category, in place of one held."""
        self.held_categories.update(categories)

    def replace_iterations(self, project: str, iterations: list[Iteration]) -> None:
        """Make the project's iterations those given: the project's path and those under it."""
        for path in [p for p in self.held_iterations if under(p, project)]:
            del self.held_iterations[path]
        for iteration in iterations:
            self.held_iterations[iteration.path] = iteration


class ScopedWorkItems:
    """The work item facts as a report shown for one project reads them.

    A command's `--project` shows its reports for one project; for the work item facts that is
    the items whose area path is the project's or under it, or names no area, and the
    project's iterations. Writing goes through as it is, since a load is never scoped.
    """

    def __init__(self, inner: WorkItems, project: str) -> None:
        """Keep the facts and the project they are shown for."""
        self._inner = inner
        self._project = project

    def _kept(self) -> set[int]:
        return {
            r.id
            for r in self._inner.latest()
            if not r.area_path or under(r.area_path, self._project)
        }

    def revisions(self) -> list[Revision]:
        """Return the project's items' revisions."""
        kept = self._kept()
        return [r for r in self._inner.revisions() if r.id in kept]

    def latest(self) -> list[Revision]:
        """Return the project's items' latest revisions."""
        kept = self._kept()
        return [r for r in self._inner.latest() if r.id in kept]

    def states(self) -> list[StateChange]:
        """Return the project's items' changes of state."""
        kept = self._kept()
        return [s for s in self._inner.states() if s.work_item_id in kept]

    def fields(self, name: str | None = None) -> list[FieldValue]:
        """Return the project's items' field values."""
        kept = self._kept()
        return [f for f in self._inner.fields(name) if f.work_item_id in kept]

    def categories(self) -> dict[tuple[str, str], str]:
        """Return every state's category: a category belongs to no project."""
        return self._inner.categories()

    def iterations(self) -> list[Iteration]:
        """Return the project's iterations."""
        return [i for i in self._inner.iterations() if under(i.path, self._project)]

    def add(self, revisions: list[Revision], states: list[StateChange]) -> None:
        """Keep the revisions and changes of state, as the facts do."""
        self._inner.add(revisions, states)

    def fill(self, revisions: list[Revision], states: list[StateChange]) -> tuple[int, int]:
        """Fill as the facts do."""
        return self._inner.fill(revisions, states)

    def fill_iteration_paths(self, latest: dict[tuple[int, int], str]) -> None:
        """Fill iteration paths as the facts do."""
        self._inner.fill_iteration_paths(latest)

    def replace_fields(self, names: list[str], items: set[int], values: list[FieldValue]) -> None:
        """Replace field values as the facts do."""
        self._inner.replace_fields(names, items, values)

    def put_categories(self, categories: dict[tuple[str, str], str]) -> None:
        """Keep categories as the facts do."""
        self._inner.put_categories(categories)

    def replace_iterations(self, project: str, iterations: list[Iteration]) -> None:
        """Replace iterations as the facts do."""
        self._inner.replace_iterations(project, iterations)


class CollectionsWorkItems:
    """The work item facts of a workspace whose projects are in more than one collection.

    A work item's number is its collection's, so each collection's facts are kept under its
    own key; the reports read them all, so this reads each collection's in turn. A load writes
    one project's, through its own collection's (`work_items_in`), so writing here is refused.
    """

    def __init__(self, parts: list[WorkItems]) -> None:
        """Keep each collection's work item facts, the app's first."""
        self._parts = parts

    def revisions(self) -> list[Revision]:
        """Return every collection's revisions."""
        return [r for part in self._parts for r in part.revisions()]

    def latest(self) -> list[Revision]:
        """Return every collection's latest revisions."""
        return [r for part in self._parts for r in part.latest()]

    def states(self) -> list[StateChange]:
        """Return every collection's state changes."""
        return [s for part in self._parts for s in part.states()]

    def fields(self, name: str | None = None) -> list[FieldValue]:
        """Return every collection's field values."""
        return [f for part in self._parts for f in part.fields(name)]

    def categories(self) -> dict[tuple[str, str], str]:
        """Return each type's states' categories, the app's collection's where two differ."""
        found: dict[tuple[str, str], str] = {}
        for part in reversed(self._parts):
            found.update(part.categories())
        return found

    def iterations(self) -> list[Iteration]:
        """Return every collection's iterations."""
        return [i for part in self._parts for i in part.iterations()]

    def _refused(self) -> None:
        raise TypeError(
            "the work item facts of several collections are read here; write a project's"
            " through records.work_items_in(its collection)"
        )

    def add(self, revisions: list[Revision], states: list[StateChange]) -> None:
        """Refuse a write: a load writes through its project's own collection."""
        self._refused()

    def fill(self, revisions: list[Revision], states: list[StateChange]) -> tuple[int, int]:
        """Refuse a write."""
        self._refused()
        return 0, 0

    def fill_iteration_paths(self, latest: dict[tuple[int, int], str]) -> None:
        """Refuse a write."""
        self._refused()

    def replace_fields(self, names: list[str], items: set[int], values: list[FieldValue]) -> None:
        """Refuse a write."""
        self._refused()

    def put_categories(self, categories: dict[tuple[str, str], str]) -> None:
        """Refuse a write."""
        self._refused()

    def replace_iterations(self, project: str, iterations: list[Iteration]) -> None:
        """Refuse a write."""
        self._refused()
