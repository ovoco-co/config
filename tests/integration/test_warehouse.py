"""Runs the warehouse commands on the SQL Server the settings file in CM_TEST_WORKSPACE names."""

import json
import os
import tomllib
import uuid
from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli

pytestmark = pytest.mark.integration
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "warehouse"
WAREHOUSE_TABLES = {
    "dim_system",
    "dim_software",
    "dim_product_version",
    "dim_site",
    "dim_site_system",
    "dim_capability_configuration",
    "dim_information",
    "dim_service",
    "dim_iteration",
    "dim_area_path",
    "fact_work_item_transition",
    "fact_work_item_revision",
    "fact_install",
    "fact_work_item_release",
    "fact_pi_objective",
    "fact_atc_measure",
    "fact_pull_request",
    "fact_atc_run",
    "fact_release",
    "fact_submission",
    "fact_release_scan",
    "fact_design_finding",
    "fact_design_reading",
    "fact_site_expected",
    "load_control",
}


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


def batches(name: str) -> list[str]:
    lines = (FIXTURES / name).read_text(encoding="utf-8").split("\n")
    text = "\n".join(line for line in lines if not line.startswith("-- "))
    return [batch.strip() for batch in text.split("\nGO\n") if batch.strip()]


def build(database: str, script: str) -> None:
    with admin(database) as connection:
        cursor = connection.cursor()
        for batch in batches(script):
            cursor.execute(batch)


def create(prefix: str) -> str:
    name = f"{prefix}_{uuid.uuid4().hex[:8]}"
    with admin() as connection:
        connection.cursor().execute(f"CREATE DATABASE [{name}]")
    return name


def drop(name: str) -> None:
    with admin() as connection:
        connection.cursor().execute(
            f"IF DB_ID(N'{name}') IS NOT NULL BEGIN "
            f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; "
            f"DROP DATABASE [{name}]; END"
        )


@pytest.fixture(scope="module")
def cm_database() -> Iterator[str]:
    name = create("cmkit_cm")
    try:
        build(name, "cm.sql")
        yield name
    finally:
        drop(name)


def workspace(folder: Path, cm: str, network: str = "south", **lines: str) -> Path:
    found = section()
    body = [
        "[workspace]",
        'name = "Demo"',
        f'network = "{network}"',
        "",
        "[warehouse]",
        f'server = "{found["server"]}"',
        f"port = {int(found.get('port', 1433))}",
        f'user = "{found["user"]}"',
        f'password_variable = "{found.get("password_variable", "CM_WAREHOUSE_PASSWORD")}"',
        f'cm_database = "{cm}"',
        *(f'{key} = "{value}"' for key, value in lines.items()),
    ]
    (folder / "settings.toml").write_text("\n".join(body) + "\n", encoding="utf-8")
    return folder


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = cli.main(argv)
    out, err = capsys.readouterr()
    return code, out, err


def test_plan_on_a_cm_database_lists_eight_dimensions_two_facts_and_load_control(
    tmp_path: Path, cm_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, cm_database)
    code, out, _ = run(["--workspace", str(folder), "warehouse", "tables", "plan"], capsys)
    assert code == 0
    assert f"{cm_database}: 10 dimensions, 14 facts, and the load control table in wh" in out


@pytest.fixture
def warehouse_database() -> Iterator[str]:
    name = create("cmkit_wh")
    try:
        yield name
    finally:
        drop(name)


def tables_in(database: str, schema: str) -> set[str]:
    with admin(database) as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT t.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id "
            "WHERE s.name = %s",
            (schema,),
        )
        return {row[0] for row in cursor.fetchall()}


def test_apply_puts_the_tables_in_the_database_the_settings_file_names(
    tmp_path: Path, cm_database: str, warehouse_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, cm_database, database=warehouse_database)
    code, out, _ = run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)
    assert code == 0, out
    assert tables_in(warehouse_database, "wh") == WAREHOUSE_TABLES
    assert tables_in(cm_database, "wh") == set()


def test_a_check_dropped_from_a_table_is_listed_as_lacking_and_apply_adds_it_again(
    tmp_path: Path, cm_database: str, warehouse_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, cm_database, database=warehouse_database)
    check = ["--workspace", str(folder), "warehouse", "tables", "check"]
    apply = ["--workspace", str(folder), "warehouse", "tables", "apply"]
    assert run(apply, capsys)[0] == 0
    drop_check = "ALTER TABLE [wh].[dim_site] DROP CONSTRAINT [ck_dim_site__row_status]"
    statements(warehouse_database, [drop_check])
    assert run(check, capsys)[:2] == (
        1,
        f"{warehouse_database}:\n"
        "  lacks: ALTER TABLE [wh].[dim_site] ADD CONSTRAINT [ck_dim_site__row_status] CHECK "
        "([row_status] IN ('current', 'retired', 'unknown'));\n",
    )
    assert run(apply, capsys)[0] == 0
    assert run(check, capsys)[:2] == (0, f"{warehouse_database}: ready\n")
    held = (
        "SELECT name, definition FROM sys.check_constraints WHERE name = 'ck_dim_site__row_status'"
    )
    # SQL Server keeps an IN list as its comparisons joined by OR, the last value first
    rule = "([row_status]='unknown' OR [row_status]='retired' OR [row_status]='current')"
    assert select(warehouse_database, held) == [("ck_dim_site__row_status", rule)]


def test_apply_with_no_warehouse_database_puts_the_tables_in_wh_of_the_cm_database(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        folder = workspace(tmp_path, cm)
        code, out, _ = run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)
        assert code == 0, out
        assert tables_in(cm, "wh") == WAREHOUSE_TABLES
    finally:
        drop(cm)


def descriptions_in(database: str, schema: str) -> dict[str, str | None]:
    with admin(database) as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT t.name, CAST(p.value AS nvarchar(max)) FROM sys.tables t "
            "JOIN sys.schemas s ON s.schema_id = t.schema_id "
            "LEFT JOIN sys.extended_properties p ON p.major_id = t.object_id "
            "AND p.minor_id = 0 AND p.name = N'MS_Description' WHERE s.name = %s",
            (schema,),
        )
        return {row[0]: row[1] for row in cursor.fetchall()}


def test_after_apply_each_tables_description_in_the_warehouse_is_the_one_the_plan_states(
    tmp_path: Path, cm_database: str, warehouse_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, cm_database, database=warehouse_database)
    code, out, _ = run(
        ["--workspace", str(folder), "--json", "warehouse", "tables", "plan"], capsys
    )
    assert code == 0, out
    stated = {t["name"]: t["description"] for t in json.loads(out)["tables"]}
    assert (stated["dim_site"], stated["load_control"]) == (
        "The actual_location table. Written by cm warehouse dimensions.",
        "One row per loader, with its last run. "
        "Written by cm warehouse dimensions and cm warehouse facts.",
    )
    assert run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)[0] == 0
    assert descriptions_in(warehouse_database, "wh") == stated


