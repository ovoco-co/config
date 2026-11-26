from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytds
import pytds.login
import pytest
from kitcore import sqlserver
from kitcore.errors import Failure

SECRET = "not-a-real-password"
LOGIN = sqlserver.Place("db-host", 1433, "sql", "loader", "PW")


class Connection:
    """Stands in for a `pytds` connection, which is its own cursor.

    It records each commit and rollback in `ended`, and whether it was closed. A test's stand-in
    overrides `answer` to give the rows a statement reads, or to refuse it, and `nextset` where
    the statement has further results.
    """

    def __init__(self) -> None:
        self.ended: list[str] = []
        self.closed = False
        self.rows: list[list[Any]] = []
        self.description: tuple[str, ...] | None = None

    def answer(self, text: str, values: tuple[Any, ...]) -> list[list[Any]]:
        return []

    def cursor(self) -> "Connection":
        return self

    def execute(self, text: str, values: tuple[Any, ...] = ()) -> None:
        self.rows = self.answer(text, tuple(values))
        self.description = ("column",) if self.rows else None

    def fetchall(self) -> list[list[Any]]:
        return self.rows

    def fetchone(self) -> list[Any] | None:
        return self.rows[0] if self.rows else None

    def nextset(self) -> bool:
        return False

    def commit(self) -> None:
        self.ended.append("commit")

    def rollback(self) -> None:
        self.ended.append("rollback")

    def close(self) -> None:
        self.closed = True


class Sspi:
    """Stands in for the driver's Windows sign-in, which constructs only on Windows."""

    def __init__(self, **given: Any) -> None:
        self.given = given


def test_a_sql_login_passes_the_user_and_the_password_from_the_named_variable() -> None:
    assert sqlserver.sign_in(LOGIN, {"PW": SECRET}) == {"user": "loader", "password": SECRET}


def test_a_windows_sign_in_names_the_server_and_port_and_reads_no_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(pytds.login, "SspiAuth", Sspi)
    found = sqlserver.sign_in(sqlserver.Place("db-host", 14335, "windows", "", ""), {})
    assert list(found) == ["auth"]
    assert found["auth"].given == {"server_name": "db-host", "port": 14335}


@pytest.mark.parametrize("environ", [{}, {"PW": ""}])
def test_a_password_variable_unset_or_empty_is_refused_naming_it(environ: dict[str, str]) -> None:
    with pytest.raises(sqlserver.Refused, match="PW is not set"):
        sqlserver.sign_in(LOGIN, environ)


def test_a_refusal_of_the_sign_in_is_a_failure_a_command_reports() -> None:
    assert issubclass(sqlserver.Refused, Failure)
    assert issubclass(sqlserver.Unreachable, Failure)
    assert issubclass(sqlserver.Refusal, Failure)


def test_no_certificate_gives_no_encryption_arguments() -> None:
    assert sqlserver.encryption(LOGIN) == {}


def test_a_certificate_gives_its_file_and_the_name_check(tmp_path: Path) -> None:
    certificate = tmp_path / "authority.cer"
    certificate.write_text("certificate", encoding="utf-8")
    place = sqlserver.Place("db-host", 1433, "sql", "loader", "PW", str(certificate))
    assert sqlserver.encryption(place) == {"cafile": str(certificate), "validate_host": True}


def test_a_certificate_file_that_is_absent_is_refused_naming_it(tmp_path: Path) -> None:
    absent = tmp_path / "absent.cer"
    place = sqlserver.Place("db-host", 1433, "sql", "loader", "PW", str(absent))
    with pytest.raises(sqlserver.Refused, match="No certificate file"):
        sqlserver.encryption(place)


def test_no_certificate_gives_nothing_to_check() -> None:
    assert sqlserver.checks(LOGIN) == ""


def test_a_certificate_names_the_file_and_the_server_line_to_check() -> None:
    place = sqlserver.Place("db-host", 1433, "sql", "loader", "PW", "C:/certs/authority.cer")
    assert sqlserver.checks(place) == (
        ". Check that C:/certs/authority.cer is the certificate of the authority that signed the"
        " server's certificate, and that the server line, db-host, is the name on the server's"
        " certificate"
    )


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
    ids=["driver error", "time-out", "other error"],
)
def test_a_refused_connection_gives_the_servers_reason_in_words(
    monkeypatch: pytest.MonkeyPatch, raised: Exception, reason: str
) -> None:
    def refusing(**_: object) -> None:
        raise raised

    monkeypatch.setattr(pytds, "connect", refusing)
    with pytest.raises(sqlserver.Unreachable) as caught:
        with sqlserver.connect(LOGIN, "W", {"PW": SECRET}):
            pass
    assert str(caught.value) == f"Cannot reach W on db-host:1433: {reason}"


