"""The connection to SQL Server, the one module of the kits that names the driver.

The driver comes with the extra `sqlserver`, and is imported only when a sign-in or a connection
needs it, so kit-core without the extra still imports.
"""

import logging
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kitcore import credentials
from kitcore.errors import Failure

LOGIN_TIMEOUT = 15
# The driver logs its retries; with no handler of its own they would print on the terminal
logging.getLogger("pytds").addHandler(logging.NullHandler())


@dataclass(frozen=True)
class Place:
    """A SQL Server and the way a kit signs in to it."""

    server: str
    port: int
    authentication: str
    user: str
    password_variable: str
    certificate: str = ""


class Refused(Failure):
    """The place cannot be signed in to as stated. The message names the variable or the file."""


class Unreachable(Failure):
    """The server did not answer or refused the sign-in. The message names the server."""


class Refusal(Failure):
    """The server refused a statement. The message names the statement and the reason."""


def sign_in(place: Place, environ: Mapping[str, str]) -> dict[str, Any]:
    """Return the driver's sign-in arguments for the place's way of signing in.

    Outcomes: the Windows sign-in, named by the place's server and port, or the SQL login, each
    with the certificate check where the place names a certificate. The SQL login's password is
    the password variable's, or where the variable is not set, Credential Manager's cm-kit/ and
    the variable's name. Refused where neither has it, or the certificate file is absent.
    """
    checked = encryption(place)
    if place.authentication == "windows":
        import pytds.login

        auth = pytds.login.SspiAuth(server_name=place.server, port=place.port)
        return {"auth": auth, **checked}
    password = credentials.secret(place.password_variable, environ)
    if not password:
        raise Refused(credentials.missing(place.password_variable))
    return {"user": place.user, "password": password, **checked}


# The certificate line's value that accepts a connection with no encryption, said on purpose.
NO_CERTIFICATE = "none"


def encryption(place: Place) -> dict[str, Any]:
    """Return the driver's arguments that encrypt and check the connection, where a file is named.

    Outcomes: the file and the name check, where a certificate file is named; none, unencrypted,
    where the certificate line is "none", or where Windows signs in, which sends no password;
    Refused for a SQL login with no certificate line, since its password would cross the network
    in the clear, and where the named file is absent.
    """
    if place.certificate == NO_CERTIFICATE:
        return {}
    if not place.certificate:
        if place.authentication == "sql":
            raise Refused(
                f"A SQL login to {place.server} with no certificate line sends its password"
                " unencrypted; name the certificate of the authority that signed the server's"
                f' certificate, or write certificate = "{NO_CERTIFICATE}" to accept that'
            )
        return {}
    if not Path(place.certificate).is_file():
        raise Refused(f"No certificate file: {place.certificate}")
    return {"cafile": place.certificate, "validate_host": True}


def reason(error: Exception) -> str:
    """Return why the server refused a connection, in its own words.

    Outcomes: no answer within the time for a time-out; a driver error's message, which is its
    first argument; the error's text otherwise.
    """
    if isinstance(error, TimeoutError):
        return f"no answer within {LOGIN_TIMEOUT} seconds"
    if error.args and isinstance(error.args[0], str) and error.args[0]:
        return error.args[0]
    return str(error) or type(error).__name__


def checks(place: Place) -> str:
    """Return what to check on a refused connection that names a certificate, or nothing."""
    if not place.certificate or place.certificate == NO_CERTIFICATE:
        return ""
    return (
        f". Check that {place.certificate} is the certificate of the authority that signed the"
        f" server's certificate, and that the server line, {place.server}, is the name on the"
        " server's certificate"
    )


@contextmanager
def connect(
    place: Place, database: str, environ: Mapping[str, str], autocommit: bool = True
) -> Iterator[Any]:
    """Yield a connection to one database of the place's server, and close it after use.

    With `autocommit` false, the statements wait for `transaction` to commit them. Outcomes: the
    connection; Unreachable naming the database, the server, and the reason, where the sign-in is
    refused before the driver runs or the server does not answer.
    """
    import pytds

    where = f"{database} on {place.server}:{place.port}"
    try:
        arguments = sign_in(place, environ)
    except Refused as error:
        raise Unreachable(f"Cannot reach {where}: {error}") from error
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
        raise Unreachable(f"Cannot reach {where}: {reason(error)}{checks(place)}") from error
    try:
        yield connection
    finally:
        connection.close()


def answered[T](cursor: Any, text: str, values: tuple[Any, ...], read: Callable[[Any], T]) -> T:
    """Return what a statement reads, raising Refusal on a refusal, a procedure's included."""
    try:
        cursor.execute(text, values) if values else cursor.execute(text)
        found = read(cursor)
        while cursor.nextset():
            pass
    except Exception as error:
        raise Refusal(f"{text.splitlines()[0]}: {error}") from error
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


def execute_many(connection: Any, text: str, rows: list[tuple[Any, ...]]) -> int:
    """Run one statement once for each row of values, and return how many rows ran."""
    if rows:
        cursor = connection.cursor()
        try:
            cursor.executemany(text, rows)
        except Exception as error:
            raise Refusal(f"{text.splitlines()[0]}: {error}") from error
    return len(rows)


@contextmanager
def transaction(connection: Any) -> Iterator[None]:
    """Commit what the block runs, or roll all of it back where the block raises."""
    try:
        yield
    except BaseException:
        connection.rollback()
        raise
    connection.commit()
