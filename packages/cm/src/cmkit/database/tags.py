"""Tag facts: the port, its records, and the in-memory adapter.

The tag load reads each managed repository's release tags, with the commit each marks and the
commits each reaches, and works out which release first delivered each work item. A tag is kept
for its collection and repository, since two repositories may tag the same name; the port is
opened for one collection and the workspace's repositories, and within them a name is one tag,
as the readers ask for it. Repository names match in any capitals.

`MemoryTags` holds the facts for one command: a build loads into it, and the tests use it.
`SqlServerTags` (in `tags_sqlserver`) keeps them in the CM database's facts schema.
"""

from dataclasses import dataclass, replace
from typing import Protocol


@dataclass(frozen=True)
class Tag:
    """A release tag: the commit it marks, who tagged it and when, and when the kit first saw it."""

    name: str
    repository: str
    commit_id: str | None = None
    annotated: int | None = None
    tagged_by: str | None = None
    tagged_at: str | None = None
    message: str | None = None
    first_loaded_at: str | None = None


@dataclass(frozen=True)
class WorkItemRelease:
    """The release that first delivered a work item."""

    work_item_id: int
    tag: str | None = None
    repository: str | None = None
    tagged_at: str | None = None


class Tags(Protocol):
    """The tag facts of one collection's repositories: what the load writes and readers ask."""

    def tags(self) -> list[Tag]:
        """Return the tags, by name."""
        ...

    def get(self, name: str) -> Tag | None:
        """Return the tag of the name, or None."""
        ...

    def reach(self) -> list[tuple[str, str]]:
        """Return each tag's reached commits, by tag and commit."""
        ...

    def releases(self) -> list[WorkItemRelease]:
        """Return the release that first delivered each work item, by work item."""
        ...

    def respell(self, repository: str) -> None:
        """Write the settings' spelling of the repository on its tags."""
        ...

    def move(self, name: str, repository: str) -> None:
        """Keep the tag, and what it reaches, under another repository."""
        ...

    def remove(self, name: str) -> None:
        """Remove the tag and what it reaches."""
        ...

    def put(self, tag: Tag, reached: list[str]) -> int:
        """Keep a tag and the commits it reaches; return how many reached commits are new."""
        ...

    def replace_releases(self, releases: list[WorkItemRelease]) -> None:
        """Make the delivering releases of the workspace's repositories those given."""
        ...


class MemoryTags:
    """The tag facts held for one command: a build's, and the unit tests'."""

    def __init__(self) -> None:
        """Hold no facts yet."""
        self.held: dict[str, Tag] = {}
        self.held_reach: set[tuple[str, str]] = set()
        self.held_releases: dict[int, WorkItemRelease] = {}

    def tags(self) -> list[Tag]:
        """Return the tags, by name."""
        return [self.held[k] for k in sorted(self.held)]

    def get(self, name: str) -> Tag | None:
        """Return the tag of the name, or None."""
        return self.held.get(name)

    def reach(self) -> list[tuple[str, str]]:
        """Return each tag's reached commits, by tag and commit."""
        return sorted(self.held_reach)

    def releases(self) -> list[WorkItemRelease]:
        """Return the release that first delivered each work item, by work item."""
        return [self.held_releases[k] for k in sorted(self.held_releases)]

    def respell(self, repository: str) -> None:
        """Write the settings' spelling of the repository on its tags."""
        for name, tag in list(self.held.items()):
            folded = tag.repository.casefold() == repository.casefold()
            if folded and tag.repository != repository:
                self.held[name] = replace(tag, repository=repository)

    def move(self, name: str, repository: str) -> None:
        """Keep the tag, and what it reaches, under another repository."""
        if name in self.held:
            self.held[name] = replace(self.held[name], repository=repository)

    def remove(self, name: str) -> None:
        """Remove the tag and what it reaches."""
        self.held.pop(name, None)
        self.held_reach = {k for k in self.held_reach if k[0] != name}

    def put(self, tag: Tag, reached: list[str]) -> int:
        """Keep a tag and the commits it reaches; return how many reached commits are new."""
        self.held[tag.name] = tag
        new = {(tag.name, c) for c in reached} - self.held_reach
        self.held_reach |= new
        return len(new)

    def replace_releases(self, releases: list[WorkItemRelease]) -> None:
        """Make the delivering releases of the workspace's repositories those given."""
        self.held_releases = {r.work_item_id: r for r in releases}
