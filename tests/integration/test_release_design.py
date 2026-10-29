"""Reads two databases' designs on the SQL Server the settings file in CM_TEST_WORKSPACE names."""

import json
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit import cli
from cmkit.release import design
from tests.integration.test_warehouse import admin, create, drop, section
from tests.unit.status_store import FR, WORKSPACE, loaded

pytestmark = pytest.mark.integration

SCHEMA = [
    "CREATE SCHEMA audit",
    "CREATE TABLE audit.Log (At datetime2(7) NOT NULL)",
    "CREATE TABLE dbo.Orders (Id int NOT NULL CONSTRAINT PK_Orders PRIMARY KEY,"
    " Name nvarchar(64) NULL{total})",
    "CREATE TABLE dbo.Lines (Id int NOT NULL CONSTRAINT PK_Lines PRIMARY KEY,"
    " OrderId int NOT NULL CONSTRAINT FK_Lines_Orders REFERENCES dbo.Orders (Id),"
    " Code varchar(10) NULL CONSTRAINT UQ_Lines_Code UNIQUE)",
    "CREATE PROCEDURE dbo.usp_close AS SELECT 1",
    "CREATE FUNCTION dbo.fn_total() RETURNS int AS BEGIN RETURN 1 END",
]
TOTAL = ", Total decimal(10,2) NULL"


def built(name: str, total: str) -> None:
    with admin(name) as connection:
        cursor = connection.cursor()
        for statement in SCHEMA:
            cursor.execute(statement.format(total=total))


@pytest.fixture
def databases() -> Iterator[tuple[str, str]]:
    designed, delivered = create("cmkit_design"), create("cmkit_delivered")
    try:
        built(designed, TOTAL)
        built(delivered, "")
        yield designed, delivered
    finally:
        drop(designed)
        drop(delivered)


def workspace(folder: Path, designed: str, delivered: str, **lines: str) -> Path:
    found = section()
    variable = found.get("password_variable", "CM_WAREHOUSE_PASSWORD")
    body = [
        "[designs.Planner]",
        f'server = "{found["server"]}"',
        f"port = {int(found.get('port', 1433))}",
        f'user = "{lines.get("user", found["user"])}"',
        f'password_variable = "{lines.get("password_variable", variable)}"',
        f'designed = "{designed}"',
        f'delivered = "{delivered}"',
    ]
    loaded(folder, tags=True, workspace=WORKSPACE + "\n".join(body) + "\n")
    return folder


def run(folder: Path, capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    code = cli.main(["--workspace", str(folder), "release", *args])
    out, err = capsys.readouterr()
    return code, out, err


def test_two_databases_are_read_compared_and_the_same_once_the_column_is_added(
    tmp_path: Path, databases: tuple[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, *databases)
    code, out, _ = run(folder, capsys, "design", FR, "--database", "Planner", "--side", "designed")
    assert (code, out.splitlines()) == (
        0,
        [
            f"Read Planner designed at {FR}: 3 table, 7 column, 4 key, 1 function,"
            " 1 stored procedure",
            "Kept",
        ],
    )
    kept = design.kept(folder, "Planner", "designed", FR)
    assert design.DesignObject("table", "", "audit.Log", "") in kept
    assert {(o.parent_object, o.object_name, o.data_type) for o in kept if o.data_type} == {
        ("audit.Log", "At", "datetime2(7)"),
        ("Orders", "Id", "int"),
        ("Orders", "Name", "nvarchar(64)"),
        ("Orders", "Total", "decimal(10,2)"),
        ("Lines", "Id", "int"),
        ("Lines", "OrderId", "int"),
        ("Lines", "Code", "varchar(10)"),
    }
    assert {o.object_name for o in kept if o.object_type == "key"} == {
        "PK_Orders",
        "PK_Lines",
        "FK_Lines_Orders",
        "UQ_Lines_Code",
    }
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "delivered")
    code, out, _ = run(folder, capsys, "design-check", FR, "--database", "Planner")
    assert code == 1
    assert out.splitlines()[0] == f"Planner at {FR}: 1 difference"
    evidence = Path(out.splitlines()[-1].removeprefix("Evidence: "))
    assert json.loads(evidence.read_text())["differences"] == [
        {
            "object_type": "column",
            "parent_object": "Orders",
            "object_name": "Total",
            "designed": "decimal(10,2)",
            "delivered": "",
        }
    ]
    with admin(databases[1]) as connection:
        connection.cursor().execute("ALTER TABLE dbo.Orders ADD Total decimal(10,2) NULL")
    _, out, _ = run(folder, capsys, "design", FR, "--database", "Planner", "--side", "delivered")
    assert out.splitlines()[-1] == "Replaced the earlier reading"
    assert run(folder, capsys, "design-check", FR, "--database", "Planner")[0] == 0


@pytest.fixture
def no_view(databases: tuple[str, str]) -> Iterator[tuple[str, str]]:
    login = f"cmkit_noview_{uuid.uuid4().hex[:8]}"
    password = f"Nv-{uuid.uuid4().hex}"
    with admin() as connection:
        connection.cursor().execute(
            f"CREATE LOGIN [{login}] WITH PASSWORD = N'{password}', CHECK_POLICY = OFF"
        )
    try:
        with admin(databases[0]) as connection:
            connection.cursor().execute(f"CREATE USER [{login}] FOR LOGIN [{login}]")
        yield login, password
    finally:
        with admin(databases[0]) as connection:
            connection.cursor().execute(f"IF USER_ID(N'{login}') IS NOT NULL DROP USER [{login}]")
        with admin() as connection:
            connection.cursor().execute(f"IF SUSER_ID(N'{login}') IS NOT NULL DROP LOGIN [{login}]")


def test_a_login_with_no_permission_reads_no_table_and_keeps_nothing(
    tmp_path: Path,
    databases: tuple[str, str],
    no_view: tuple[str, str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    login, password = no_view
    monkeypatch.setenv("CM_NO_VIEW_PASSWORD", password)
    folder = workspace(tmp_path, *databases, user=login, password_variable="CM_NO_VIEW_PASSWORD")
    code, out, err = run(
        folder, capsys, "design", FR, "--database", "Planner", "--side", "designed"
    )
    assert (code, out) == (2, "")
    assert f"The design of {databases[0]} on " in err and "VIEW DEFINITION" in err
    assert design.kept(folder, "Planner", "designed", FR) == []


def test_a_database_the_server_lacks_exits_2_naming_it_and_the_server(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = f"cmkit_missing_{uuid.uuid4().hex[:8]}"
    folder = workspace(tmp_path, missing, missing)
    code, out, err = run(
        folder, capsys, "design", FR, "--database", "Planner", "--side", "designed"
    )
    assert (code, out) == (2, "")
    assert err.startswith(f"Cannot reach {missing} on {section()['server']}")
