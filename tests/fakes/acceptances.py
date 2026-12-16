"""An in-memory Acceptances, for unit tests of the code that reads and decides acceptances."""

from copy import deepcopy

from cmkit.database.acceptances import Acceptance, number


class FakeAcceptances:
    """Acceptances kept in a dictionary, by repository, branch and identifier, in any capitals."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str, str], Acceptance] = {}

    @staticmethod
    def _key(repository: str, branch: str, acceptance_id: str) -> tuple[str, str, str]:
        # SQL Server's default collation ignores capitals, and so does the fake
        return repository.casefold(), branch.casefold(), acceptance_id.casefold()

    def next_id(self) -> str:
        return f"A-{max((number(a.acceptance_id) for a in self.held.values()), default=0) + 1}"

    def on_branch(self, repository: str, branch: str) -> list[Acceptance]:
        found = [
            deepcopy(a)
            for (r, b, _), a in self.held.items()
            if (r, b) == (repository.casefold(), branch.casefold())
        ]
        return sorted(found, key=lambda a: number(a.acceptance_id))

    def get(self, repository: str, branch: str, acceptance_id: str) -> Acceptance | None:
        found = self.held.get(self._key(repository, branch, acceptance_id))
        return deepcopy(found) if found else None

    def add(self, acceptance: Acceptance) -> None:
        key = self._key(acceptance.repository, acceptance.branch, acceptance.acceptance_id)
        if key in self.held:
            raise KeyError(f"{acceptance.acceptance_id} is held already")
        self.held[key] = deepcopy(acceptance)
        self.held[key].commits.sort(key=lambda c: c.commit_id)

    def update(self, acceptance: Acceptance) -> None:
        key = self._key(acceptance.repository, acceptance.branch, acceptance.acceptance_id)
        held = self.held[key]
        commits = {c.commit_id: c for c in held.commits}
        for covered in acceptance.commits:
            if covered.commit_id in commits:
                kept = commits[covered.commit_id]
                kept.accepted_by = covered.accepted_by
                kept.accepted_at = covered.accepted_at
                kept.accepted_account = covered.accepted_account
        replaced = deepcopy(acceptance)
        replaced.commits = held.commits
        self.held[key] = replaced
