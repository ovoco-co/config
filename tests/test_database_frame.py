"""The frame of the system of record: numbered schema migrations and the unit of work."""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from kitcore import schema_migrations
from kitcore.schema_migrations import SchemaMigration

from cmkit.database import schema
from cmkit.database.unit import SqlServerUnitOfWork

STEPS = [SchemaMigration(1, "one"), SchemaMigration(2, "two"), SchemaMigration(3, "three")]


def test_migrations_must_be_numbered_from_one_in_order() -> None:
    with pytest.raises(schema_migrations.BadMigrations):
        schema_migrations.checked([SchemaMigration(1, "one"), SchemaMigration(3, "three")])


def test_pending_are_the_migrations_after_the_database_s_number() -> None:
    assert [m.number for m in schema_migrations.pending(1, STEPS)] == [2, 3]
    assert schema_migrations.pending(3, STEPS) == []


def test_a_database_ahead_of_the_kit_is_refused() -> None:
    with pytest.raises(schema_migrations.LaterSchema, match="migration 4"):
        schema_migrations.pending(4, STEPS, "cm-kit")


def test_the_kit_s_records_migrations_are_well_numbered() -> None:
    assert schema_migrations.checked(schema.MIGRATIONS) == schema.MIGRATIONS
    assert schema.SCHEMA == "records"


class FakeConnection:
    """A connection that records what the unit of work asked of it."""

    def __init__(self) -> None:
        self.events: list[str] = []

    def commit(self) -> None:
        self.events.append("commit")

    def rollback(self) -> None:
        self.events.append("rollback")


def _unit() -> tuple[SqlServerUnitOfWork, FakeConnection]:
    connection = FakeConnection()

    @contextmanager
    def opener() -> Iterator[FakeConnection]:
        yield connection
        connection.events.append("close")

    return SqlServerUnitOfWork(opener), connection


def test_a_committed_unit_of_work_keeps_its_changes() -> None:
    unit, connection = _unit()
    with unit:
        unit.commit()
    # the rollback after a commit has nothing left to drop
    assert connection.events == ["commit", "rollback", "close"]


def test_a_unit_of_work_left_without_a_commit_rolls_back() -> None:
    unit, connection = _unit()
    with unit:
        pass
    assert connection.events == ["rollback", "close"]


def test_a_unit_of_work_left_by_an_error_rolls_back_and_closes() -> None:
    unit, connection = _unit()
    with pytest.raises(RuntimeError), unit:
        raise RuntimeError("stop")
    assert connection.events == ["rollback", "close"]
