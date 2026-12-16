"""Governance's acceptances over the records session: deciding them, and a build's file of them."""

from collections.abc import Iterator

import pytest
from fakes.records import FakeRecords

from cmkit.change import listing
from cmkit.database import records
from cmkit.database.acceptances import Acceptance, Covered
from cmkit.governance import acceptance, decisions_file, settle


class Line:
    """The settings governance reads to find the branch: the repository and its branch."""

    integration_branch = "develop"

    def require_repository(self) -> str:
        return "app"


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def _approved(acceptance_id: str = "A-1", **more: object) -> Acceptance:
    fields: dict[str, object] = {
        "disposition": "approved",
        "justification": "a reason",
        "decided_by": "Lead",
        "decided_at": "2026-12-16T09:00:00Z",
        "commits": [Covered("aaaaaaaa1111", "flagged", "a reason", "Lead", "2026-12-16T09:00:00Z")],
    }
    fields.update(more)
    return Acceptance("app", "develop", acceptance_id, **fields)  # type: ignore[arg-type]


def test_the_listing_reads_the_commits_acceptances_cover(held: FakeRecords) -> None:
    held.acceptances.add(_approved())
    assert listing.accepted_commits(listing.Line("app", "develop")) == {"aaaaaaaa1111"}
    assert listing.covering(listing.Line("app", "develop")) == {"aaaaaaaa": "A-1"}


def test_withdrawing_an_acceptance_keeps_it_and_commits(held: FakeRecords) -> None:
    held.acceptances.add(_approved())
    assert acceptance.withdraw(Line(), "A-1", "Lead", "2026-12-17T00:00:00Z", False) == "A-1"  # type: ignore[arg-type]
    kept = held.acceptances.get("app", "develop", "A-1")
    assert kept is not None and kept.withdrawn_by == "Lead"
    assert held.commits == 1
    assert listing.accepted_commits(listing.Line("app", "develop")) == set()


def test_a_dry_run_withdraws_nothing(held: FakeRecords) -> None:
    held.acceptances.add(_approved())
    acceptance.withdraw(Line(), "A-1", "Lead", "2026-12-17T00:00:00Z", True)  # type: ignore[arg-type]
    kept = held.acceptances.get("app", "develop", "A-1")
    assert kept is not None and kept.withdrawn_at is None
    assert held.commits == 0


def test_withdraw_takes_an_acceptance_s_identifier_alone(held: FakeRecords) -> None:
    with pytest.raises(settle.Refused, match="not an acceptance's identifier"):
        acceptance.withdraw(Line(), "aaaaaaaa", "Lead", "now", False)  # type: ignore[arg-type]


def test_rescheduling_sets_the_due_day_and_notes_it(held: FakeRecords) -> None:
    held.acceptances.add(_approved(due="2027-01-31"))
    acceptance.reschedule(
        Line(),  # type: ignore[arg-type]
        None,  # type: ignore[arg-type]
        "A-1",
        "2027-02-28",
        "Lead",
        "2026-12-17T00:00:00Z",
        False,
    )
    kept = held.acceptances.get("app", "develop", "A-1")
    assert kept is not None and kept.due == "2027-02-28"
    assert kept.due_note is not None and "2027-02-28" in kept.due_note


def test_the_period_in_effect_is_the_approved_one_ending_latest(held: FakeRecords) -> None:
    held.acceptances.add(_approved("A-1", effectivity="period", until="2027-01-15", commits=[]))
    held.acceptances.add(_approved("A-2", effectivity="period", until="2027-02-15", commits=[]))
    held.acceptances.add(
        _approved("A-3", effectivity="period", until="2027-03-15", disposition="proposed")
    )
    assert acceptance.period(listing.Line("app", "develop")) == ("A-2", "2027-02-15")


def test_the_decisions_file_gives_back_what_export_wrote(held: FakeRecords) -> None:
    held.acceptances.add(_approved())
    held.acceptances.add(_approved("A-2", disposition="proposed"))
    stored = held.acceptances.on_branch("app", "develop")
    given = [settle._written(a) for a in stored]
    accepted = settle._accepted(stored)
    assert [a["acceptance"] for a in accepted] == ["A-1"]
    file = decisions_file.FileAcceptances("app", "develop", given, accepted)
    read = file.on_branch("APP", "develop")
    assert [a.acceptance_id for a in read] == ["A-1", "A-2"]
    assert read[0].commits[0].accepted_by == "Lead"
    assert file.on_branch("other", "develop") == []


def test_a_build_s_decisions_file_records_nothing() -> None:
    file = decisions_file.FileAcceptances("app", "develop", [], [])
    with pytest.raises(decisions_file.ReadOnly):
        file.add(_approved())
    with pytest.raises(decisions_file.ReadOnly):
        file.next_id()


def test_a_command_with_no_records_set_is_refused() -> None:
    with pytest.raises(records.NoRecords):
        records.current()
