"""The acceptances: the contract, held against the fake, and the rule of which are in effect."""

from collections.abc import Callable

import pytest
from contracts import acceptances as contract
from fakes.acceptances import FakeAcceptances

from cmkit.database import convert
from cmkit.database.acceptances import Acceptance, Acceptances, Covered, in_effect


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fake_keeps_the_contract(check: Callable[[Acceptances], None]) -> None:
    check(FakeAcceptances())


def _held(
    acceptance_id: str, disposition: str, *commits: str, withdrawn: bool = False
) -> Acceptance:
    return Acceptance(
        "app",
        "develop",
        acceptance_id,
        disposition=disposition,
        withdrawn_at="2026-12-16T00:00:00Z" if withdrawn else None,
        commits=[Covered(c) for c in commits],
    )


def test_approved_and_closed_acceptances_are_in_effect() -> None:
    found = in_effect([_held("A-1", "approved", "a"), _held("A-2", "closed", "b")])
    assert found == {"a": "A-1", "b": "A-2"}


def test_proposed_deferred_disapproved_and_withdrawn_are_not() -> None:
    held = [
        _held("A-1", "proposed", "a"),
        _held("A-2", "deferred", "b"),
        _held("A-3", "disapproved", "c"),
        _held("A-4", "approved", "d", withdrawn=True),
    ]
    assert in_effect(held) == {}


def test_a_commit_two_acceptances_cover_names_the_later() -> None:
    held = [_held("A-10", "approved", "a"), _held("A-2", "approved", "a")]
    assert in_effect(held) == {"a": "A-10"}


def test_times_and_days_convert_at_the_boundary_and_back() -> None:
    at = convert.to_time("2026-12-15T21:04:05Z")
    assert at is not None and at.tzinfo is None
    assert convert.from_time(at) == "2026-12-15T21:04:05Z"
    assert convert.from_day(convert.to_day("2027-01-31")) == "2027-01-31"
    assert convert.to_time("") is None and convert.to_day(None) is None
