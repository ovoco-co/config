"""Code facts: the port, its records, and the in-memory adapter.

The code load reads each managed repository's commits on its integration and release branches
and the pull requests into them, with each pull request's work items, votes and commits, and
the commits a closed release reaches. The files load reads the files each commit changed. The
readers ask for them by repository and branch. Every fact is kept for its collection, since
pull request numbers and repository names are unique only within one; the port is opened for
one collection and answers for it alone. Repository names match in any capitals.

`MemoryCode` holds the facts for one command: a build loads into it, and the tests use it.
`SqlServerCode` (in `code_sqlserver`) keeps them in the CM database's facts schema.
"""

from dataclasses import dataclass, replace
from typing import Protocol


@dataclass(frozen=True)
class Commit:
    """A commit, on the branch of the repository the load read it from."""

    id: str
    repository: str
    branch: str | None = None
    author: str | None = None
    author_date: str | None = None
    committer: str | None = None
    committer_date: str | None = None
    parents: str | None = None
    message: str | None = None


@dataclass(frozen=True)
class PullRequest:
    """A pull request, with its merge, its closer, its last push and its definition of done."""

    id: int
    repository: str | None = None
    status: str | None = None
    title: str | None = None
    source_branch: str | None = None
    target_branch: str | None = None
    created_by: str | None = None
    created_at: str | None = None
    closed_by: str | None = None
    closed_at: str | None = None
    merge_commit: str | None = None
    source_commit: str | None = None
    bypass_policy: int | None = None
    merge_strategy: str | None = None
    last_push_at: str | None = None
    dod_checked: int | None = None
    dod_open: int | None = None
    dod_unit_test: int | None = None


# What a pull request read from the list alone changes of one kept: the rest stays.
LISTED = (
    "repository",
    "status",
    "title",
    "merge_commit",
    "source_commit",
    "bypass_policy",
    "merge_strategy",
)


@dataclass(frozen=True)
class Vote:
    """A reviewer's vote on a pull request, when it was cast, and the groups it counted for."""

    pull_request_id: int
    reviewer: str
    vote: int | None = None
    required: int | None = None
    voted_at: str | None = None
    voted_for: str | None = None


@dataclass(frozen=True)
class CommitFile:
    """A file a commit changed, with how, and its lines where they were counted."""

    commit_id: str
    path: str
    change: str | None = None
    lines_added: int | None = None
    lines_removed: int | None = None


@dataclass(frozen=True)
class CommitScan:
    """A commit whose changed files were read, how many, when, and whether lines were counted."""

    commit_id: str
    files: int | None = None
    scanned_at: str | None = None
    counted: int | None = None


@dataclass(frozen=True)
class ManagedRepository:
    """A repository the code load reads, with its project and integration branch."""

    name: str
    project: str | None = None
    integration_branch: str | None = None
    loaded_at: str | None = None


def same(first: str | None, second: str | None) -> bool:
    """Return whether two repository names are one in any capitals."""
    return (first or "").casefold() == (second or "").casefold()


