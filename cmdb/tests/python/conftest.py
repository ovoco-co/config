import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

# the prefix of every database the integration tests make, so one left behind can be found
TEST_DATABASES = ("cmdbkit_sets_",)


@pytest.fixture(autouse=True)
def no_workspace_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep each test from reaching a real workspace named by CMDB_WORKSPACE or CM_WORKSPACE."""
    monkeypatch.delenv("CMDB_WORKSPACE", raising=False)
    monkeypatch.delenv("CM_WORKSPACE", raising=False)


def pytest_collection_finish(session: pytest.Session) -> None:
    """Stop an integration run that finds a database or backup file an earlier run left."""
    if not any("integration" in item.keywords for item in session.items):
        return
    import pytds
    from kitcore.gate.testarea import leftovers

    with pytds.connect(
        dsn=os.environ["CMDB_TEST_SERVER"],
        port=int(os.environ["CMDB_TEST_PORT"]),
        user=os.environ["CMDB_TEST_USER"],
        password=os.environ["CMDB_TEST_PASSWORD"],
        autocommit=True,
    ) as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT name FROM sys.databases")
        names = [str(row[0]) for row in cursor.fetchall()]
    folder = os.environ.get("CMDB_TEST_BACKUPS", "")
    files = [path.name for path in Path(folder).iterdir()] if folder else []
    found = leftovers(names, files, TEST_DATABASES)
    if found:
        raise pytest.UsageError("an earlier test run left " + ", ".join(found) + "; remove them")