CMDB_KIT_WAREHOUSE = [
    "  replaces: DROP INDEX [ux_fact_work_item_transition__identity] "
    "ON [wh].[fact_work_item_transition];",
    "  replaces: DROP INDEX [ux_fact_install__identity] ON [wh].[fact_install];",
    "  replaces: DROP INDEX [ux_load_control__loader] ON [wh].[load_control];",
    "  lacks: CREATE TABLE [wh].[dim_iteration] (",
    "  lacks: CREATE TABLE [wh].[dim_area_path] (",
    "  lacks: CREATE TABLE [wh].[fact_work_item_revision] (",
    "  lacks: CREATE TABLE [wh].[fact_work_item_release] (",
    "  lacks: CREATE TABLE [wh].[fact_pi_objective] (",
    "  lacks: CREATE TABLE [wh].[fact_atc_measure] (",
    "  lacks: CREATE TABLE [wh].[fact_pull_request] (",
    "  lacks: CREATE TABLE [wh].[fact_atc_run] (",
    "  lacks: CREATE TABLE [wh].[fact_release] (",
    "  lacks: CREATE TABLE [wh].[fact_submission] (",
    "  lacks: CREATE TABLE [wh].[fact_release_scan] (",
    "  lacks: CREATE TABLE [wh].[fact_design_finding] (",
    "  lacks: CREATE TABLE [wh].[fact_design_reading] (",
    "  lacks: CREATE TABLE [wh].[fact_site_expected] (",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [parent_number] int NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] "
    "ADD [iteration_path] nvarchar(512) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [area_path] nvarchar(512) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [story_points] decimal(9,2) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [severity] nvarchar(64) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [state_category] nvarchar(32) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [title] nvarchar(512) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [planned_increment] nvarchar(128)"
    " NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [change_type] nvarchar(128) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [cause] nvarchar(128) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [board_priority] nvarchar(64) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [found_in_release] nvarchar(255)"
    " NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [duplicate_of] int NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [network] nvarchar(16) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_work_item_transition] ADD [workspace] nvarchar(64) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_install] ADD [network] nvarchar(16) NULL;",
    "  lacks: ALTER TABLE [wh].[fact_install] ADD [workspace] nvarchar(64) NULL;",
    "  lacks: ALTER TABLE [wh].[load_control] ADD [network] nvarchar(16) NULL;",
    "  lacks: ALTER TABLE [wh].[load_control] ADD [workspace] nvarchar(64) NULL;",
    "  lacks: CREATE UNIQUE INDEX [ux_dim_iteration__current] ON [wh].[dim_iteration] "
    "([natural_key]) WHERE [is_current] = 1;",
    "  lacks: CREATE INDEX [ix_dim_iteration__natural_key] ON [wh].[dim_iteration] "
    "([natural_key], [effective_from]);",
    "  lacks: CREATE UNIQUE INDEX [ux_dim_area_path__current] ON [wh].[dim_area_path] "
    "([natural_key]) WHERE [is_current] = 1;",
    "  lacks: CREATE INDEX [ix_dim_area_path__natural_key] ON [wh].[dim_area_path] "
    "([natural_key], [effective_from]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_work_item_transition__network_workspace_identity] "
    "ON [wh].[fact_work_item_transition] ([network], [workspace], [work_item_number], [revision]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_work_item_revision__network_workspace_identity] "
    "ON [wh].[fact_work_item_revision] ([network], [workspace], [work_item_number], [revision]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_install__network_workspace_identity] "
    "ON [wh].[fact_install] ([network], [workspace], [install_number]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_work_item_release__network_workspace_identity] "
    "ON [wh].[fact_work_item_release] ([network], [workspace], [work_item_number]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_pi_objective__network_workspace_identity] "
    "ON [wh].[fact_pi_objective] ([network], [workspace], [increment], [area_path], [objective],"
    " [loaded_at]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_atc_measure__network_workspace_identity] "
    "ON [wh].[fact_atc_measure] ([network], [workspace], [repository], [build_id], [job_attempt],"
    " [kind], [part], [measure]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_pull_request__network_workspace_identity] "
    "ON [wh].[fact_pull_request] ([network], [workspace], [repository], [pull_request_number]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_atc_run__network_workspace_identity] "
    "ON [wh].[fact_atc_run] ([network], [workspace], [repository], [build_id], [job_attempt]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_release__network_workspace_identity] "
    "ON [wh].[fact_release] ([network], [workspace], [tag]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_submission__network_workspace_identity] "
    "ON [wh].[fact_submission] ([network], [workspace], [contract], [delivery_order],"
    " [deliverable], [due]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_release_scan__network_workspace_identity] "
    "ON [wh].[fact_release_scan] ([network], [workspace], [tag], [tool], [category]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_design_finding__network_workspace_identity] "
    "ON [wh].[fact_design_finding] ([network], [workspace], [tag], [finding]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_design_reading__network_workspace_identity] "
    "ON [wh].[fact_design_reading] ([network], [workspace], [release], [database], [side]);",
    "  lacks: CREATE UNIQUE INDEX [ux_fact_site_expected__network_workspace_identity] "
    "ON [wh].[fact_site_expected] ([network], [workspace], [site], [system]);",
    "  lacks: CREATE UNIQUE INDEX [ux_load_control__loader_network_workspace] "
    "ON [wh].[load_control] ([loader], [network], [workspace]);",
]


def test_a_warehouse_cmdb_kit_built_lacks_the_network_and_parent_and_is_ready_after_one_apply(
    tmp_path: Path, cm_database: str, warehouse_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    build(warehouse_database, "wh-cmdb-kit.sql")
    folder = workspace(tmp_path, cm_database, database=warehouse_database)
    check = ["--workspace", str(folder), "warehouse", "tables", "check"]
    code, out, _ = run(check, capsys)
    lines = out.splitlines()
    named = len(CMDB_KIT_WAREHOUSE) + 1
    assert (code, lines[:named]) == (1, [f"{warehouse_database}:", *CMDB_KIT_WAREHOUSE])
    described = [line for line in lines[named:] if line.startswith("  describes otherwise: ")]
    # CMDB-kit described none of the plan's twenty-five tables or their 381 columns as the plan does
    assert (len(described), len(lines[named:])) == (25 + 381, 25 + 381)
    code, out, _ = run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)
    assert code == 0, out
    assert run(check, capsys)[:2] == (0, f"{warehouse_database}: ready\n")


def catalog_of(database: str) -> dict[str, list[list[Any]]]:
    from cmkit.warehouse import catalog

    with admin(database) as connection:
        return catalog.rows_of(connection, "wh")


def test_apply_as_a_dry_run_prints_what_a_database_lacks_and_changes_nothing(
    tmp_path: Path, cm_database: str, warehouse_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, cm_database, database=warehouse_database)
    assert run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)[0] == 0
    with admin(warehouse_database) as connection:
        cursor = connection.cursor()
        cursor.execute("DROP TABLE [wh].[load_control]")
        cursor.execute("ALTER TABLE [wh].[dim_site] DROP COLUMN [name]")
    before = catalog_of(warehouse_database)
    code, out, _ = run(
        ["--workspace", str(folder), "warehouse", "tables", "apply", "--dry-run"], capsys
    )
    assert code == 0
    assert "CREATE TABLE [wh].[load_control] (" in out
    assert "ALTER TABLE [wh].[dim_site] ADD [name] nvarchar(255) NOT NULL;" in out
    assert catalog_of(warehouse_database) == before