class Code(Protocol):
    """The code facts of one collection: what the loads write and the readers ask."""

    def commits(self, repository: str | None = None, branch: str | None = None) -> list[Commit]:
        """Return the commits, of one repository and branch where given, by repository and id."""
        ...

    def pull_requests(self) -> list[PullRequest]:
        """Return the pull requests, by number."""
        ...

    def pull_request_work_items(self) -> list[tuple[int, int]]:
        """Return each pull request's linked work items, by pull request and work item."""
        ...

    def pull_request_commits(self) -> list[tuple[int, str]]:
        """Return each pull request's commits, by pull request and commit."""
        ...

    def votes(self) -> list[Vote]:
        """Return the votes, by pull request and reviewer."""
        ...

    def files(self, commit: str | None = None) -> list[CommitFile]:
        """Return the changed files, of one commit where given, by commit and path."""
        ...

    def scans(self) -> list[CommitScan]:
        """Return the commits whose files were read, by commit."""
        ...

    def closed(self, repository: str, branch: str) -> list[str]:
        """Return the commits the branch's newest closed release reaches, by id."""
        ...

    def repositories(self) -> list[ManagedRepository]:
        """Return the managed repositories, by name."""
        ...

    def all_closed(self) -> list[tuple[str, str, str]]:
        """Return every branch's closed commits: repository, branch, commit, in that order."""
        ...

    def respell(self, repository: str) -> None:
        """Write the settings' spelling of the repository on commits and pull requests."""
        ...

    def claim(self, repository: str, branch: str, ids: set[str]) -> None:
        """Keep each listed commit on the branch under this repository, not another's."""
        ...

    def put_commits(self, commits: list[Commit], keep_known: bool) -> None:
        """Keep the commits; a kept one takes the new branch unless keep_known is set."""
        ...

    def put_pull_request(self, pull_request: PullRequest, listed: bool) -> None:
        """Keep the pull request; one read from the list alone changes only `LISTED` values."""
        ...

    def replace_links(self, pull_request: int, work_items: list[int], votes: list[Vote]) -> None:
        """Make the pull request's work items and votes those given."""
        ...

    def add_pull_request_commits(self, pull_request: int, commits: list[str]) -> None:
        """Keep the pull request's commits not kept already."""
        ...

    def replace_closed(self, repository: str, branch: str, commits: list[str]) -> None:
        """Make the branch's closed commits those given."""
        ...

    def put_repositories(self, repositories: list[ManagedRepository]) -> None:
        """Keep the managed repositories, in place of those held by the same names."""
        ...

    def add_files(self, scan: CommitScan, files: list[CommitFile]) -> None:
        """Keep a commit's changed files not kept already, and its scan."""
        ...

    def count_lines(self, commit: str, lines: dict[str, tuple[int | None, int | None]]) -> None:
        """Give the commit's files their lines added and removed, and mark the commit counted."""
        ...

    def counts(self) -> dict[str, int]:
        """Return how many rows each kind of code fact has."""
        ...


