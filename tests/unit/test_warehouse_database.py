from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytds
import pytds.login
import pytest

from cmkit import settings
from cmkit.errors import Failure
from cmkit.warehouse import database
from tests.unit.warehouse_driver import Connection

BASE = '[workspace]\nname = "Demo"\nnetwork = "office"\n[warehouse]\nserver = "db-host"\n'
SECRET = "not-a-real-password"


def warehouse(tmp_path: Path, lines: str) -> settings.SqlServer:
    (tmp_path / "settings.toml").write_text(BASE + 'cm_database = "CM"\n' + lines)
    return settings.load(tmp_path).warehouse_place


def test_a_sql_login_passes_the_user_and_the_password_from_the_named_variable(
    tmp_path: Path,
) -> None:
    found = warehouse(tmp_path, 'user = "loader"\npassword_variable = "WH_SECRET"\n')
    assert database.sign_in(found, {"WH_SECRET": SECRET}) == {"user": "loader", "password": SECRET}


class Sspi:
    """Stands in for the driver's Windows sign-in, which constructs only on Windows."""

    def __init__(self, **given: Any) -> None:
        self.given = given


def test_a_windows_sign_in_passes_the_drivers_windows_sign_in_and_reads_no_password(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pytds.login, "SspiAuth", Sspi)
    found = database.sign_in(warehouse(tmp_path, 'authentication = "windows"\n'), {})
    assert list(found) == ["auth"]
    assert isinstance(found["auth"], Sspi)


def test_a_windows_sign_in_names_the_server_and_port_so_its_target_is_the_sql_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pytds.login, "SspiAuth", Sspi)
    found = database.sign_in(warehouse(tmp_path, 'authentication = "windows"\nport = 14335\n'), {})
    assert found["auth"].given == {"server_name": "db-host", "port": 14335}


@pytest.mark.parametrize("environ", [{}, {"WH_SECRET": ""}])
def test_a_password_variable_unset_or_empty_is_refused_naming_it(
    tmp_path: Path, environ: dict[str, str]
) -> None:
    found = warehouse(tmp_path, 'user = "loader"\npassword_variable = "WH_SECRET"\n')
    with pytest.raises(Failure, match="WH_SECRET"):
        database.sign_in(found, environ)


def refuse(**_: object) -> None:
    raise OSError("connection refused")


def test_a_connection_the_driver_refuses_names_the_server_port_and_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pytds, "connect", refuse)
    found = warehouse(tmp_path, 'user = "loader"\n')
    with pytest.raises(Failure) as caught:
        with database.connect(found, "Warehouse", {"CM_WAREHOUSE_PASSWORD": SECRET}):
            pass
    assert str(caught.value) == "Cannot reach Warehouse on db-host:1433: connection refused"


class Closing(Connection):
    """Stands in for the driver's connection where only its closing matters."""


def test_a_connection_gives_the_driver_the_server_port_database_sign_in_and_autocommit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    given: dict[str, object] = {}
    opened = Closing()

    def connect(**arguments: object) -> Closing:
        given.update(arguments)
        return opened

    monkeypatch.setattr(pytds, "connect", connect)
    found = warehouse(tmp_path, 'user = "loader"\n')
    with database.connect(found, "Warehouse", {"CM_WAREHOUSE_PASSWORD": SECRET}) as connection:
        assert connection is opened
    assert given == {
        "dsn": "db-host",
        "port": 1433,
        "database": "Warehouse",
        "autocommit": True,
        "login_timeout": 15,
        "disable_connect_retry": True,
        "user": "loader",
        "password": SECRET,
    }
    assert opened.closed


def test_a_design_database_connects_with_its_own_server_port_and_sign_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    given: dict[str, object] = {}

    def connect(**arguments: object) -> Closing:
        given.update(arguments)
        return Closing()

    monkeypatch.setattr(pytds, "connect", connect)
    place = settings.SqlServer("design-host", 14335, "sql", "reader", "PLN")
    with database.connect(place, "Planner_Design", {"PLN": SECRET}):
        pass
    assert (given["dsn"], given["port"], given["database"]) == (
        "design-host",
        14335,
        "Planner_Design",
    )
    assert (given["user"], given["password"]) == ("reader", SECRET)


class Refusing(Connection):
    """Stands in for the driver's connection; its cursor refuses every statement."""

    def answer(self, text: str, values: tuple[Any, ...]) -> list[list[Any]]:
        raise OSError("Invalid object name")


