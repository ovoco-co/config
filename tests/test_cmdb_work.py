"""The CMDB's unit of work: one transaction, with the last write stamped where anything ran."""

from typing import Any

import pytest
from cmdbkit.sets import guard, work


class FakeConnection:
    """A connection that records the statements run on it, and its commit or rollback."""

    def __init__(self) -> None:
        self.events: list[str] = []
        self.description = None

    def cursor(self) -> "FakeConnection":
        return self

    def execute(self, text: str, *_: Any) -> "FakeConnection":
        self.events.append("stamp" if text == guard.stamp_statement() else text)
        return self

    def nextset(self) -> bool:
        return False

    def commit(self) -> None:
        self.events.append("commit")

    def rollback(self) -> None:
        self.events.append("rollback")


def test_a_write_is_stamped_before_the_commit() -> None:
    connection = FakeConnection()
    with work.writing(connection) as writes:
        writes.execute("DELETE FROM [cm].[x] WHERE [id] = ?", (1,))
    assert connection.events == ["DELETE FROM [cm].[x] WHERE [id] = ?", "stamp", "commit"]
    assert writes.written == 1


def test_nothing_written_commits_with_no_stamp_unless_always() -> None:
    quiet, rebuilt = FakeConnection(), FakeConnection()
    with work.writing(quiet) as writes:
        writes.wrote(0)
    with work.writing(rebuilt, always=True):
        pass
    assert quiet.events == ["commit"]
    assert rebuilt.events == ["stamp", "commit"]


def test_a_raise_keeps_nothing_and_stamps_nothing() -> None:
    connection = FakeConnection()
    with pytest.raises(RuntimeError), work.writing(connection) as writes:
        writes.wrote(3)
        raise RuntimeError("refused")
    assert connection.events == ["rollback"]
