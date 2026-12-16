"""The CMDB's backup guard reads msdb on a real server."""

from typing import Any

import pytest
from kitcore import sqlserver

pytest.importorskip("cmdbkit")
from cmdbkit.sets import guard  # noqa: E402


def test_a_backup_to_nul_is_no_backup(connection: Any, database: str) -> None:
    sqlserver.run(connection, [f"BACKUP DATABASE [{database}] TO DISK = N'NUL';"])
    assert sqlserver.query(connection, guard.LAST_BACKUP, (database,)) == [(None,)]


def test_a_backup_to_disk_is_read_in_utc(connection: Any, database: str) -> None:
    sqlserver.run(
        connection, [f"BACKUP DATABASE [{database}] TO DISK = N'/tmp/{database}.bak' WITH INIT;"]
    )
    [(found,)] = sqlserver.query(connection, guard.LAST_BACKUP, (database,))
    [(now,)] = sqlserver.query(connection, "SELECT SYSUTCDATETIME();")
    assert found is not None
    assert abs((now - found).total_seconds()) < 300