@pytest.mark.parametrize(
    "call",
    [
        lambda c, t: database.run(c, [t]),
        lambda c, t: database.query(c, t),
        lambda c, t: database.execute(c, t, (1,)),
    ],
)
def test_a_statement_the_server_refuses_is_named_by_its_first_line(
    call: Callable[[Any, str], object],
) -> None:
    with pytest.raises(Failure, match="^UPDATE \\[wh\\].\\[dim_site\\]: Invalid object name"):
        call(Refusing(), "UPDATE [wh].[dim_site]\nSET [is_current] = 0")


def test_a_transaction_commits_a_block_that_ends() -> None:
    connection = Connection()
    with database.transaction(connection):
        pass
    assert connection.ended == ["commit"]


def test_a_transaction_rolls_back_a_block_that_raises_and_the_error_goes_on() -> None:
    connection = Connection()
    with pytest.raises(Failure, match="refused"):
        with database.transaction(connection):
            raise Failure("refused")
    assert connection.ended == ["rollback"]


class Answering(Connection):
    """Stands in for the driver's connection; its cursor answers with the rows it was given."""

    def __init__(self, rows: list[list[object]], sets: int = 1) -> None:
        super().__init__()
        self.given, self.sets = rows, sets

    def answer(self, text: str, values: tuple[Any, ...]) -> list[list[Any]]:
        return self.given

    def nextset(self) -> bool:
        self.sets -= 1
        return self.sets > 0


def test_a_query_returns_each_row_as_a_tuple() -> None:
    assert database.query(Answering([[1, "Site A"], [2, "Site B"]]), "SELECT 1") == [
        (1, "Site A"),
        (2, "Site B"),
    ]


def test_a_statement_returns_its_first_row_or_none_and_reads_past_its_other_results() -> None:
    answering = Answering([[7]], sets=3)
    assert database.execute(answering, "INSERT", (1,)) == (7,)
    assert answering.sets == 0
    assert database.execute(Answering([]), "UPDATE", (1,)) is None


class LateRefusing(Answering):
    """Stands in for a cursor whose procedure's refusal comes when its other results are read."""

    def nextset(self) -> bool:
        raise OSError("Property cannot be added. Property 'MS_Description' already exists")


@pytest.mark.parametrize(
    "call",
    [
        lambda c, t: database.run(c, [t]),
        lambda c, t: database.query(c, t),
        lambda c, t: database.execute(c, t, (1,)),
    ],
)
def test_a_procedure_the_server_refuses_after_it_starts_is_named_by_its_first_line(
    call: Callable[[Any, str], object],
) -> None:
    with pytest.raises(Failure, match="^EXEC sp_addextendedproperty: Property cannot be added"):
        call(LateRefusing([]), "EXEC sp_addextendedproperty\n@name = N'MS_Description'")


@pytest.mark.parametrize(
    ("raised", "reason"),
    [
        (
            pytds.OperationalError('Cannot open database "W". Login failed.', None),
            'Cannot open database "W". Login failed.',
        ),
        (TimeoutError(), "no answer within 15 seconds"),
        (OSError("connection refused"), "connection refused"),
    ],
)
def test_a_refused_connection_gives_the_servers_reason_in_words(
    monkeypatch: pytest.MonkeyPatch, raised: Exception, reason: str
) -> None:
    def refusing(**_: object) -> None:
        raise raised

    monkeypatch.setattr(pytds, "connect", refusing)
    place = settings.SqlServer("db-host", 1433, "sql", "loader", "PW")
    with pytest.raises(Failure) as caught:
        with database.connect(place, "W", {"PW": SECRET}):
            pass
    assert str(caught.value) == f"Cannot reach W on db-host:1433: {reason}"


def test_the_drivers_own_log_lines_do_not_reach_the_terminal(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import logging
    import sys

    # As in a run of the kit: no handler on the root logger, the last resort writing to stderr
    monkeypatch.setattr(logging.getLogger(), "handlers", [])
    monkeypatch.setattr(logging, "lastResort", logging.StreamHandler(sys.stderr))

    def warning_then_timeout(**_: object) -> None:
        logging.getLogger("pytds.utils").warning("Work attempt exceeded it's allocated time")
        raise TimeoutError()

    monkeypatch.setattr(pytds, "connect", warning_then_timeout)
    place = settings.SqlServer("db-host", 1433, "sql", "loader", "PW")
    with pytest.raises(Failure):
        with database.connect(place, "W", {"PW": SECRET}):
            pass
    assert capsys.readouterr().err == ""
