"""Signs in to CM_TEST on the test workspace's SQL Server as the Windows user, with kit-core."""

import os
import tomllib
from pathlib import Path
from typing import Any

import pytest
from kitcore import sqlserver
from kitcore.sqlserver import Place

pytestmark = pytest.mark.integration


def test_a_windows_sign_in_reaches_cm_test_by_the_server_name_and_port() -> None:
    path = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    found: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))["warehouse"]
    place = Place(
        found["server"],
        int(found.get("port", 1433)),
        "windows",
        "",
        "",
        found.get("certificate", ""),
    )
    with sqlserver.connect(place, "CM_TEST", {}) as connection:
        rows = sqlserver.query(connection, "SELECT DB_NAME(), SUSER_SNAME()")
    assert rows[0][0] == "CM_TEST"
    assert rows[0][1].lower().endswith("\\" + os.environ["USERNAME"].lower())