SEED = [
    "INSERT INTO [cm].[system] ([name], [product_type]) VALUES (N'Planner', N'Application')",
    "INSERT INTO [cm].[system] ([name]) VALUES (N'Router')",
    "INSERT INTO [cm].[system__companion_products] ([source_id], [target_id], [position]) "
    "SELECT p.[id], r.[id], 1 FROM [cm].[system] p, [cm].[system] r "
    "WHERE p.[name] = N'Planner' AND r.[name] = N'Router'",
    "INSERT INTO [cm].[software] ([name], [component_identifier]) "
    "VALUES (N'Planner Core', N'CI-1')",
    "INSERT INTO [cm].[version] ([name], [version_number], [of_system_id]) "
    "SELECT N'Planner 1.0', N'1.0', [id] FROM [cm].[system] WHERE [name] = N'Planner'",
    "INSERT INTO [cm].[version] ([name], [version_number], [of_software_id]) "
    "SELECT N'Planner Core 1.0', N'1.0', [id] FROM [cm].[software] WHERE [name] = N'Planner Core'",
    "INSERT INTO [cm].[actual_location] ([name]) VALUES (N'Site A'), (N'Site B')",
    "INSERT INTO [cm].[fielded_capability] ([name], [location_id]) "
    "SELECT N'System One', [id] FROM [cm].[actual_location] WHERE [name] = N'Site A'",
    "INSERT INTO [cm].[capability_configuration] ([name]) VALUES (N'Instance One')",
    "INSERT INTO [cm].[information] ([name]) VALUES (N'Planning Guide')",
    "INSERT INTO [cm].[service] ([name]) VALUES (N'Shared Mail')",
]
RECORDS = {
    "dim_system": 2,
    "dim_software": 1,
    "dim_product_version": 2,
    "dim_site": 2,
    "dim_site_system": 1,
    "dim_capability_configuration": 1,
    "dim_information": 1,
    "dim_service": 1,
}


def statements(database: str, texts: list[str]) -> None:
    with admin(database) as connection:
        cursor = connection.cursor()
        for text in texts:
            cursor.execute(text)


def select(database: str, text: str) -> list[tuple[Any, ...]]:
    with admin(database) as connection:
        cursor = connection.cursor()
        cursor.execute(text)
        return [tuple(row) for row in cursor.fetchall()]


@pytest.fixture
def loaded(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[tuple[Path, str]]:
    """Yield a workspace folder whose CM database has the rehearsal records and the warehouse."""
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        statements(cm, SEED)
        folder = workspace(tmp_path, cm)
        assert run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)[0] == 0
        yield folder, cm
    finally:
        drop(cm)


def current(cm: str, dimension: str) -> list[tuple[Any, ...]]:
    return select(
        cm,
        f"SELECT [name], [row_status] FROM [wh].[{dimension}] "
        "WHERE [is_current] = 1 ORDER BY [name]",
    )


