"""An in-memory ReleaseDecisions, for unit tests of the release and governance code."""

from copy import deepcopy

from cmkit.database.release_decisions import ReleaseDecision


class FakeReleaseDecisions:
    """Decisions kept by repository, tag and kind, the repository in any capitals."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str, str], ReleaseDecision] = {}

    def of_release(self, repository: str, tag: str) -> list[ReleaseDecision]:
        mine = (repository.casefold(), tag)
        return [deepcopy(d) for k, d in sorted(self.held.items()) if k[:2] == mine]

    def in_repository(self, repository: str) -> list[ReleaseDecision]:
        return [deepcopy(d) for k, d in sorted(self.held.items()) if k[0] == repository.casefold()]

    def put(self, decision: ReleaseDecision) -> None:
        key = (decision.repository.casefold(), decision.tag, decision.kind)
        self.held[key] = deepcopy(decision)