class MemoryCode:
    """The code facts held for one command: a build's, and the unit tests'."""

    def __init__(self) -> None:
        """Hold no facts yet."""
        self.held_commits: dict[tuple[str, str], Commit] = {}
        self.held_pulls: dict[int, PullRequest] = {}
        self.held_links: set[tuple[int, int]] = set()
        self.held_votes: dict[tuple[int, str], Vote] = {}
        self.held_pr_commits: set[tuple[int, str]] = set()
        self.held_files: dict[tuple[str, str], CommitFile] = {}
        self.held_scans: dict[str, CommitScan] = {}
        self.held_closed: set[tuple[str, str, str]] = set()
        self.held_repositories: dict[str, ManagedRepository] = {}

    def commits(self, repository: str | None = None, branch: str | None = None) -> list[Commit]:
        """Return the commits, of one repository and branch where given, by repository and id."""
        return [
            c
            for _, c in sorted(self.held_commits.items())
            if (repository is None or same(c.repository, repository))
            and (branch is None or c.branch == branch)
        ]

    def pull_requests(self) -> list[PullRequest]:
        """Return the pull requests, by number."""
        return [self.held_pulls[k] for k in sorted(self.held_pulls)]

    def pull_request_work_items(self) -> list[tuple[int, int]]:
        """Return each pull request's linked work items, by pull request and work item."""
        return sorted(self.held_links)

    def pull_request_commits(self) -> list[tuple[int, str]]:
        """Return each pull request's commits, by pull request and commit."""
        return sorted(self.held_pr_commits)

    def votes(self) -> list[Vote]:
        """Return the votes, by pull request and reviewer."""
        return [self.held_votes[k] for k in sorted(self.held_votes)]

    def files(self, commit: str | None = None) -> list[CommitFile]:
        """Return the changed files, of one commit where given, by commit and path."""
        return [f for k, f in sorted(self.held_files.items()) if commit is None or k[0] == commit]

    def scans(self) -> list[CommitScan]:
        """Return the commits whose files were read, by commit."""
        return [self.held_scans[k] for k in sorted(self.held_scans)]

    def closed(self, repository: str, branch: str) -> list[str]:
        """Return the commits the branch's newest closed release reaches, by id."""
        return sorted(c for r, b, c in self.held_closed if same(r, repository) and b == branch)

    def repositories(self) -> list[ManagedRepository]:
        """Return the managed repositories, by name."""
        return [self.held_repositories[k] for k in sorted(self.held_repositories)]

    def all_closed(self) -> list[tuple[str, str, str]]:
        """Return every branch's closed commits: repository, branch, commit, in that order."""
        return sorted(self.held_closed)

    def respell(self, repository: str) -> None:
        """Write the settings' spelling of the repository on commits and pull requests."""
        for key, commit in list(self.held_commits.items()):
            if same(commit.repository, repository) and commit.repository != repository:
                del self.held_commits[key]
                self.held_commits[(repository, commit.id)] = replace(commit, repository=repository)
        for number, pull in list(self.held_pulls.items()):
            if same(pull.repository, repository) and pull.repository != repository:
                self.held_pulls[number] = replace(pull, repository=repository)

    def claim(self, repository: str, branch: str, ids: set[str]) -> None:
        """Keep each listed commit on the branch under this repository, not another's."""
        for key, commit in list(self.held_commits.items()):
            if commit.branch == branch and not same(commit.repository, repository):
                if commit.id in ids:
                    del self.held_commits[key]
                    self.held_commits.setdefault(
                        (repository, commit.id), replace(commit, repository=repository)
                    )

    def put_commits(self, commits: list[Commit], keep_known: bool) -> None:
        """Keep the commits; a kept one takes the new branch unless keep_known is set."""
        for commit in commits:
            key = (commit.repository, commit.id)
            had = next(
                (k for k in self.held_commits if same(k[0], key[0]) and k[1] == key[1]), None
            )
            if had is None:
                self.held_commits[key] = commit
            elif not keep_known:
                self.held_commits[had] = replace(self.held_commits[had], branch=commit.branch)

    def put_pull_request(self, pull_request: PullRequest, listed: bool) -> None:
        """Keep the pull request; one read from the list alone changes only `LISTED` values."""
        had = self.held_pulls.get(pull_request.id)
        if had is not None and listed:
            values = {name: getattr(pull_request, name) for name in LISTED}
            self.held_pulls[pull_request.id] = replace(had, **values)
        else:
            self.held_pulls[pull_request.id] = pull_request

    def replace_links(self, pull_request: int, work_items: list[int], votes: list[Vote]) -> None:
        """Make the pull request's work items and votes those given."""
        self.held_links = {k for k in self.held_links if k[0] != pull_request}
        self.held_links |= {(pull_request, w) for w in work_items}
        self.held_votes = {k: v for k, v in self.held_votes.items() if k[0] != pull_request}
        for vote in votes:
            self.held_votes.setdefault((pull_request, vote.reviewer), vote)

    def add_pull_request_commits(self, pull_request: int, commits: list[str]) -> None:
        """Keep the pull request's commits not kept already."""
        self.held_pr_commits |= {(pull_request, c) for c in commits}

    def replace_closed(self, repository: str, branch: str, commits: list[str]) -> None:
        """Make the branch's closed commits those given."""
        self.held_closed = {
            k for k in self.held_closed if not (same(k[0], repository) and k[1] == branch)
        }
        self.held_closed |= {(repository, branch, c) for c in commits}

    def put_repositories(self, repositories: list[ManagedRepository]) -> None:
        """Keep the managed repositories, in place of those held by the same names."""
        for repository in repositories:
            for name in [n for n in self.held_repositories if same(n, repository.name)]:
                del self.held_repositories[name]
            self.held_repositories[repository.name] = repository

    def add_files(self, scan: CommitScan, files: list[CommitFile]) -> None:
        """Keep a commit's changed files not kept already, and its scan."""
        for found in files:
            self.held_files.setdefault((found.commit_id, found.path), found)
        self.held_scans[scan.commit_id] = scan

    def count_lines(self, commit: str, lines: dict[str, tuple[int | None, int | None]]) -> None:
        """Give the commit's files their lines added and removed, and mark the commit counted."""
        for (held, path), found in list(self.held_files.items()):
            if held == commit and path in lines:
                added, removed = lines[path]
                self.held_files[(held, path)] = replace(
                    found, lines_added=added, lines_removed=removed
                )
        scan = self.held_scans.get(commit)
        if scan is not None:
            self.held_scans[commit] = replace(scan, counted=1)

    def counts(self) -> dict[str, int]:
        """Return how many rows each kind of code fact has."""
        return {
            "commit": len(self.held_commits),
            "pull_request": len(self.held_pulls),
            "pull_request_work_item": len(self.held_links),
            "pull_request_vote": len(self.held_votes),
            "pull_request_commit": len(self.held_pr_commits),
        }


