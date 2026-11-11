"""The connection to SQL Server, the one module that names the driver."""

import logging
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from cmkit.errors import Failure
from cmkit.settings import SqlServer

LOGIN_TIMEOUT = 15
# The driver logs its retries; with no handler of its own they would print on the terminal
logging.getLogger("pytds").addHandler(logging.NullHandler())


def sign_in(place: SqlServer, environ: Mapping[str, str]) -> dict[str, Any]:
    """Return the driver's sign-in arguments for the place's way of signing in.

    Outcomes: the Windows sign-in or the SQL login, with the certificate check where the place
    names a certificate; a Failure where the password variable is not set or the certificate
    file is absent.
    """
    checked = encryption(place)
    if place.authentication == "windows":
        import pytds.login

        auth = pytds.login.SspiAuth(server_name=place.server, port=place.port)
        return {"auth": auth, **checked}
    password = environ.get(place.password_variable, "")
    if not password:
        raise Failure(f"{place.password_variable} is not set")
    return {"user": place.user, "password": password, **checked}


def encryption(place: SqlServer) -> dict[str, Any]:
    """Return the driver's arguments that encrypt and check the connection, where a file is named.

    Outcomes: none without a certificate; the file and the name check with one; a Failure where
    the file is absent.
    """
    if not place.certificate:
        return {}
    if not Path(place.certificate).is_file():
        raise Failure(f"No certificate file: {place.certificate}")
    return {"cafile": place.certificate, "validate_host": True}


def reason(error: Exception) -> str:
    """Return why the server refused a connection, in its own words.

    Outcomes: a driver error's message, which is its first argument; no answer within the time
    for a time-out; the error's text otherwise.
    """
    if isinstance(error, TimeoutError):
        return f"no answer within {LOGIN_TIMEOUT} seconds"
    if error.args and isinstance(error.args[0], str) and error.args[0]:
        return error.args[0]
    return str(error) or type(error).__name__


def checks(place: SqlServer) -> str:
    """Return what to check on a refused connection that names a certificate, or nothing."""
    if not place.certificate:
        return ""
    return (
        f". Check that {place.certificate} is the certificate of the authority that signed the"
        f" server's certificate, and that the server line, {place.server}, is the name on the"
        " server's certificate"
    )


@contextmanager
def connect(
    place: SqlServer, database: str, environ: Mapping[str, str], autocommit: bool = True
) -> Iterator[Any]:
    """Yield a connection to one database of the place's server, and close it after use."""
    import pytds

    where = f"{database} on {place.server}:{place.port}"
    try:
        arguments = sign_in(place, environ)
    except Failure as error:
        raise Failure(f"Cannot reach {where}: {error}") from error
    try:
        connection = pytds.connect(
            dsn=place.server,
            port=place.port,
            database=database,
            autocommit=autocommit,
            login_timeout=LOGIN_TIMEOUT,
            disable_connect_retry=True,
            **arguments,
        )
    except Exception as error:
        raise Failure(f"Cannot reach {where}: {reason(error)}{checks(place)}") from error
    try:
        yield connection
    finally:
        connection.close()


def answered[T](cursor: Any, text: str, values: tuple[Any, ...], read: Callable[[Any], T]) -> T:
    """Return what a statement reads, raising Failure on a refusal, a procedure's included."""
    try:
        cursor.execute(text, values) if values else cursor.execute(text)
        found = read(cursor)
        while cursor.nextset():
            pass
    except Exception as error:
        raise Failure(f"{text.splitlines()[0]}: {error}") from error
    return found


def run(connection: Any, statements: list[str]) -> int:
    """Run statements in order, and raise naming the first one the server refuses."""
    cursor = connection.cursor()
    for statement in statements:
        answered(cursor, statement, (), lambda _: None)
    return len(statements)


def query(connection: Any, text: str, values: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    """Return the rows a statement reads."""
    return answered(
        connection.cursor(), text, values, lambda c: [tuple(row) for row in c.fetchall()]
    )


def execute(connection: Any, text: str, values: tuple[Any, ...] = ()) -> tuple[Any, ...] | None:
    """Run one statement with its values, and return the first row it returns, if any."""
    row = answered(
        connection.cursor(), text, values, lambda c: c.fetchone() if c.description else None
    )
    return tuple(row) if row is not None else None


@contextmanager
def transaction(connection: Any) -> Iterator[None]:
    """Commit what the block runs, or roll all of it back where the block raises."""
    try:
        yield
    except BaseException:
        connection.rollback()
        raise
    connection.commit()
