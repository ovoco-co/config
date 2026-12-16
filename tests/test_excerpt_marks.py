"""Excerpt marks on the records session: the contract, marking, replacing, and clearing."""

from collections.abc import Callable, Iterator

import pytest
from contracts import excerpt_marks as contract
from fakes.excerpt_marks import FakeExcerptMarks
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.database.excerpt_marks import ExcerptMarks, collection_of
from cmkit.excerpt import components


class Settings:
    """The settings a mark reads: the collection."""

    def require_work_tracking(self) -> tuple[str, str]:
        return "https://ado.example/defaultcollection/", "App"


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fake_keeps_the_contract(check: Callable[[ExcerptMarks], None]) -> None:
    check(FakeExcerptMarks())


def test_a_collection_is_kept_with_no_trailing_slash() -> None:
    assert collection_of("https://ado.example/dc/") == "https://ado.example/dc"


def test_marking_replacing_and_clearing(held: FakeRecords) -> None:
    settings = Settings()
    assert components.mark(settings, 42, "Billing", "none", "Lead", "t1") is None  # type: ignore[arg-type]
    replaced = components.mark(settings, 42, "billing", "still none", "Other", "t2")  # type: ignore[arg-type]
    assert replaced == ("Lead", "none")
    (kept,) = held.excerpt_marks.on_change("https://ado.example/defaultcollection", 42)
    assert kept.marked_by == "Other"
    assert components.clear(settings, 42, "BILLING") is True  # type: ignore[arg-type]
    assert components.clear(settings, 42, "Billing") is False  # type: ignore[arg-type]
    assert held.commits == 4
