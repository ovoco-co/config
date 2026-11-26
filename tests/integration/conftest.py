import os
import tomllib
from pathlib import Path

import pytest

# the prefix of every database the integration tests make, so one left behind can be found
TEST_DATABASES = ("cmkit_",)


def pytest_collection_finish(session: pytest.Session) -> None:
    """Stop an integration run that finds a database an earlier run left."""
    if not any("integration" in item.keywords for item in session.items):
        return
    import pytds
    from kitcore.gate.testarea import leftovers

    settings = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    found = tomllib.loads(settings.read_text(encoding="utf-8"))["warehouse"]
    with pytds.connect(
        dsn=found["server"],
        port=int(found.get("port", 1433)),
        user=found["user"],
        password=os.environ[found.get("password_variable", "CM_WAREHOUSE_PASSWORD")],
        autocommit=True,
    ) as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT name FROM sys.databases")
        names = [str(row[0]) for row in cursor.fetchall()]
    left = leftovers(names, [], TEST_DATABASES)
    if left:
        raise pytest.UsageError("an earlier test run left " + ", ".join(left) + "; remove them")