def test_a_first_dimension_load_opens_a_current_row_per_record_and_a_second_changes_none(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    load = ["--workspace", str(folder), "warehouse", "dimensions"]
    code, out, _ = run(load, capsys)
    assert code == 0, out
    assert {d: current(cm, d) for d in RECORDS} == {
        "dim_system": [("Planner", "current"), ("Router", "current")],
        "dim_software": [("Planner Core", "current")],
        "dim_product_version": [("Planner 1.0", "current"), ("Planner Core 1.0", "current")],
        "dim_site": [("Site A", "current"), ("Site B", "current")],
        "dim_site_system": [("System One", "current")],
        "dim_capability_configuration": [("Instance One", "current")],
        "dim_information": [("Planning Guide", "current")],
        "dim_service": [("Shared Mail", "current")],
    }
    before = select(cm, "SELECT * FROM [wh].[dim_system] ORDER BY [dim_system_key]")
    code, out, _ = run(load, capsys)
    assert code == 0
    assert "dim_system: 0 opened, 0 closed, 0 retired, 2 unchanged" in out
    assert select(cm, "SELECT * FROM [wh].[dim_system] ORDER BY [dim_system_key]") == before
    assert select(cm, "SELECT [loader], [watermark] FROM [wh].[load_control]") == [
        ("dimensions", None)
    ]


CONTRACTS = [
    "INSERT INTO [cm].[contract] ([name], [contract_number]) "
    "VALUES (N'FAKE-1', N'FAKE-1'), (N'FAKE-2', N'FAKE-2')",
    "INSERT INTO [cm].[delivery_order] ([name], [contract_id], [order_number]) "
    "SELECT [name] + N' 0001', [id], N'0001' FROM [cm].[contract]",
    "INSERT INTO [cm].[cdrl] ([name], [cdrl_number], [contract_id], [delivery_order_id]) "
    "SELECT o.[name] + N' A001 Meeting Minutes', N'A001', o.[contract_id], o.[id] "
    "FROM [cm].[delivery_order] o",
    "INSERT INTO [cm].[information] ([name], [delivered_under_id]) "
    "SELECT N'Minutes of ' + c.[name], d.[id] FROM [cm].[cdrl] d "
    "JOIN [cm].[contract] c ON c.[id] = d.[contract_id]",
]


def test_dim_information_gives_two_contracts_a001_as_two_delivered_under_values(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    statements(cm, CONTRACTS)
    code, out, _ = run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)
    assert code == 0, out
    assert select(
        cm,
        "SELECT [name], [delivered_under] FROM [wh].[dim_information] "
        "WHERE [is_current] = 1 AND [delivered_under] IS NOT NULL ORDER BY [name]",
    ) == [
        ("Minutes of FAKE-1", "FAKE-1 0001 A001 Meeting Minutes"),
        ("Minutes of FAKE-2", "FAKE-2 0001 A001 Meeting Minutes"),
    ]


def test_a_version_of_a_system_and_one_of_a_software_each_give_its_of_as_that_records_name(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    assert select(
        cm,
        "SELECT [name], [of] FROM [wh].[dim_product_version] "
        "WHERE [is_current] = 1 ORDER BY [name]",
    ) == [("Planner 1.0", "Planner"), ("Planner Core 1.0", "Planner Core")]


def history_of(cm: str, dimension: str, name: str) -> list[tuple[Any, ...]]:
    return select(
        cm,
        f"SELECT [is_current], [row_status], [product_type] FROM [wh].[{dimension}] "
        f"WHERE [name] = N'{name}' ORDER BY [effective_from]",
    )


def test_a_changed_record_closes_its_row_opens_its_next_and_keeps_the_old_one(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    load = ["--workspace", str(folder), "warehouse", "dimensions"]
    assert run(load, capsys)[0] == 0
    statements(
        cm, ["UPDATE [cm].[system] SET [product_type] = N'Service' WHERE [name] = N'Planner'"]
    )
    code, out, _ = run(load, capsys)
    assert code == 0
    assert "dim_system: 1 opened, 1 closed, 0 retired, 1 unchanged" in out
    assert history_of(cm, "dim_system", "Planner") == [
        (False, "current", "Application"),
        (True, "current", "Service"),
    ]


def test_a_record_gone_from_the_cm_tables_is_retired_and_its_row_kept(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    load = ["--workspace", str(folder), "warehouse", "dimensions"]
    assert run(load, capsys)[0] == 0
    statements(cm, ["DELETE FROM [cm].[actual_location] WHERE [name] = N'Site B'"])
    code, out, _ = run(load, capsys)
    assert code == 0
    assert "dim_site: 0 opened, 0 closed, 1 retired, 1 unchanged" in out
    assert select(
        cm, "SELECT [is_current], [row_status] FROM [wh].[dim_site] WHERE [name] = N'Site B'"
    ) == [(False, "retired")]


def counts(cm: str) -> dict[str, int]:
    return {d: select(cm, f"SELECT COUNT(*) FROM [wh].[{d}]")[0][0] for d in RECORDS}


def test_a_dry_run_names_the_rows_it_would_change_and_changes_none(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    load = ["--workspace", str(folder), "warehouse", "dimensions"]
    before = counts(cm)
    code, out, _ = run([*load, "--dry-run"], capsys)
    assert code == 0
    assert "dim_site: open Site A" in out
    assert out.rstrip().endswith("Dry run: nothing written")
    assert counts(cm) == before


def cm_state(cm: str) -> list[tuple[Any, ...]]:
    """Return each CM table's row count and its latest change."""
    return select(
        cm,
        "SELECT t.name, SUM(p.rows) FROM sys.tables t "
        "JOIN sys.schemas s ON s.schema_id = t.schema_id "
        "JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1) "
        "WHERE s.name = N'cm' GROUP BY t.name ORDER BY t.name",
    ) + [select(cm, f"SELECT MAX([updated_at]) FROM [cm].[{t}]")[0] for t in sorted(TABLES)]


TABLES = ("system", "software", "version", "actual_location", "fielded_capability")


def test_the_dimension_load_leaves_the_cm_tables_as_they_were(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    before = cm_state(cm)
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    assert cm_state(cm) == before


def test_a_dimension_load_refused_part_way_is_rolled_back_whole(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    load = ["--workspace", str(folder), "warehouse", "dimensions"]
    statements(
        cm,
        [
            "CREATE TRIGGER [wh].[refuse_service] ON [wh].[dim_service] "
            "AFTER INSERT AS BEGIN THROW 50001, N'refused for the test', 1; END"
        ],
    )
    before = (counts(cm), select(cm, "SELECT * FROM [wh].[load_control]"))
    code, _, err = run(load, capsys)
    assert code == 2
    assert "refused for the test" in err
    assert (counts(cm), select(cm, "SELECT * FROM [wh].[load_control]")) == before


def test_a_cm_table_with_no_records_gives_a_dimension_with_only_the_unknown_row(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    statements(cm, ["DELETE FROM [cm].[information]"])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    assert select(cm, "SELECT [dim_information_key], [row_status] FROM [wh].[dim_information]") == [
        (-1, "unknown")
    ]


def test_plan_and_a_dry_run_on_the_teams_cm_database_change_nothing_there(
    tmp_path: Path, warehouse_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    team = section()["cm_database"]
    folder = workspace(tmp_path, team, database=warehouse_database)
    before = select(
        team,
        "SELECT t.name, SUM(p.rows) FROM sys.tables t JOIN sys.partitions p "
        "ON p.object_id = t.object_id AND p.index_id IN (0, 1) GROUP BY t.name ORDER BY t.name",
    )
    code, out, _ = run(["--workspace", str(folder), "warehouse", "tables", "plan"], capsys)
    assert code == 0, f"the team's CM database is not ready for the plan: {out}"
    assert run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)[0] == 0
    code, out, _ = run(["--workspace", str(folder), "warehouse", "dimensions", "--dry-run"], capsys)
    assert (code, out.splitlines()[-1]) == (0, "Dry run: nothing written"), out
    after = select(
        team,
        "SELECT t.name, SUM(p.rows) FROM sys.tables t JOIN sys.partitions p "
        "ON p.object_id = t.object_id AND p.index_id IN (0, 1) GROUP BY t.name ORDER BY t.name",
    )
    assert after == before


WORK_ITEMS = [
    "insert into work_item (id, rev, type, title, state, parent_id, created, changed) values "
    "(101, 1, 'Feature', 'Change one', 'New', null, '2026-10-01', '2026-10-01'), "
    "(101, 2, 'Feature', 'Change one', 'Approved', null, '2026-10-01', '2026-10-02'), "
    "(102, 1, 'Bug', 'A fix', 'New', null, '2026-10-03', '2026-10-03')",
    "insert into work_item_state (work_item_id, rev, state, changed_by, changed_at) values "
    "(101, 1, 'New', 'Kel', '2026-10-01T09:00:00Z'), "
    "(101, 2, 'Approved', 'Fen', '2026-10-02T10:00:00Z'), "
    "(102, 1, 'New', 'Kel', '2026-10-03T08:00:00Z')",
]
INSTALL = (
    "insert into install (id, site_key, system_key, site, system, release, updates, media, "
    "date, installed_by, case_name, loaded_at) values "
    "({id}, 'site a', '{key}', 'Site A', '{system}', 'Planner 1.0', '', 'Disc', "
    "'2026-10-05', 'Jem', 'Case 1', '2026-10-06T00:00:00Z')"
)


def stocked(folder: Path, installs: list[tuple[int, str]]) -> None:
    from cmkit.store import store

    store.create(folder)
    with store.connect(folder) as db:
        for text in WORK_ITEMS:
            db.execute(text)
        for number, system in installs:
            db.execute(INSTALL.format(id=number, key=system.lower(), system=system))
        db.commit()


def stocked_installs(folder: Path, installs: list[tuple[int, str]]) -> None:
    from cmkit.store import store

    with store.connect(folder) as db:
        for number, system in installs:
            db.execute(INSTALL.format(id=number, key=system.lower(), system=system))
        db.commit()


def exported(folder: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    # The types the Export The Records For The Warehouse page names.
    types = [
        *("--type", "work_item"),
        *("--type", "work_item_state"),
        *("--type", "install"),
        *("--type", "iteration"),
    ]
    assert run(["--workspace", str(folder), "record", "export", *types], capsys)[0] == 0
    return folder / "output" / "records"


def test_the_facts_load_makes_a_row_per_state_change_and_install_and_a_second_changes_none(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One"), (2, "System One")])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    facts = [
        "--workspace",
        str(folder),
        "warehouse",
        "facts",
        "--from",
        str(exported(folder, capsys)),
    ]
    code, out, _ = run(facts, capsys)
    assert code == 0, out
    moves = (
        "SELECT [work_item_number], [revision], [work_item_type], [from_state], [to_state], "
        "[changed_at], [changed_by], [evidence_origin] FROM [wh].[fact_work_item_transition] "
        "ORDER BY [work_item_number], [revision]"
    )
    assert select(cm, moves) == [
        (101, 1, "Feature", None, "New", datetime(2026, 10, 1, 9), "Kel", "observed"),
        (101, 2, "Feature", "New", "Approved", datetime(2026, 10, 2, 10), "Fen", "observed"),
        (102, 1, "Bug", None, "New", datetime(2026, 10, 3, 8), "Kel", "observed"),
    ]
    installs = (
        "SELECT f.[install_number], s.[name], y.[name], v.[name], f.[updates], f.[media], "
        "f.[installed_on], f.[installed_by], f.[case_name], f.[evidence_origin] "
        "FROM [wh].[fact_install] f "
        "JOIN [wh].[dim_site] s ON s.[dim_site_key] = f.[dim_site_key] "
        "JOIN [wh].[dim_site_system] y ON y.[dim_site_system_key] = f.[dim_site_system_key] "
        "JOIN [wh].[dim_product_version] v "
        "ON v.[dim_product_version_key] = f.[dim_product_version_key] "
        "ORDER BY f.[install_number]"
    )
    installed = ("Site A", "System One", "Planner 1.0", None, "Disc", date(2026, 10, 5))
    assert select(cm, installs) == [
        (1, *installed, "Jem", "Case 1", "observed"),
        (2, *installed, "Jem", "Case 1", "observed"),
    ]
    before = select(cm, "SELECT * FROM [wh].[fact_install] ORDER BY [install_number]")
    code, out, _ = run(facts, capsys)
    assert code == 0
    assert "fact_install: 2 read, 0 added, 0 changed, 2 unchanged" in out
    assert select(cm, "SELECT * FROM [wh].[fact_install] ORDER BY [install_number]") == before


def facts_command(folder: Path, source: Path, *more: str) -> list[str]:
    return ["--workspace", str(folder), "warehouse", "facts", "--from", str(source), *more]


def test_an_install_naming_a_site_system_the_cmdb_lacks_takes_its_key_once_the_cmdb_has_it(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One"), (2, "System Two")])
    dimensions = ["--workspace", str(folder), "warehouse", "dimensions"]
    assert run(dimensions, capsys)[0] == 0
    source = exported(folder, capsys)
    code, out, _ = run(facts_command(folder, source), capsys)
    assert code == 1
    assert "fact_install: dim_site_system has no System Two" in out
    key = "SELECT [dim_site_system_key] FROM [wh].[fact_install] WHERE [install_number] = 2"
    assert select(cm, key) == [(-1,)]
    statements(
        cm,
        [
            "INSERT INTO [cm].[fielded_capability] ([name], [location_id]) "
            "SELECT N'System Two', [id] FROM [cm].[actual_location] WHERE [name] = N'Site A'"
        ],
    )
    assert run(dimensions, capsys)[0] == 0
    code, out, _ = run(facts_command(folder, source), capsys)
    assert code == 0
    assert "fact_install: 2 read, 0 added, 1 changed, 1 unchanged" in out
    joined = (
        "SELECT [dim_site_system_key] FROM [wh].[dim_site_system] "
        "WHERE [name] = N'System Two' AND [is_current] = 1"
    )
    assert select(cm, key) == select(cm, joined) != [(-1,)]


def fact_counts(cm: str) -> list[tuple[Any, ...]]:
    return [
        select(cm, f"SELECT COUNT(*) FROM [wh].[{t}]")[0]
        for t in ("fact_work_item_transition", "fact_install", "load_control")
    ]


def test_an_export_that_differs_from_its_manifest_is_refused_naming_the_file(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One")])
    source = exported(folder, capsys)
    path = source / "install.csv"
    data = bytearray(path.read_bytes())
    data[-2] = ord("X") if data[-2] != ord("X") else ord("Y")
    path.write_bytes(bytes(data))
    before = fact_counts(cm)
    code, _, err = run(facts_command(folder, source), capsys)
    assert code == 2
    assert "install.csv: its hash differs from the manifest" in err
    assert fact_counts(cm) == before


def test_a_facts_dry_run_names_the_rows_it_would_add_and_the_names_and_changes_nothing(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One"), (2, "System Two")])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    before = fact_counts(cm)
    code, out, _ = run(facts_command(folder, exported(folder, capsys), "--dry-run"), capsys)
    assert code == 1
    assert "fact_install: add 1" in out and "fact_work_item_transition: add 101 1" in out
    assert "fact_install: dim_site_system has no System Two" in out
    assert out.rstrip().endswith("Dry run: nothing written")
    assert fact_counts(cm) == before


def test_the_facts_load_leaves_the_cm_tables_as_they_were(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One")])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    source = exported(folder, capsys)
    before = cm_state(cm)
    assert run(facts_command(folder, source), capsys)[0] == 0
    assert cm_state(cm) == before


def test_a_facts_load_refused_part_way_is_rolled_back_whole(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One")])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    statements(
        cm,
        [
            "CREATE TRIGGER [wh].[refuse_install] ON [wh].[fact_install] "
            "AFTER INSERT AS BEGIN THROW 50002, N'refused for the test', 1; END"
        ],
    )
    before = (fact_counts(cm), select(cm, "SELECT * FROM [wh].[load_control]"))
    code, _, err = run(facts_command(folder, exported(folder, capsys)), capsys)
    assert code == 2
    assert "refused for the test" in err
    assert (fact_counts(cm), select(cm, "SELECT * FROM [wh].[load_control]")) == before


def cmdb_kit(folder: Path, cm: str, model: str) -> Path:
    """Return a CMDB-kit workspace folder for the same CM database."""
    found = section()
    cmdb = folder / "cmdb"
    cmdb.mkdir()
    (cmdb / "settings.toml").write_text(
        "\n".join(
            [
                "[workspace]",
                'name = "Demo"',
                'network = "south"',
                "",
                "[database]",
                f'server = "{found["server"]}"',
                f"port = {int(found.get('port', 1433))}",
                f'name = "{cm}"',
                f'user = "{found["user"]}"',
                f'password_variable = "{found.get("password_variable", "CM_WAREHOUSE_PASSWORD")}"',
                "",
                "[model]",
                f'folder = "{Path(model).as_posix()}"',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return cmdb


def test_the_kits_warehouse_loads_the_cm_tables_cmdb_kit_builds_from_its_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import subprocess

    command, model = os.environ.get("CMDB_KIT_COMMAND"), os.environ.get("CMDB_KIT_MODEL")
    if not command or not model:
        pytest.skip("CMDB_KIT_COMMAND and CMDB_KIT_MODEL name no CMDB-kit to build the CM tables")
    cm = create("cmkit_cm")
    try:
        cmdb = cmdb_kit(tmp_path, cm, model)
        done = subprocess.run(
            [command, "--workspace", str(cmdb), "tables", "apply"], capture_output=True, text=True
        )
        assert done.returncode == 0, done.stdout + done.stderr
        statements(cm, SEED)
        folder = workspace(tmp_path, cm)
        stocked(folder, [(1, "System One"), (2, "System One")])
        source = exported(folder, capsys)
        assert run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)[0] == 0
        code, out, _ = run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)
        assert code == 0, out
        assert out.splitlines() == [
            f"{d}: {n} opened, 0 closed, 0 retired, 0 unchanged" for d, n in RECORDS.items()
        ], out
        code, out, _ = run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)
        assert (code, out.splitlines()) == (
            0,
            [f"{d}: 0 opened, 0 closed, 0 retired, {n} unchanged" for d, n in RECORDS.items()],
        ), out
        code, out, _ = run(facts_command(folder, source), capsys)
        assert (code, out.splitlines()) == (
            0,
            [
                "fact_work_item_transition: 3 read, 3 added, 0 changed, 0 unchanged",
                "fact_work_item_revision: 3 read, 3 added, 0 changed, 0 unchanged",
                "fact_install: 2 read, 2 added, 0 changed, 0 unchanged",
                "dim_iteration: 0 opened, 0 closed, 0 retired, 0 unchanged",
                "dim_area_path: 0 opened, 0 closed, 0 retired, 0 unchanged",
                "fact_work_item_release: left as it was, since the export has no"
                " work_item_release records",
                "fact_pi_objective: left as it was, since the export has no pi_objective records",
                "fact_atc_measure: left as it was, since the export has no atc_measure records",
                "fact_pull_request: left as it was, since the export has no pull_request records",
                "fact_atc_run: left as it was, since the export has no atc_run records",
                "fact_release: left as it was, since the export has no tag records",
                "fact_submission: left as it was, since the export has no submission records",
                "fact_release_scan: left as it was, since the export has no release_scan records",
                "fact_design_finding: left as it was, since the export has no"
                " design_finding records",
                "fact_design_reading: left as it was, since the export has no"
                " design_object records",
                "fact_site_expected: left as it was, since the export has no site_expected records",
            ],
        ), out
        assert by_network(cm, "fact_work_item_transition") == [("south", 3)]
        code, out, _ = run(facts_command(folder, source), capsys)
        assert (code, out.splitlines()) == (
            0,
            [
                "fact_work_item_transition: 3 read, 0 added, 0 changed, 3 unchanged",
                "fact_work_item_revision: 3 read, 0 added, 0 changed, 3 unchanged",
                "fact_install: 2 read, 0 added, 0 changed, 2 unchanged",
                "dim_iteration: 0 opened, 0 closed, 0 retired, 0 unchanged",
                "dim_area_path: 0 opened, 0 closed, 0 retired, 0 unchanged",
                "fact_work_item_release: left as it was, since the export has no"
                " work_item_release records",
                "fact_pi_objective: left as it was, since the export has no pi_objective records",
                "fact_atc_measure: left as it was, since the export has no atc_measure records",
                "fact_pull_request: left as it was, since the export has no pull_request records",
                "fact_atc_run: left as it was, since the export has no atc_run records",
                "fact_release: left as it was, since the export has no tag records",
                "fact_submission: left as it was, since the export has no submission records",
                "fact_release_scan: left as it was, since the export has no release_scan records",
                "fact_design_finding: left as it was, since the export has no"
                " design_finding records",
                "fact_design_reading: left as it was, since the export has no"
                " design_object records",
                "fact_site_expected: left as it was, since the export has no site_expected records",
            ],
        ), out
    finally:
        drop(cm)


def test_a_north_settings_file_naming_the_cm_database_puts_the_warehouse_in_its_wh(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cm = create("cmkit_cm")
    try:
        build(cm, "cm.sql")
        folder = workspace(tmp_path, cm, network="north")
        assert run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)[0] == 0
        assert tables_in(cm, "wh") == WAREHOUSE_TABLES
        code, out, _ = run(["--workspace", str(folder), "warehouse", "tables", "check"], capsys)
        assert (code, out) == (0, f"{cm}: ready\n")
    finally:
        drop(cm)


def test_an_export_received_through_a_transfer_loads_the_same_rows_from_the_arrival_folder(
    loaded: tuple[Path, str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import shutil

    sending, cm = loaded
    stocked(sending, [(1, "System One"), (2, "System One")])
    assert run(["--workspace", str(sending), "warehouse", "dimensions"], capsys)[0] == 0
    source = exported(sending, capsys)
    request = [
        "--json",
        "--workspace",
        str(sending),
        "transfer",
        "request",
        str(source),
        "--direction",
        "south to north",
        "--requester",
        "Kel",
        "--reviewer",
        "Fen",
        "--media",
        "Disc",
        "--classification",
        "Internal",
    ]
    code, out, _ = run(request, capsys)
    assert code == 0, out
    made = json.loads(out)
    approve = ["--workspace", str(sending), "transfer", "approve", made["reference"]]
    assert run([*approve, "--agent", "Jem"], capsys)[0] == 0
    receiving = tmp_path / "receiving"
    receiving.mkdir()
    workspace(receiving, cm, network="north")
    assert run(["--workspace", str(receiving), "record", "create"], capsys)[0] == 0
    arrival = tmp_path / "arrival"
    shutil.copytree(source, arrival)
    received = [
        "--workspace",
        str(receiving),
        "transfer",
        "receive",
        made["manifest"],
        str(arrival),
        "--received-by",
        "Kel",
    ]
    code, out, _ = run(received, capsys)
    assert code == 0, out
    assert out.rstrip().endswith("Result: intact")
    code, out, _ = run(facts_command(receiving, arrival), capsys)
    assert code == 0, out
    assert "fact_install: 2 read, 2 added, 0 changed, 0 unchanged" in out
    code, out, _ = run(facts_command(sending, source), capsys)
    assert "fact_install: 2 read, 0 added, 0 changed, 2 unchanged" in out
    assert "fact_work_item_transition: 3 read, 0 added, 0 changed, 3 unchanged" in out


PARENTS = [
    "insert into work_item (id, rev, type, title, state, parent_id, created, changed) values "
    "(301, 1, 'Feature', 'A change', 'New', null, '2026-10-01', '2026-10-01'), "
    "(301, 2, 'Feature', 'A change', 'Approved', null, '2026-10-01', '2026-10-04'), "
    "(302, 1, 'Bug', 'A bug taken from the change', 'New', 301, '2026-10-02', '2026-10-02'), "
    "(302, 2, 'Bug', 'A bug taken from the change', 'Active', null, '2026-10-02', '2026-10-05'), "
    "(303, 1, 'Bug', 'A bug put under the change', 'New', null, '2026-10-03', '2026-10-03'), "
    "(303, 2, 'Bug', 'A bug put under the change', 'Active', 301, '2026-10-03', '2026-10-06')",
    "insert into work_item_state (work_item_id, rev, state, changed_by, changed_at) values "
    "(301, 1, 'New', 'Kel', '2026-10-01T09:00:00Z'), "
    "(301, 2, 'Approved', 'Fen', '2026-10-04T09:00:00Z'), "
    "(302, 1, 'New', 'Kel', '2026-10-02T09:00:00Z'), "
    "(302, 2, 'Active', 'Jem', '2026-10-05T09:00:00Z'), "
    "(303, 1, 'New', 'Kel', '2026-10-03T09:00:00Z'), "
    "(303, 2, 'Active', 'Jem', '2026-10-06T09:00:00Z')",
]
CHANGES_BY_STATE = (
    "SELECT t.to_state, COUNT(*) FROM wh.fact_work_item_transition t "
    "JOIN (SELECT work_item_number, MAX(revision) AS revision FROM wh.fact_work_item_transition "
    "GROUP BY work_item_number) l "
    "ON l.work_item_number = t.work_item_number AND l.revision = t.revision "
    "WHERE t.work_item_type = N'Feature' "
    "OR (t.work_item_type = N'Bug' AND t.parent_number IS NULL) "
    "GROUP BY t.to_state ORDER BY t.to_state"
)


def test_a_bugs_parent_is_kept_at_each_revision_and_the_change_status_counts_latest_states(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.store import store

    folder, cm = loaded
    store.create(folder)
    with store.connect(folder) as db:
        for text in PARENTS:
            db.execute(text)
        db.commit()
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    code, out, _ = run(facts_command(folder, exported(folder, capsys)), capsys)
    assert code == 0, out
    parents = (
        "SELECT work_item_number, revision, parent_number FROM wh.fact_work_item_transition "
        "ORDER BY 1, 2"
    )
    assert select(cm, parents) == [
        (301, 1, None),
        (301, 2, None),
        (302, 1, 301),
        (302, 2, None),
        (303, 1, None),
        (303, 2, 301),
    ]
    assert select(cm, CHANGES_BY_STATE) == [("Active", 1), ("Approved", 1)]
    changes = (
        "SELECT work_item_number FROM wh.fact_work_item_transition "
        "WHERE work_item_type = N'Feature' OR (work_item_type = N'Bug' AND parent_number IS NULL) "
        "ORDER BY 1"
    )
    assert select(cm, changes) == [(301,), (301,), (302,), (303,)]


def work_items_loaded(folder: Path, reader: Any) -> None:
    """Give the workspace folder a work tracking section and a store loaded from the reader."""
    from cmkit import settings as settings_module
    from cmkit.record import load_work_items
    from cmkit.store import store

    with (folder / "settings.toml").open("a", encoding="utf-8") as file:
        file.write(
            '\n[work_tracking]\ncollection = "http://server/DefaultCollection"\n'
            'project = "Example-Project"\n'
        )
    store.create(folder)
    load_work_items.load(settings_module.load(folder), reader, folder, dry_run=False)


def changes_by_state(folder: Path, capsys: pytest.CaptureFixture[str]) -> list[tuple[str, int]]:
    """Return the count of each state among the changes `cm status changes` lists."""
    from collections import Counter

    code, out, _ = run(["--workspace", str(folder), "--json", "status", "changes"], capsys)
    assert code == 0, out
    return sorted(Counter(row["State"] for row in json.loads(out)["rows"]).items())


def test_the_change_status_query_on_a_recorded_work_items_load_counts_what_cm_status_changes_does(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.fakes import FakeReader

    folder, cm = loaded
    work_items_loaded(folder, FakeReader())
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    code, out, _ = run(facts_command(folder, exported(folder, capsys)), capsys)
    assert code == 0, out
    assert select(cm, CHANGES_BY_STATE) == changes_by_state(folder, capsys)


NETWORK_LATEST = (
    "FROM wh.fact_work_item_transition t "
    "JOIN (SELECT network, work_item_number, MAX(revision) AS revision "
    "FROM wh.fact_work_item_transition GROUP BY network, work_item_number) l "
    "ON l.network = t.network AND l.work_item_number = t.work_item_number "
    "AND l.revision = t.revision "
    "WHERE t.work_item_type = N'Feature' "
    "OR (t.work_item_type = N'Bug' AND t.parent_number IS NULL) "
)


def test_each_networks_change_status_and_installs_and_both_together_equal_its_stores_reports(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.fakes import FakeReader

    folder, cm = loaded
    work_items_loaded(folder, FakeReader())
    stocked_installs(folder, [(1, "System One"), (2, "System One")])
    (folder / "north").mkdir()
    other = workspace(folder / "north", cm, network="north")
    reader = FakeReader()
    item = next(i for i in reader.items if i["id"] == 218)
    moved = {**item["fields"], "System.Rev": 3, "System.State": "Approved"}
    reader.revs[218] = [
        *reader.revisions("Example-Project", 218),
        {"id": 218, "rev": 3, "fields": moved},
    ]
    item.update(rev=3, fields=moved)
    work_items_loaded(other, reader)
    stocked_installs(other, [(1, "System One")])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    for source in (folder, other):
        code, out, _ = run(facts_command(source, exported(source, capsys)), capsys)
        assert code == 0, out
    states = {
        network: changes_by_state(f, capsys) for network, f in (("south", folder), ("north", other))
    }
    assert states == {
        "south": [("Approved", 4), ("New", 2)],
        "north": [("Approved", 5), ("New", 1)],
    }
    by_state = "SELECT t.network, t.to_state, COUNT(*) " + NETWORK_LATEST
    assert select(cm, by_state + "GROUP BY t.network, t.to_state ORDER BY 1, 2") == sorted(
        (network, state, count) for network, counted in states.items() for state, count in counted
    )
    both = select(
        cm, "SELECT t.to_state, COUNT(*) " + NETWORK_LATEST + "GROUP BY t.to_state ORDER BY 1"
    )
    assert both == [("Approved", 9), ("New", 3)]
    installs = {}
    for network, f in (("south", folder), ("north", other)):
        code, out, _ = run(["--workspace", str(f), "--json", "install", "list"], capsys)
        assert code == 0, out
        installs[network] = len(json.loads(out))
    assert by_network(cm, "fact_install") == sorted(installs.items())


def by_network(cm: str, table: str) -> list[tuple[Any, ...]]:
    return select(
        cm, f"SELECT [network], COUNT(*) FROM [wh].[{table}] GROUP BY [network] ORDER BY 1"
    )


def test_both_networks_exports_load_into_one_warehouse_each_networks_rows_its_own(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One"), (2, "System One")])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    south = exported(folder, capsys)
    (folder / "north").mkdir()
    north_folder = workspace(folder / "north", cm, network="north")
    stocked(north_folder, [(1, "System One")])
    north = exported(north_folder, capsys)
    loads = [(folder, south, 3, 2), (north_folder, north, 3, 1)]
    for again, source, moves, installs in loads:
        code, out, _ = run(facts_command(again, source), capsys)
        assert (code, out.splitlines()) == (
            0,
            [
                f"fact_work_item_transition: {moves} read, {moves} added, 0 changed, 0 unchanged",
                f"fact_work_item_revision: {moves} read, {moves} added, 0 changed, 0 unchanged",
                f"fact_install: {installs} read, {installs} added, 0 changed, 0 unchanged",
                "dim_iteration: 0 opened, 0 closed, 0 retired, 0 unchanged",
                "dim_area_path: 0 opened, 0 closed, 0 retired, 0 unchanged",
                "fact_work_item_release: left as it was, since the export has no"
                " work_item_release records",
                "fact_pi_objective: left as it was, since the export has no pi_objective records",
                "fact_atc_measure: left as it was, since the export has no atc_measure records",
                "fact_pull_request: left as it was, since the export has no pull_request records",
                "fact_atc_run: left as it was, since the export has no atc_run records",
                "fact_release: left as it was, since the export has no tag records",
                "fact_submission: left as it was, since the export has no submission records",
                "fact_release_scan: left as it was, since the export has no release_scan records",
                "fact_design_finding: left as it was, since the export has no"
                " design_finding records",
                "fact_design_reading: left as it was, since the export has no"
                " design_object records",
                "fact_site_expected: left as it was, since the export has no site_expected records",
            ],
        )
    transitions = [("north", 3), ("south", 3)]
    assert by_network(cm, "fact_work_item_transition") == transitions
    assert by_network(cm, "fact_install") == [("north", 1), ("south", 2)]
    assert by_network(cm, "fact_work_item_revision") == transitions
    assert select(cm, "SELECT COUNT(*) FROM [wh].[fact_work_item_transition]") == [(6,)]
    for again, source, moves, installs in loads:
        code, out, _ = run(facts_command(again, source), capsys)
        assert (code, out.splitlines()) == (
            0,
            [
                f"fact_work_item_transition: {moves} read, 0 added, 0 changed, {moves} unchanged",
                f"fact_work_item_revision: {moves} read, 0 added, 0 changed, {moves} unchanged",
                f"fact_install: {installs} read, 0 added, 0 changed, {installs} unchanged",
                "dim_iteration: 0 opened, 0 closed, 0 retired, 0 unchanged",
                "dim_area_path: 0 opened, 0 closed, 0 retired, 0 unchanged",
                "fact_work_item_release: left as it was, since the export has no"
                " work_item_release records",
                "fact_pi_objective: left as it was, since the export has no pi_objective records",
                "fact_atc_measure: left as it was, since the export has no atc_measure records",
                "fact_pull_request: left as it was, since the export has no pull_request records",
                "fact_atc_run: left as it was, since the export has no atc_run records",
                "fact_release: left as it was, since the export has no tag records",
                "fact_submission: left as it was, since the export has no submission records",
                "fact_release_scan: left as it was, since the export has no release_scan records",
                "fact_design_finding: left as it was, since the export has no"
                " design_finding records",
                "fact_design_reading: left as it was, since the export has no"
                " design_object records",
                "fact_site_expected: left as it was, since the export has no site_expected records",
            ],
        )
    control = "SELECT [network] FROM [wh].[load_control] WHERE [loader] = N'facts' ORDER BY 1"
    assert select(cm, control) == [("north",), ("south",)]


def test_rows_held_with_no_network_are_given_the_exports_network_by_one_load(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One")])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    source = exported(folder, capsys)
    assert run(facts_command(folder, source), capsys)[0] == 0
    statements(
        cm,
        [
            "UPDATE [wh].[fact_work_item_transition] SET [network] = NULL",
            "UPDATE [wh].[fact_install] SET [network] = NULL",
            "UPDATE [wh].[load_control] SET [network] = NULL",
        ],
    )
    code, out, _ = run(facts_command(folder, source), capsys)
    assert (code, out.splitlines()[:3]) == (
        0,
        [
            "fact_work_item_transition: 3 read, 0 added, 3 changed, 0 unchanged",
            # The revisions kept their network, which the test emptied on the others alone.
            "fact_work_item_revision: 3 read, 0 added, 0 changed, 3 unchanged",
            "fact_install: 1 read, 0 added, 1 changed, 0 unchanged",
        ],
    )
    assert by_network(cm, "fact_work_item_transition") == [("south", 3)]
    assert by_network(cm, "fact_install") == [("south", 1)]
    # the dimensions row, not run again, then the facts row
    assert by_network(cm, "load_control") == [(None, 1), ("south", 1)]
    code, out, _ = run(facts_command(folder, source), capsys)
    assert ", 0 changed, 3 unchanged" in out.splitlines()[0]
    assert ", 0 changed, 1 unchanged" in out.splitlines()[2]


def test_rows_held_with_no_network_are_taken_by_the_first_export_loaded_whatever_its_network(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    stocked(folder, [(1, "System One")])
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    south = exported(folder, capsys)
    assert run(facts_command(folder, south), capsys)[0] == 0
    statements(
        cm,
        [
            "UPDATE [wh].[fact_work_item_transition] SET [network] = NULL",
            "UPDATE [wh].[fact_install] SET [network] = NULL",
        ],
    )
    (folder / "north").mkdir()
    other = workspace(folder / "north", cm, network="north")
    stocked(other, [(1, "System One")])
    code, out, _ = run(facts_command(other, exported(other, capsys)), capsys)
    assert (code, out.splitlines()) == (
        0,
        [
            "fact_work_item_transition: 3 read, 0 added, 3 changed, 0 unchanged",
            "fact_work_item_revision: 3 read, 3 added, 0 changed, 0 unchanged",
            "fact_install: 1 read, 0 added, 1 changed, 0 unchanged",
            "dim_iteration: 0 opened, 0 closed, 0 retired, 0 unchanged",
            "dim_area_path: 0 opened, 0 closed, 0 retired, 0 unchanged",
            "fact_work_item_release: left as it was, since the export has no"
            " work_item_release records",
            "fact_pi_objective: left as it was, since the export has no pi_objective records",
            "fact_atc_measure: left as it was, since the export has no atc_measure records",
            "fact_pull_request: left as it was, since the export has no pull_request records",
            "fact_atc_run: left as it was, since the export has no atc_run records",
            "fact_release: left as it was, since the export has no tag records",
            "fact_submission: left as it was, since the export has no submission records",
            "fact_release_scan: left as it was, since the export has no release_scan records",
            "fact_design_finding: left as it was, since the export has no design_finding records",
            "fact_design_reading: left as it was, since the export has no design_object records",
            "fact_site_expected: left as it was, since the export has no site_expected records",
        ],
    )
    assert by_network(cm, "fact_work_item_transition") == [("north", 3)]
    code, out, _ = run(facts_command(folder, south), capsys)
    assert (code, out.splitlines()) == (
        0,
        [
            "fact_work_item_transition: 3 read, 3 added, 0 changed, 0 unchanged",
            "fact_work_item_revision: 3 read, 0 added, 0 changed, 3 unchanged",
            "fact_install: 1 read, 1 added, 0 changed, 0 unchanged",
            "dim_iteration: 0 opened, 0 closed, 0 retired, 0 unchanged",
            "dim_area_path: 0 opened, 0 closed, 0 retired, 0 unchanged",
            "fact_work_item_release: left as it was, since the export has no"
            " work_item_release records",
            "fact_pi_objective: left as it was, since the export has no pi_objective records",
            "fact_atc_measure: left as it was, since the export has no atc_measure records",
            "fact_pull_request: left as it was, since the export has no pull_request records",
            "fact_atc_run: left as it was, since the export has no atc_run records",
            "fact_release: left as it was, since the export has no tag records",
            "fact_submission: left as it was, since the export has no submission records",
            "fact_release_scan: left as it was, since the export has no release_scan records",
            "fact_design_finding: left as it was, since the export has no design_finding records",
            "fact_design_reading: left as it was, since the export has no design_object records",
            "fact_site_expected: left as it was, since the export has no site_expected records",
        ],
    )
    assert by_network(cm, "fact_install") == [("north", 1), ("south", 1)]


MOVED_UNDER = [
    "insert into work_item (id, rev, type, title, state, parent_id, created, changed) values "
    "(501, 1, 'Bug', 'A bug put under a change', 'New', null, '2026-10-01', '2026-10-01'), "
    "(501, 2, 'Bug', 'A bug put under a change', 'New', 301, '2026-10-01', '2026-10-02'), "
    "(502, 1, 'Bug', 'A bug made a change', 'New', null, '2026-10-01', '2026-10-01'), "
    "(502, 2, 'Feature', 'A bug made a change', 'New', null, '2026-10-01', '2026-10-02')",
    "insert into work_item_state (work_item_id, rev, state, changed_by, changed_at) values "
    "(501, 1, 'New', 'Kel', '2026-10-01T09:00:00Z'), "
    "(502, 1, 'New', 'Kel', '2026-10-01T09:00:00Z')",
]
MOVED_AGAIN = [
    "insert into work_item (id, rev, type, title, state, parent_id, created, changed) values "
    "(501, 3, 'Bug', 'A bug put under a change', 'Active', 301, '2026-10-01', '2026-10-03')",
    "insert into work_item_state (work_item_id, rev, state, changed_by, changed_at) values "
    "(501, 3, 'Active', 'Jem', '2026-10-03T09:00:00Z')",
]


def test_a_latest_transition_takes_the_parent_set_after_it_and_gives_it_up_to_a_later_move(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.store import store

    folder, cm = loaded
    store.create(folder)

    def recorded(texts: list[str]) -> list[str]:
        with store.connect(folder) as db:
            for text in texts:
                db.execute(text)
            db.commit()
        code, out, _ = run(facts_command(folder, exported(folder, capsys)), capsys)
        assert code == 0, out
        return out.splitlines()[:1]

    parents = (
        "SELECT work_item_number, revision, work_item_type, parent_number "
        "FROM wh.fact_work_item_transition ORDER BY 1, 2"
    )
    assert run(["--workspace", str(folder), "warehouse", "dimensions"], capsys)[0] == 0
    assert recorded(MOVED_UNDER) == [
        "fact_work_item_transition: 2 read, 2 added, 0 changed, 0 unchanged"
    ]
    assert select(cm, parents) == [(501, 1, "Bug", 301), (502, 1, "Feature", None)]
    assert recorded(MOVED_AGAIN) == [
        "fact_work_item_transition: 3 read, 1 added, 1 changed, 1 unchanged"
    ]
    assert select(cm, parents) == [
        (501, 1, "Bug", None),
        (501, 3, "Bug", 301),
        (502, 1, "Feature", None),
    ]


def test_a_dropped_warehouse_is_built_and_loaded_again_and_the_teams_own_table_stays(
    loaded: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, cm = loaded
    (folder / "settings.toml").write_text(
        (folder / "settings.toml").read_text(encoding="utf-8") + "rebuildable = true\n",
        encoding="utf-8",
    )
    load = ["--workspace", str(folder), "warehouse", "dimensions"]
    assert run(load, capsys)[0] == 0
    before = {d: current(cm, d) for d in RECORDS}
    statements(cm, ["CREATE TABLE [wh].[team_notes] ([note] nvarchar(100) NULL)"])
    drop = ["--workspace", str(folder), "warehouse", "tables", "drop", "--confirm", cm]
    code, out, _ = run(drop, capsys)
    assert (code, out) == (0, f"{cm}: dropped 25 tables\n")
    assert tables_in(cm, "wh") == {"team_notes"}
    assert run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)[0] == 0
    assert run(load, capsys)[0] == 0
    assert {d: current(cm, d) for d in RECORDS} == before
    assert tables_in(cm, "wh") == WAREHOUSE_TABLES | {"team_notes"}
