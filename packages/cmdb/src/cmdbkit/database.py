"""The connection to the CM database: the settings file's SQL Server, reached with kit-core.

kit-core's SQL Server layer is the one copy cm-kit and its modules use. mypy reads kit-core as
untyped here, so each value it returns is named with its type. This module reads the CMDB's flat
settings into kit-core's place, and names the layer's statements for the CMDB's callers.
"""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

from kitcore import sqlserver
from kitcore.sqlserver import Place
from kitcore.sqlserver import Refusal as Refusal
from kitcore.sqlserver import Refused as Refused
from kitcore.sqlserver import Unreachable as Unreachable
from kitcore.sqlserver import answered as answered
from kitcore.sqlserver import execute as execute
from kitcore.sqlserver import query as query
from kitcore.sqlserver import run as run
from kitcore.sqlserver import transaction as transaction

from cmdbkit.settings import Settings


def place(found: Settings) -> Place:
    """Return the SQL Server the settings file names, and the way the kit signs in to it."""
    return Place(
        found.server,
        found.port,
        found.authentication,
        found.user,
        found.password_variable,
        found.certificate,
    )


def sign_in(found: Settings, environ: Mapping[str, str]) -> dict[str, Any]:
    """Return the driver's sign-in arguments for the settings file's authentication.

    Outcomes: the SQL login or the Windows sign-in by the server and port, with the certificate
    check where the settings name a certificate; Refused where the password variable is not
    set or the certificate file is absent.
    """
    arguments: dict[str, Any] = sqlserver.sign_in(place(found), environ)
    return arguments


def encryption(found: Settings) -> dict[str, Any]:
    """Return the driver's arguments that encrypt and check the connection, where a file is named.

    Outcomes: none without a certificate; the file and the name check with one; Refused where
    the file is absent.
    """
    arguments: dict[str, Any] = sqlserver.encryption(place(found))
    return arguments


def checks(found: Settings) -> str:
    """Return what to check on a refused connection that names a certificate, or nothing."""
    text: str = sqlserver.checks(place(found))
    return text


@contextmanager
def connect(
    found: Settings, database: str, environ: Mapping[str, str], autocommit: bool = True
) -> Iterator[Any]:
    """Yield a connection to one database of the settings file's server, and close it after use.

    With `autocommit` false, the statements wait for `transaction` to commit them.
    """
    with sqlserver.connect(place(found), database, environ, autocommit) as connection:
        yield connection
