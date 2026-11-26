from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from cmdbkit import database, settings


class Cursor:
    """Stands in for a driver cursor that answers each statement with its rows and other results."""

    def __init__(self, rows: list[list[object]], sets: int = 1) -> None:
        self.rows = rows
        self.sets = sets
        self.description = [("x",)] if rows else None

    def execute(self, text: str, values: tuple[Any, ...] = ()) -> None:
        pass

    def fetchall(self) -> list[list[object]]:
        return self.rows

    def fetchone(self) -> list[object] | None:
        return self.rows[0] if self.rows else None

    def nextset(self) -> bool:
        self.sets -= 1
        return self.sets > 0


class LateRefusing(Cursor):
    """Stands in for a cursor whose procedure's refusal comes when its other results are read."""

    def nextset(self) -> bool:
        raise OSError("Property cannot be added. Property 'MS_Description' already exists")


class Connection:
    """Stands in for a connection that hands out one cursor."""

    def __init__(self, cursor: Cursor) -> None:
        self.given = cursor

    def cursor(self) -> Cursor:
        return self.given


@pytest.mark.parametrize(
    "call",
    [
        lambda c, t: database.run(c, [t]),
        lambda c, t: database.query(c, t),
        lambda c, t: database.execute(c, t, (1,)),
    ],
    ids=["run", "query", "execute"],
)
def test_a_procedure_the_server_refuses_after_it_starts_is_named_by_its_first_line(
    call: Callable[[Any, str], object],
) -> None:
    with pytest.raises(
        database.Refusal, match="^EXEC sp_addextendedproperty: Property cannot be added"
    ):
        call(Connection(LateRefusing([])), "EXEC sp_addextendedproperty\n@name = N'MS_Description'")


def test_a_query_returns_its_rows_and_reads_past_its_other_results() -> None:
    cursor = Cursor([[1, "Site A"], [2, "Site B"]], sets=3)
    assert database.query(Connection(cursor), "SELECT 1") == [(1, "Site A"), (2, "Site B")]
    assert cursor.sets == 0


def test_run_reads_past_each_statement_s_other_results_and_counts_the_statements() -> None:
    cursor = Cursor([], sets=2)
    assert database.run(Connection(cursor), ["CREATE TABLE a (x int);"]) == 1
    assert cursor.sets == 0


WINDOWS = """
[workspace]
name = "local"
network = "unclassified"

[database]
server = "db-host"
port = 14335
name = "CM"
authentication = "windows"

[model]
folder = "model"
"""


class Sspi:
    """Stands in for the driver's Windows sign-in, which constructs only on Windows."""

    def __init__(self, **given: Any) -> None:
        self.given = given


def test_a_windows_sign_in_names_the_server_and_port_so_its_target_is_the_sql_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import pytds.login

    monkeypatch.setattr(pytds.login, "SspiAuth", Sspi)
    (tmp_path / "settings.toml").write_text(WINDOWS, encoding="utf-8")
    (tmp_path / "model").mkdir()
    found = database.sign_in(settings.load(tmp_path), {})
    assert found["auth"].given == {"server_name": "db-host", "port": 14335}


def test_the_settings_fill_kit_cores_place_of_the_sql_server(tmp_path: Path) -> None:
    from kitcore.sqlserver import Place

    (tmp_path / "settings.toml").write_text(WINDOWS, encoding="utf-8")
    (tmp_path / "model").mkdir()
    assert database.place(settings.load(tmp_path)) == Place(
        "db-host", 14335, "windows", "", "CMDB_PASSWORD", ""
    )


def test_the_connection_code_is_kit_cores_one_copy() -> None:
    from kitcore import sqlserver

    assert database.query is sqlserver.query
    assert database.Unreachable is sqlserver.Unreachable
    assert database.Refusal is sqlserver.Refusal
