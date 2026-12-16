"""Commit flags on the records session: the contract on the fake, noting, and a build's flags."""

from collections.abc import Callable, Iterator

import pytest
from contracts import commit_flags as contract
from fakes.commit_flags import FakeCommitFlags
from fakes.records import FakeRecords

from cmkit.change import flags, listing
from cmkit.database import records
from cmkit.database.commit_flags import CommitFlags
from cmkit.governance import decisions_file

LINE = listing.Line("app", "develop")


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


@pytest.mark.parametrize(
    "check",
    contract.ALL,
    ids=lambda c: c.__name__,
)
def test_the_fake_keeps_the_contract(check: Callable[[CommitFlags], None]) -> None:
    check(FakeCommitFlags())


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_a_build_s_flags_keep_the_contract(check: Callable[[CommitFlags], None]) -> None:
    check(decisions_file.BuildCommitFlags())


def test_a_flag_is_noted_once_then_settled_once(held: FakeRecords) -> None:
    flags.note(LINE, [{"Commit": "abcd1234", "Status": "no work item"}], "t1")
    flags.note(LINE, [{"Commit": "abcd1234", "Status": "no approval"}], "t2")
    flags.note(LINE, [{"Commit": "abcd1234", "Status": "authorized"}], "t3")
    flags.note(LINE, [{"Commit": "abcd1234", "Status": "authorized"}], "t4")
    (kept,) = held.commit_flags.on_branch("app", "develop")
    assert (kept.first_flagged_at, kept.first_status) == ("t1", "no work item")
    assert (kept.settled_at, kept.settled_as) == ("t3", "authorized")
    assert held.commits == 2


def test_a_commit_that_always_passed_is_not_noted(held: FakeRecords) -> None:
    flags.note(LINE, [{"Commit": "abcd1234", "Status": "authorized"}], "t1")
    assert held.commit_flags.on_branch("app", "develop") == []
    assert held.commits == 0
