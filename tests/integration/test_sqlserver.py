"""The kit's SQL Server layer against a real server."""

import os
from typing import Any

import pytest
from kitcore import sqlserver
from kitcore.sqlserver import Place


def test_a_statement_runs_and_its_rows_read(connection: Any) -> None:
    assert sqlserver.query(connection, "SELECT 1 + %s;", (1,)) == [(2,)]


def test_a_transaction_rolls_back_all_it_ran_where_the_block_raises(
    place: Place, database: str
) -> None:
    with sqlserver.connect(place, database, os.environ, autocommit=False) as found:
        sqlserver.run(found, ["CREATE TABLE dbo.t (x int);"])
        found.commit()
        with pytest.raises(RuntimeError), sqlserver.transaction(found):
            sqlserver.execute(found, "INSERT INTO dbo.t VALUES (%s);", (1,))
            raise RuntimeError("stop")
        assert sqlserver.query(found, "SELECT COUNT(*) FROM dbo.t;") == [(0,)]


def test_text_compares_without_regard_to_capitals_by_default(connection: Any) -> None:
    # The warehouse and the CMDB rely on the database's default collation ignoring case.
    assert sqlserver.query(connection, "SELECT CASE WHEN N'Site A' = N'SITE A' THEN 1 END;") == [
        (1,)
    ]
