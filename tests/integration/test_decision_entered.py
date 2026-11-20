"""The decisions entered in the CM database are read back with SELECT alone."""

import os
import tomllib
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmkit.decision import reads

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not os.environ.get("CM_TEST_WORKSPACE"), reason="CM_TEST_WORKSPACE names no test workspace"
    ),
]
TABLES = """
CREATE SCHEMA [cm];
GO
CREATE TABLE [cm].[board_decision_outcome] ([id] int IDENTITY PRIMARY KEY,
  [name] nvarchar(255) NOT NULL UNIQUE, [description] nvarchar(max) NULL);
GO
CREATE TABLE [cm].[acceptance] ([id] int IDENTITY PRIMARY KEY,
  [name] nvarchar(255) NOT NULL UNIQUE, [acceptance_number] nvarchar(255) NULL,
  [decision_id] int NULL REFERENCES [cm].[board_decision_outcome]([id]),
  [supersedes_id] int NULL REFERENCES [cm].[acceptance]([id]),
  [withdrawn] bit NULL, [recorded_at] nvarchar(255) NULL,
  [recorded_by_as_written] nvarchar(255) NULL,
  [created_at] datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
  [updated_at] datetime2 NOT NULL DEFAULT SYSUTCDATETIME());
GO
INSERT INTO [cm].[board_decision_outcome] ([name]) VALUES (N'Proposed'), (N'Approved');
INSERT INTO [cm].[acceptance] ([name], [acceptance_number], [decision_id], [recorded_at],
  [recorded_by_as_written])
  VALUES (N'first', N'A-1', 1, N'2026-11-19T14:05:00+00:00', N'EXAMPLE\\avery');
INSERT INTO [cm].[acceptance] ([name], [acceptance_number], [decision_id], [supersedes_id],
  [withdrawn], [recorded_at], [recorded_by_as_written]) VALUES (N'second', N'A-1', 2, 1, 0,
  N'2026-11-20T09:00:00+00:00', N'EXAMPLE\\blair');
"""


def section() -> dict[str, Any]:
    path = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    found: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))["warehouse"]
    return found


def admin(database: str = "master") -> Any:
    import pytds

    found = section()
    return pytds.connect(
        dsn=found["server"],
        port=int(found.get("port", 1433)),
        database=database,
        user=found["user"],
        password=os.environ[found.get("password_variable", "CM_WAREHOUSE_PASSWORD")],
        autocommit=True,
        login_timeout=15,
    )


@pytest.fixture
def cm() -> Iterator[Any]:
    name = f"cmkit_decisions_{uuid.uuid4().hex[:8]}"
    with admin() as connection:
        connection.cursor().execute(f"CREATE DATABASE [{name}]")
    try:
        with admin(name) as connection:
            cursor = connection.cursor()
            for batch in TABLES.split("\nGO\n"):
                cursor.execute(batch)
            yield connection
    finally:
        with admin() as connection:
            connection.cursor().execute(
                f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; "
                f"DROP DATABASE [{name}];"
            )


def test_the_entered_decisions_read_back_with_their_references_as_names(cm: Any) -> None:
    found = reads.entered(cm, ["Acceptance", "Accepted Commit"])
    assert [
        (d.name, d.attributes.get("decision"), d.attributes.get("supersedes")) for d in found
    ] == [
        ("first", "Proposed", None),
        ("second", "Approved", "first"),
    ]
    assert found[1].recorded == "2026-11-20T09:00:00+00:00"
    assert found[1].recorded_by == "EXAMPLE\\blair"
    newest = reads.in_effect(reads.joined(found, [], [], "Route-Planner"))
    assert [r.decision.name for r in newest] == ["second"]
