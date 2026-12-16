"""What every Code adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.code import (
    Code,
    Commit,
    CommitFile,
    CommitScan,
    ManagedRepository,
    PullRequest,
    Vote,
)

A, B = "a" * 40, "b" * 40


def _commit(sha: str, repository: str = "App", branch: str = "develop") -> Commit:
    return Commit(sha, repository, branch, "Dev", "2026-12-01T10:00:00.500Z", "Dev", None, "", "m")


def none_is_held_at_first(code: Code) -> None:
    assert code.commits() == [] and code.pull_requests() == [] and code.votes() == []
    assert code.files() == [] and code.scans() == [] and code.repositories() == []
    assert code.closed("App", "develop") == [] and code.counts()["commit"] == 0


def commits_are_kept_by_repository_and_read_by_branch(code: Code) -> None:
    code.put_commits([_commit(B), _commit(A), _commit(A, "Lib")], keep_known=False)
    assert [(c.repository, c.id) for c in code.commits("app", "develop")] == [
        ("App", A),
        ("App", B),
    ]
    assert code.commits("App", "develop")[0].author_date == "2026-12-01T10:00:00.500Z"
    code.put_commits([_commit(A, branch="release/1")], keep_known=True)
    assert code.commits("App", "release/1") == []
    code.put_commits([_commit(A, branch="release/1")], keep_known=False)
    assert [c.id for c in code.commits("App", "release/1")] == [A]


def respelling_and_claiming_move_commits(code: Code) -> None:
    code.put_commits([_commit(A, "app"), _commit(B, "Other")], keep_known=False)
    code.respell("App")
    assert [c.repository for c in code.commits(branch="develop")] == ["App", "Other"]
    code.claim("App", "develop", {B})
    assert [(c.repository, c.id) for c in code.commits(branch="develop")] == [
        ("App", A),
        ("App", B),
    ]


def a_pull_request_listed_alone_keeps_its_details(code: Code) -> None:
    full = PullRequest(
        7, "App", "active", "Fix", closed_by="Lead", last_push_at="2026-12-02T10:00:00Z"
    )
    code.put_pull_request(full, listed=False)
    code.put_pull_request(PullRequest(7, "App", "completed", "Fixed"), listed=True)
    held = code.pull_requests()[0]
    assert (held.status, held.title, held.closed_by) == ("completed", "Fixed", "Lead")
    assert held.last_push_at == "2026-12-02T10:00:00Z"


def links_votes_and_commits_of_a_pull_request(code: Code) -> None:
    code.replace_links(7, [3, 4], [Vote(7, "Lead", 10, 1, "2026-12-02T10:00:00Z", "Team")])
    code.replace_links(7, [4], [Vote(7, "Other", 5)])
    code.add_pull_request_commits(7, [A, B])
    code.add_pull_request_commits(7, [A])
    assert code.pull_request_work_items() == [(7, 4)]
    assert [v.reviewer for v in code.votes()] == ["Other"]
    assert code.pull_request_commits() == [(7, A), (7, B)]


def files_scans_and_line_counts(code: Code) -> None:
    code.add_files(
        CommitScan(A, 2, "2026-12-03T10:00:00Z"),
        [CommitFile(A, "src/a.py", "edit"), CommitFile(A, "b.md", "add")],
    )
    code.count_lines(A, {"src/a.py": (5, 1)})
    assert [(f.path, f.lines_added) for f in code.files(A)] == [("b.md", None), ("src/a.py", 5)]
    assert code.scans()[0].counted == 1


def closed_commits_and_repositories(code: Code) -> None:
    code.replace_closed("App", "develop", [B, A])
    code.replace_closed("App", "develop", [A])
    assert code.closed("app", "develop") == [A]
    assert code.all_closed() == [("App", "develop", A)]
    code.put_repositories([ManagedRepository("App", "Proj", "develop", "2026-12-01T00:00:00Z")])
    code.put_repositories([ManagedRepository("App", "Proj", "main", "2026-12-02T00:00:00Z")])
    assert [(r.name, r.integration_branch) for r in code.repositories()] == [("App", "main")]


ALL = [
    none_is_held_at_first,
    commits_are_kept_by_repository_and_read_by_branch,
    respelling_and_claiming_move_commits,
    a_pull_request_listed_alone_keeps_its_details,
    links_votes_and_commits_of_a_pull_request,
    files_scans_and_line_counts,
    closed_commits_and_repositories,
]
