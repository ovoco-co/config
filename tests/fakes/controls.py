"""An in-memory Controls, for unit tests of the code that reads and records control days."""

from copy import deepcopy

from cmkit.database.controls import Control


class FakeControls:
    """Control days kept by repository and branch, in any capitals."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str], Control] = {}

    def get(self, repository: str, branch: str) -> Control | None:
        found = self.held.get((repository.casefold(), branch.casefold()))
        return deepcopy(found) if found else None

    def put(self, control: Control) -> None:
        self.held[(control.repository.casefold(), control.branch.casefold())] = deepcopy(control)
