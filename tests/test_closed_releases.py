"""Closed releases: the contract on the fake, the newest close, withdrawing, and a build's file."""

from collections.abc import Callable, Iterator

import pytest
from contracts import closed_releases as contract
from fakes.closed_releases import FakeClosedReleases
from fakes.records import FakeRecords

from cmkit.change import listing
from cmkit.database import closed_releases, records
from cmkit.database.closed_releases import ClosedRelease, ClosedReleases
from cmkit.governance import close, decisions_file, settle
from cmkit.release import load_tags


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


def _close(tag: str, at: str, commit: str = "c" * 40, **more: str) -> ClosedRelease:
    return ClosedRelease("app", "develop", tag, commit_id=commit, recorded_at=at, **more)


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fake_keeps_the_contract(check: Callable[[ClosedReleases], None]) -> None:
    check(FakeClosedReleases())


def test_the_newest_close_is_the_latest_not_withdrawn() -> None:
    closes = [
        _close("v1.0", "2026-12-01T00:00:00Z"),
        _close("v1.1", "2026-12-05T00:00:00Z"),
        _close("v1.2", "2026-12-09T00:00:00Z", withdrawn_at="2026-12-10T00:00:00Z"),
    ]
    found = closed_releases.newest(closes)
    assert found is not None and found.tag == "v1.1"
    assert closed_releases.newest([]) is None


def test_withdrawing_a_close_keeps_it_and_commits(held: FakeRecords) -> None:
    held.closed_releases.put(_close("v1.0", "2026-12-01T00:00:00Z"))
    close.withdraw(Line(), "v1.0", "Lead", "2026-12-02T00:00:00Z", False)  # type: ignore[arg-type]
    kept = held.closed_releases.get("app", "develop", "v1.0")
    assert kept is not None and kept.withdrawn_by == "Lead"
    assert held.commits == 1
    assert close.newest(listing.Line("app", "develop")) is None


def test_withdrawing_a_release_not_closed_is_refused(held: FakeRecords) -> None:
    with pytest.raises(settle.Refused, match="not closed"):
        close.withdraw(Line(), "v9.9", "Lead", "now", False)  # type: ignore[arg-type]


def test_a_moved_tag_is_found_only_in_the_repositories_loaded(held: FakeRecords) -> None:
    held.closed_releases.put(_close("v1.0", "2026-12-01T00:00:00Z", commit="a" * 40))
    other = ClosedRelease("other", "develop", "v1.0", commit_id="b" * 40, recorded_at="x")
    held.closed_releases.put(other)
    marks = {"v1.0": "a" * 40}
    assert load_tags._closed_moved(["app"], marks) == []
    assert load_tags._closed_moved(["app"], {"v1.0": "d" * 40}) == ["v1.0"]


def test_the_decisions_file_gives_back_what_export_wrote(held: FakeRecords) -> None:
    held.closed_releases.put(_close("v1.0", "2026-12-01T00:00:00Z", decided_by="Lead"))
    written = [settle._close_written(c) for c in held.closed_releases.on_branch("app", "develop")]
    file = decisions_file.FileClosedReleases("app", "develop", written)
    assert file.on_branch("APP", "develop") == held.closed_releases.on_branch("app", "develop")
    assert file.in_repository("other") == []
    with pytest.raises(decisions_file.ReadOnly):
        file.put(_close("v2.0", "now"))
