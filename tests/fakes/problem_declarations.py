"""An in-memory ProblemDeclarations, for unit tests of the release module."""

from copy import deepcopy

from cmkit.database.problem_declarations import ProblemDeclaration


class FakeProblemDeclarations:
    """Declarations kept by repository, tag and number, the repository in any capitals."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str, int], ProblemDeclaration] = {}

    def of_release(self, repository: str, tag: str) -> list[ProblemDeclaration]:
        mine = (repository.casefold(), tag)
        found = [d for k, d in sorted(self.held.items()) if k[:2] == mine]
        for one in found:
            one.listed.sort(key=lambda p: p.work_item_id)
        return deepcopy(found)

    def add(self, declaration: ProblemDeclaration) -> None:
        key = (declaration.repository.casefold(), declaration.tag, declaration.number)
        assert key not in self.held, "a declaration's number is used once"
        self.held[key] = deepcopy(declaration)

    def withdraw(self, declaration: ProblemDeclaration) -> None:
        key = (declaration.repository.casefold(), declaration.tag, declaration.number)
        held = self.held[key]
        held.withdrawn_by, held.withdrawn_at = declaration.withdrawn_by, declaration.withdrawn_at
        held.withdrawn_reason = declaration.withdrawn_reason
        held.withdrawn_account = declaration.withdrawn_account
