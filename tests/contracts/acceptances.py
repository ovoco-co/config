"""What every Acceptances adapter must do. Each test takes a fresh, empty adapter.

`tests/test_acceptances.py` runs these against the fake, and
`tests/integration/test_acceptances_sqlserver.py` against SQL Server, so the fake can't come to
behave otherwise than the real adapter.
"""

from cmkit.database.acceptances import Acceptance, Acceptances, Covered, in_effect


def _proposed(acceptance_id: str = "A-1", branch: str = "develop") -> Acceptance:
    return Acceptance(
        repository="app",
        branch=branch,
        acceptance_id=acceptance_id,
        classification="minor",
        justification="a reason",
        effectivity="commits",
        owner="Lead",
        due="2027-01-31",
        proposed_by="Pat",
        proposed_at="2026-12-15T21:04:05Z",
        disposition="proposed",
        commits=[Covered("bbbbbbbb", "flagged", "a reason"), Covered("aaaaaaaa", "flagged")],
    )


def next_id_counts_up_from_the_highest(acceptances: Acceptances) -> None:
    assert acceptances.next_id() == "A-1"
    acceptances.add(_proposed("A-9"))
    acceptances.add(_proposed("A-10", branch="main"))
    assert acceptances.next_id() == "A-11"


def an_added_acceptance_reads_back_whole(acceptances: Acceptances) -> None:
    acceptances.add(_proposed())
    held = acceptances.get("app", "develop", "A-1")
    assert held is not None
    assert held.due == "2027-01-31"
    assert held.proposed_at == "2026-12-15T21:04:05Z"
    assert held.decided_by is None
    assert [c.commit_id for c in held.commits] == ["aaaaaaaa", "bbbbbbbb"]
    assert held.commits[1].reason == "a reason"


def a_repository_is_found_in_any_capitals(acceptances: Acceptances) -> None:
    acceptances.add(_proposed())
    assert acceptances.get("APP", "develop", "A-1") is not None
    assert [a.acceptance_id for a in acceptances.on_branch("App", "develop")] == ["A-1"]


def a_branch_s_acceptances_come_by_number(acceptances: Acceptances) -> None:
    acceptances.add(_proposed("A-10"))
    acceptances.add(_proposed("A-2"))
    acceptances.add(_proposed("A-3", branch="main"))
    assert [a.acceptance_id for a in acceptances.on_branch("app", "develop")] == ["A-2", "A-10"]


def a_decision_and_its_commits_approvals_are_kept(acceptances: Acceptances) -> None:
    acceptances.add(_proposed())
    held = acceptances.get("app", "develop", "A-1")
    assert held is not None
    held.disposition = "approved"
    held.decided_by = "Lead"
    held.decided_at = "2026-12-16T09:00:00Z"
    for covered in held.commits:
        covered.accepted_by = "Lead"
        covered.accepted_at = "2026-12-16T09:00:00Z"
    acceptances.update(held)
    after = acceptances.get("app", "develop", "A-1")
    assert after is not None
    assert (after.disposition, after.decided_by) == ("approved", "Lead")
    assert {c.accepted_by for c in after.commits} == {"Lead"}
    assert in_effect([after]) == {"aaaaaaaa": "A-1", "bbbbbbbb": "A-1"}


def an_unknown_acceptance_is_none(acceptances: Acceptances) -> None:
    assert acceptances.get("app", "develop", "A-404") is None


ALL = [
    next_id_counts_up_from_the_highest,
    an_added_acceptance_reads_back_whole,
    a_repository_is_found_in_any_capitals,
    a_branch_s_acceptances_come_by_number,
    a_decision_and_its_commits_approvals_are_kept,
    an_unknown_acceptance_is_none,
]
