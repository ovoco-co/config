"""Release decisions on the records session: the contract, deciding, confirming, a build's file."""

import sqlite3
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from contracts import release_decisions as contract
from fakes.records import FakeRecords
from fakes.release_decisions import FakeReleaseDecisions

from cmkit.database import records
from cmkit.database.release_decisions import (
    BASELINE_CONFIRMED,
    PROMOTION,
    ReleaseDecision,
    ReleaseDecisions,
)
from cmkit.governance import approvals, decisions_file, settle
from cmkit.release import baseline, shipping
from cmkit.store import store


class Settings:
    """The settings a release decision reads: the repository and the repositories."""

    def require_repository(self) -> str:
        return "app"

    def repositories(self) -> list[tuple[str, str]]:
        return [("app", "develop")]


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    store.create(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute(
            "INSERT INTO tag (name, repository, commit_id) VALUES (?,?,?)",
            ("v1.0", "lib", "a" * 40),
        )
    return tmp_path


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fake_keeps_the_contract(check: Callable[[ReleaseDecisions], None]) -> None:
    check(FakeReleaseDecisions())


def test_a_release_s_records_are_kept_for_the_tag_s_repository(folder: Path) -> None:
    assert baseline.repository_of(Settings(), folder, "v1.0") == "lib"  # type: ignore[arg-type]
    assert baseline.repository_of(Settings(), folder, "v9.9") == "app"  # type: ignore[arg-type]


def test_a_decision_is_kept_and_committed(held: FakeRecords, folder: Path) -> None:
    shipping.decide(Settings(), folder, "v1.0", PROMOTION, "Lead", "go", "t1", False)  # type: ignore[arg-type]
    (kept,) = held.release_decisions.of_release("lib", "v1.0")
    assert (kept.kind, kept.decided_by, kept.text) == (PROMOTION, "Lead", "go")
    assert held.commits == 1


def test_a_confirmation_stands_while_the_tag_marks_its_commit(
    held: FakeRecords, folder: Path
) -> None:
    settings = Settings()
    assert baseline.confirmation(settings, folder, "v1.0").state == "not confirmed"  # type: ignore[arg-type]
    confirmed = ReleaseDecision("lib", "v1.0", BASELINE_CONFIRMED, "Lead", "ok", "t", "a" * 40)
    held.release_decisions.put(confirmed)
    assert baseline.confirmation(settings, folder, "v1.0").state == "confirmed"  # type: ignore[arg-type]
    confirmed.commit_id = "b" * 40
    held.release_decisions.put(confirmed)
    assert baseline.confirmation(settings, folder, "v1.0").state == "withdrawn"  # type: ignore[arg-type]


def test_confirmations_are_approvals_and_reach_a_build(held: FakeRecords) -> None:
    held.release_decisions.put(ReleaseDecision("app", "v1.0", BASELINE_CONFIRMED, "Lead", "ok"))
    held.release_decisions.put(ReleaseDecision("app", "v1.0", PROMOTION, "Lead", "go"))
    found = approvals._confirmations(Settings())  # type: ignore[arg-type]
    assert [(row[0], row[1]) for row in found] == [("baseline confirmed", "v1.0")]
    releases = settle._releases("app")
    file = decisions_file.FileReleaseDecisions("app", releases)
    assert [d.kind for d in file.of_release("APP", "v1.0")] == [BASELINE_CONFIRMED]
    with pytest.raises(decisions_file.ReadOnly):
        file.put(ReleaseDecision("app", "v1.0", PROMOTION))
