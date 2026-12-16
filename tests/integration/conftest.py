"""Integration tests against a real SQL Server, skipped where none is given.

Set CM_TEST_SQLSERVER to the server, as host or host:port, and CM_TEST_SQL_PASSWORD to the sa
login's password. CI runs SQL Server 2022 in a container for these; see .github/workflows.
"""

import os
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from kitcore import sqlserver
from kitcore.sqlserver import Place

SERVER = os.environ.get("CM_TEST_SQLSERVER", "")
PASSWORD_VARIABLE = "CM_TEST_SQL_PASSWORD"

pytestmark = pytest.mark.skipif(not SERVER, reason="no SQL Server: set CM_TEST_SQLSERVER")


def _place() -> Place:
    host, _, port = SERVER.partition(":")
    # The test container has no certificate: the connection is unencrypted, on purpose.
    return Place(host, int(port or 1433), "sql", "sa", PASSWORD_VARIABLE, sqlserver.NO_CERTIFICATE)


@pytest.fixture(scope="session")
def place() -> Place:
    if not SERVER:
        pytest.skip("no SQL Server: set CM_TEST_SQLSERVER")
    return _place()


@pytest.fixture
def database(place: Place) -> Iterator[str]:
    """Make an empty database for one test, and drop it after."""
    name = f"cm_test_{uuid.uuid4().hex[:12]}"
    with sqlserver.connect(place, "master", os.environ) as master:
        sqlserver.run(master, [f"CREATE DATABASE [{name}];"])
    try:
        yield name
    finally:
        with sqlserver.connect(place, "master", os.environ) as master:
            sqlserver.run(
                master,
                [
                    f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;",
                    f"DROP DATABASE [{name}];",
                ],
            )


@pytest.fixture
def connection(place: Place, database: str) -> Iterator[Any]:
    """Yield a connection to the test's database, its statements committed as they run."""
    with sqlserver.connect(place, database, os.environ) as found:
        yield found