def test_an_error_with_no_text_is_named_by_its_kind() -> None:
    assert sqlserver.reason(ConnectionResetError()) == "ConnectionResetError"


def test_a_sign_in_refused_before_the_driver_runs_names_where_and_why() -> None:
    with pytest.raises(
        sqlserver.Unreachable, match="^Cannot reach W on db-host:1433: PW is not set$"
    ):
        with sqlserver.connect(LOGIN, "W", {}):
            pass


def test_a_connection_gives_the_driver_the_server_port_database_sign_in_and_autocommit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    given: dict[str, object] = {}
    opened = Connection()

    def connect(**arguments: object) -> Connection:
        given.update(arguments)
        return opened

    monkeypatch.setattr(pytds, "connect", connect)
    with sqlserver.connect(LOGIN, "Warehouse", {"PW": SECRET}, autocommit=False) as connection:
        assert connection is opened
    assert given == {
        "dsn": "db-host",
        "port": 1433,
        "database": "Warehouse",
        "autocommit": False,
        "login_timeout": 15,
        "disable_connect_retry": True,
        "user": "loader",
        "password": SECRET,
    }
    assert opened.closed


class Refusing(Connection):
    """Stands in for the driver's connection; its cursor refuses every statement."""

    def answer(self, text: str, values: tuple[Any, ...]) -> list[list[Any]]:
        raise OSError("Invalid object name")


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


class LateRefusing(Answering):
    """Stands in for a cursor whose procedure's refusal comes when its other results are read."""

    def nextset(self) -> bool:
        raise OSError("Property cannot be added. Property 'MS_Description' already exists")


CALLS = [
    lambda c, t: sqlserver.run(c, [t]),
    lambda c, t: sqlserver.query(c, t),
    lambda c, t: sqlserver.execute(c, t, (1,)),
]


@pytest.mark.parametrize("call", CALLS, ids=["run", "query", "execute"])
def test_a_statement_the_server_refuses_is_named_by_its_first_line(
    call: Callable[[Any, str], object],
) -> None:
    with pytest.raises(
        sqlserver.Refusal, match="^UPDATE \\[wh\\].\\[dim_site\\]: Invalid object name"
    ):
        call(Refusing(), "UPDATE [wh].[dim_site]\nSET [is_current] = 0")


@pytest.mark.parametrize("call", CALLS, ids=["run", "query", "execute"])
def test_a_procedure_the_server_refuses_after_it_starts_is_named_by_its_first_line(
    call: Callable[[Any, str], object],
) -> None:
    with pytest.raises(
        sqlserver.Refusal, match="^EXEC sp_addextendedproperty: Property cannot be added"
    ):
        call(LateRefusing([]), "EXEC sp_addextendedproperty\n@name = N'MS_Description'")


def test_run_counts_the_statements_it_ran() -> None:
    assert sqlserver.run(Connection(), ["CREATE TABLE a (x int);", "DROP TABLE a;"]) == 2


def test_a_query_returns_each_row_as_a_tuple_and_reads_past_its_other_results() -> None:
    answering = Answering([[1, "Site A"], [2, "Site B"]], sets=3)
    assert sqlserver.query(answering, "SELECT 1") == [(1, "Site A"), (2, "Site B")]
    assert answering.sets == 0


def test_a_statement_returns_its_first_row() -> None:
    assert sqlserver.execute(Answering([[7]]), "INSERT", (1,)) == (7,)


def test_a_statement_with_no_rows_returns_none() -> None:
    assert sqlserver.execute(Answering([]), "UPDATE", (1,)) is None


def test_a_transaction_commits_a_block_that_ends() -> None:
    connection = Connection()
    with sqlserver.transaction(connection):
        pass
    assert connection.ended == ["commit"]


def test_a_transaction_rolls_back_a_block_that_raises_and_the_error_goes_on() -> None:
    connection = Connection()
    with pytest.raises(Failure, match="refused"):
        with sqlserver.transaction(connection):
            raise Failure("refused")
    assert connection.ended == ["rollback"]


def test_the_drivers_own_log_lines_do_not_reach_the_terminal(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import logging
    import sys

    # As in a run of a kit: no handler on the root logger, the last resort writing to stderr
    monkeypatch.setattr(logging.getLogger(), "handlers", [])
    monkeypatch.setattr(logging, "lastResort", logging.StreamHandler(sys.stderr))

    def warning_then_timeout(**_: object) -> None:
        logging.getLogger("pytds.utils").warning("Work attempt exceeded it's allocated time")
        raise TimeoutError()

    monkeypatch.setattr(pytds, "connect", warning_then_timeout)
    with pytest.raises(sqlserver.Unreachable):
        with sqlserver.connect(LOGIN, "W", {"PW": SECRET}):
            pass
    assert capsys.readouterr().err == ""
