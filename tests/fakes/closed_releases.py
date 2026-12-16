"""An in-memory ClosedReleases, for unit tests of the code that closes releases and reads them."""

from copy import deepcopy

from cmkit.database.closed_releases import ClosedRelease


class FakeClosedReleases:
    """Closes kept by repository, branch and tag, in any capitals."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str, str], ClosedRelease] = {}

    def get(self, repository: str, branch: str, tag: str) -> ClosedRelease | None:
        found = self.held.get((repository.casefold(), branch.casefold(), tag.casefold()))
        return deepcopy(found) if found else None

    def _ordered(self, kept: list[ClosedRelease]) -> list[ClosedRelease]:
        return [deepcopy(c) for c in sorted(kept, key=lambda c: (c.recorded_at or "", c.tag))]

    def on_branch(self, repository: str, branch: str) -> list[ClosedRelease]:
        line = (repository.casefold(), branch.casefold())
        return self._ordered([c for k, c in self.held.items() if k[:2] == line])

    def in_repository(self, repository: str) -> list[ClosedRelease]:
        return self._ordered([c for k, c in self.held.items() if k[0] == repository.casefold()])

    def put(self, closed: ClosedRelease) -> None:
        key = (closed.repository.casefold(), closed.branch.casefold(), closed.tag.casefold())
        self.held[key] = deepcopy(closed)
