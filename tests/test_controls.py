"""The control days: the contract held against the fake, and recording one through governance."""

from collections.abc import Callable, Iterator

import pytest
from contracts import controls as contract
from fakes.controls import FakeControls
from fakes.records import FakeRecords

from cmkit.change import listing
from cmkit.database import records
from cmkit.database.controls import Controls
from cmkit.governance import control, decisions_file, policy


class Line:
    """The settings governance reads to find the branch."""

    integration_branch = "develop"

    def require_repository(self) -> str:
        return "app"


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fake_keeps_the_contract(check: Callable[[Controls], None]) -> None:
    check(FakeControls())


def test_recording_a_control_day_commits_it(held: FakeRecords) -> None:
    control.record(Line(), "2026-12-01", "Lead", "the rule starts", "2026-12-15T00:00:00Z", False)  # type: ignore[arg-type]
    assert listing.controlled_from(listing.Line("app", "develop")) == "2026-12-01"
    assert held.commits == 1
    assert policy._control(listing.Line("app", "develop")).startswith("from 2026-12-01")


def test_a_dry_run_records_no_control_day(held: FakeRecords) -> None:
    control.record(Line(), "2026-12-01", "Lead", "why", "now", True)  # type: ignore[arg-type]
    assert listing.controlled_from(listing.Line("app", "develop")) is None
    assert held.commits == 0


def test_a_day_after_today_is_refused(held: FakeRecords) -> None:
    with pytest.raises(control.Refused, match="after today"):
        control.record(Line(), "2999-01-01", "Lead", "why", "now", False)  # type: ignore[arg-type]


def test_the_decisions_file_gives_its_control_day_read_only() -> None:
    day = {"day": "2026-12-01", "by": "Lead", "reason": "why", "at": "2026-12-15T00:00:00Z"}
    file = decisions_file.FileControls("app", "develop", day)
    held = file.get("APP", "develop")
    assert held is not None and held.controlled_from == "2026-12-01"
    assert file.get("app", "main") is None
    assert decisions_file.FileControls("app", "develop", None).get("app", "develop") is None
    with pytest.raises(decisions_file.ReadOnly):
        file.put(held)
