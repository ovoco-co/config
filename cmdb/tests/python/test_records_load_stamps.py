"""A row the load adds is written and changed at the same moment."""

from typing import Any

import pytest

from cmdbkit.records import load


def test_an_added_row_takes_both_stamps_from_one_reading_of_the_clock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[tuple[str, tuple[Any, ...]]] = []

    def execute(connection: Any, text: str, values: tuple[Any, ...] = ()) -> tuple[Any, ...]:
        sent.append((text, values))
        return (7,)

    monkeypatch.setattr(load.database, "execute", execute)
    assert load.insert(None, "version", "PLN 5.0.4", ["version_number"], ("5.0.4",)) == 7
    [(text, values)] = sent
    assert text.count("SYSUTCDATETIME()") == 1
    assert "[created_at], [updated_at]" in text
    assert "SELECT %s, %s, [clock].[now], [clock].[now] FROM (SELECT SYSUTCDATETIME()" in text
    assert values == ("PLN 5.0.4", "5.0.4")