class ScopedCode:
    """The code facts as a report shown for one project reads them.

    A command's `--project` shows its reports for the project's repositories; for the code
    facts that is their commits and pull requests, and what hangs from those. Writing goes
    through as it is, since a load is never scoped.
    """

    def __init__(self, inner: Code, repositories: tuple[str, ...]) -> None:
        """Keep the facts and the repositories they are shown for."""
        self._inner = inner
        self._names = {r.casefold() for r in repositories}

    def _ours(self, repository: str | None) -> bool:
        return (repository or "").casefold() in self._names

    def _pulls(self) -> set[int]:
        return {p.id for p in self._inner.pull_requests() if self._ours(p.repository)}

    def _commit_ids(self) -> set[str]:
        return {c.id for c in self._inner.commits() if self._ours(c.repository)}

    def commits(self, repository: str | None = None, branch: str | None = None) -> list[Commit]:
        """Return the project's commits."""
        return [c for c in self._inner.commits(repository, branch) if self._ours(c.repository)]

    def pull_requests(self) -> list[PullRequest]:
        """Return the project's pull requests."""
        return [p for p in self._inner.pull_requests() if self._ours(p.repository)]

    def pull_request_work_items(self) -> list[tuple[int, int]]:
        """Return the project's pull requests' work items."""
        kept = self._pulls()
        return [k for k in self._inner.pull_request_work_items() if k[0] in kept]

    def pull_request_commits(self) -> list[tuple[int, str]]:
        """Return the project's pull requests' commits."""
        kept = self._pulls()
        return [k for k in self._inner.pull_request_commits() if k[0] in kept]

    def votes(self) -> list[Vote]:
        """Return the project's pull requests' votes."""
        kept = self._pulls()
        return [v for v in self._inner.votes() if v.pull_request_id in kept]

    def files(self, commit: str | None = None) -> list[CommitFile]:
        """Return the project's commits' files."""
        kept = self._commit_ids()
        return [f for f in self._inner.files(commit) if f.commit_id in kept]

    def scans(self) -> list[CommitScan]:
        """Return the project's commits' scans."""
        kept = self._commit_ids()
        return [s for s in self._inner.scans() if s.commit_id in kept]

    def closed(self, repository: str, branch: str) -> list[str]:
        """Return a project repository's closed commits."""
        return self._inner.closed(repository, branch) if self._ours(repository) else []

    def repositories(self) -> list[ManagedRepository]:
        """Return the project's managed repositories."""
        return [r for r in self._inner.repositories() if self._ours(r.name)]

    def all_closed(self) -> list[tuple[str, str, str]]:
        """Return the project's repositories' closed commits."""
        return [k for k in self._inner.all_closed() if self._ours(k[0])]

    def respell(self, repository: str) -> None:
        """Respell as the facts do."""
        self._inner.respell(repository)

    def claim(self, repository: str, branch: str, ids: set[str]) -> None:
        """Claim as the facts do."""
        self._inner.claim(repository, branch, ids)

    def put_commits(self, commits: list[Commit], keep_known: bool) -> None:
        """Keep commits as the facts do."""
        self._inner.put_commits(commits, keep_known)

    def put_pull_request(self, pull_request: PullRequest, listed: bool) -> None:
        """Keep a pull request as the facts do."""
        self._inner.put_pull_request(pull_request, listed)

    def replace_links(self, pull_request: int, work_items: list[int], votes: list[Vote]) -> None:
        """Replace links as the facts do."""
        self._inner.replace_links(pull_request, work_items, votes)

    def add_pull_request_commits(self, pull_request: int, commits: list[str]) -> None:
        """Keep pull request commits as the facts do."""
        self._inner.add_pull_request_commits(pull_request, commits)

    def replace_closed(self, repository: str, branch: str, commits: list[str]) -> None:
        """Replace closed commits as the facts do."""
        self._inner.replace_closed(repository, branch, commits)

    def put_repositories(self, repositories: list[ManagedRepository]) -> None:
        """Keep repositories as the facts do."""
        self._inner.put_repositories(repositories)

    def add_files(self, scan: CommitScan, files: list[CommitFile]) -> None:
        """Keep files as the facts do."""
        self._inner.add_files(scan, files)

    def count_lines(self, commit: str, lines: dict[str, tuple[int | None, int | None]]) -> None:
        """Count lines as the facts do."""
        self._inner.count_lines(commit, lines)

    def counts(self) -> dict[str, int]:
        """Return the counts as the facts do."""
        return self._inner.counts()


