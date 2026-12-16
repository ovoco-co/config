"""An in-memory Findings, for unit tests of the code that records findings and reads them."""

from copy import deepcopy

from cmkit.database.findings import Finding


class FakeFindings:
    """Finding records kept by repository, tag and finding, the repository in any capitals."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str, str], Finding] = {}

    def get(self, repository: str, tag: str, finding: str) -> Finding | None:
        found = self.held.get((repository.casefold(), tag, finding))
        return deepcopy(found) if found else None

    def _ordered(self, kept: list[Finding]) -> list[Finding]:
        return [deepcopy(f) for f in sorted(kept, key=lambda f: (f.tag, f.finding))]

    def of_release(self, repository: str, tag: str) -> list[Finding]:
        return self._ordered(
            [f for k, f in self.held.items() if k[:2] == (repository.casefold(), tag)]
        )

    def in_repository(self, repository: str) -> list[Finding]:
        return self._ordered([f for k, f in self.held.items() if k[0] == repository.casefold()])

    def put(self, finding: Finding) -> None:
        self.held[(finding.repository.casefold(), finding.tag, finding.finding)] = deepcopy(finding)
