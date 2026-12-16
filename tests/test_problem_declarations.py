"""Problem declarations on the records session: the contract, declaring, and declaring again."""

import sqlite3
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from contracts import problem_declarations as contract
from fakes.problem_declarations import FakeProblemDeclarations
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.database.problem_declarations import ProblemDeclarations
from cmkit.governance import decisions_file
from cmkit.release import baseline
from cmkit.store import store


class Settings:
    """The settings a declaration reads."""

    categories: dict[str, str] = {}
    defect_types = ("Bug",)

    def require_repository(self) -> str:
        return "app"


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
            "INSERT INTO tag (name, repository, commit_id, tagged_at) VALUES (?,?,?,?)",
            ("v1.0", "app", "a" * 40, "2026-12-10T12:00:00Z"),
        )
        db.execute(
            "INSERT INTO work_item (id, rev, type, title, state, changed) VALUES (?,?,?,?,?,?)",
            (7, 1, "Bug", "Crash on save", "Active", "2026-12-01T00:00:00Z"),
        )
    return tmp_path


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fake_keeps_the_contract(check: Callable[[ProblemDeclarations], None]) -> None:
    check(FakeProblemDeclarations())


def test_declaring_then_declaring_again(held: FakeRecords, folder: Path) -> None:
    settings: Any = Settings()
    made = baseline.declare(settings, folder, "v1.0", "t1", False)
    assert [p.number for p in made.problems] == [7]
    assert baseline.declare(settings, folder, "v1.0", "t2", False).recorded_at == "t1"
    again = baseline.declare(
        settings, folder, "v1.0", "t3", False, again=baseline.Again("Lead", "missed one")
    )
    assert again.number == 2
    found = baseline.declaration(settings, folder, "v1.0")
    assert found is not None and found.number == 2
    assert [(w.number, w.by) for w in found.withdrawn] == [(1, "Lead")]
    assert held.commits == 2


def test_a_dry_run_declares_nothing(held: FakeRecords, folder: Path) -> None:
    baseline.declare(Settings(), folder, "v1.0", "t1", True)  # type: ignore[arg-type]
    assert baseline.declaration(Settings(), folder, "v1.0") is None  # type: ignore[arg-type]
    assert held.commits == 0


def test_a_build_reads_no_declaration_and_makes_none() -> None:
    none = decisions_file.NoProblemDeclarations()
    assert none.of_release("app", "v1.0") == []
    with pytest.raises(decisions_file.ReadOnly):
        none.add(None)  # type: ignore[arg-type]