class CollectionsCode:
    """The code facts of a workspace whose repositories are in more than one collection.

    Each collection's facts are kept under its own key, since a pull request's number is its
    collection's; the reports read them all, so this reads each collection's in turn. A load
    writes one repository's facts at a time, through its own collection's (`code_in`), so
    writing here is refused.
    """

    def __init__(self, parts: list[Code]) -> None:
        """Keep each collection's code facts, the app's first."""
        self._parts = parts

    def commits(self, repository: str | None = None, branch: str | None = None) -> list[Commit]:
        """Return the commits of every collection."""
        return [c for part in self._parts for c in part.commits(repository, branch)]

    def pull_requests(self) -> list[PullRequest]:
        """Return the pull requests of every collection."""
        return [p for part in self._parts for p in part.pull_requests()]

    def pull_request_work_items(self) -> list[tuple[int, int]]:
        """Return each collection's pull requests' work items."""
        return [w for part in self._parts for w in part.pull_request_work_items()]

    def pull_request_commits(self) -> list[tuple[int, str]]:
        """Return each collection's pull requests' commits."""
        return [c for part in self._parts for c in part.pull_request_commits()]

    def votes(self) -> list[Vote]:
        """Return the votes of every collection."""
        return [v for part in self._parts for v in part.votes()]

    def files(self, commit: str | None = None) -> list[CommitFile]:
        """Return the files of every collection's commits."""
        return [f for part in self._parts for f in part.files(commit)]

    def scans(self) -> list[CommitScan]:
        """Return the scans of every collection's commits."""
        return [s for part in self._parts for s in part.scans()]

    def closed(self, repository: str, branch: str) -> list[str]:
        """Return a repository's closed commits, from whichever collection holds them."""
        return [c for part in self._parts for c in part.closed(repository, branch)]

    def repositories(self) -> list[ManagedRepository]:
        """Return every collection's managed repositories."""
        return [r for part in self._parts for r in part.repositories()]

    def all_closed(self) -> list[tuple[str, str, str]]:
        """Return every collection's closed commits."""
        return [c for part in self._parts for c in part.all_closed()]

    def counts(self) -> dict[str, int]:
        """Return each kind of code fact's rows over every collection."""
        found: dict[str, int] = {}
        for part in self._parts:
            for kind, count in part.counts().items():
                found[kind] = found.get(kind, 0) + count
        return found

    def _refused(self) -> None:
        raise TypeError(
            "the code facts of several collections are read here; write a repository's"
            " through records.code_in(its collection)"
        )

    def respell(self, repository: str) -> None:
        """Refuse a write: a load writes through the repository's own collection."""
        self._refused()

    def claim(self, repository: str, branch: str, ids: set[str]) -> None:
        """Refuse a write."""
        self._refused()

    def put_commits(self, commits: list[Commit], keep_known: bool) -> None:
        """Refuse a write."""
        self._refused()

    def put_pull_request(self, pull_request: PullRequest, listed: bool) -> None:
        """Refuse a write."""
        self._refused()

    def replace_links(self, pull_request: int, work_items: list[int], votes: list[Vote]) -> None:
        """Refuse a write."""
        self._refused()

    def add_pull_request_commits(self, pull_request: int, commits: list[str]) -> None:
        """Refuse a write."""
        self._refused()

    def replace_closed(self, repository: str, branch: str, commits: list[str]) -> None:
        """Refuse a write."""
        self._refused()

    def put_repositories(self, repositories: list[ManagedRepository]) -> None:
        """Refuse a write."""
        self._refused()

    def add_files(self, scan: CommitScan, files: list[CommitFile]) -> None:
        """Refuse a write."""
        self._refused()

    def count_lines(self, commit: str, lines: dict[str, tuple[int | None, int | None]]) -> None:
        """Refuse a write."""
        self._refused()
