"""An in-memory CommitFlags, for unit tests and for a build, which keeps no flags."""

from copy import deepcopy

from cmkit.database.commit_flags import CommitFlag


class FakeCommitFlags:
    """Flags kept by repository, branch and commit, in any capitals."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str, str], CommitFlag] = {}

    def on_branch(self, repository: str, branch: str) -> list[CommitFlag]:
        line = (repository.casefold(), branch.casefold())
        return [deepcopy(f) for k, f in sorted(self.held.items()) if k[:2] == line]

    def put(self, flag: CommitFlag) -> None:
        key = (flag.repository.casefold(), flag.branch.casefold(), flag.commit_id)
        self.held[key] = deepcopy(flag)
