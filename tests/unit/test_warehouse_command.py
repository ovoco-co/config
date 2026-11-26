import inspect
import json
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest
from kitcore import sqlserver as database
from kitcore.sqlserver import Place

from cmkit import settings
from cmkit.errors import Failure
from cmkit.warehouse import catalog, command, plan
from tests.unit.warehouse_catalog import catalog_rows, cm_listing
from tests.unit.warehouse_driver import Connection

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "warehouse"
WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "office"\n'
    '[warehouse]\nserver = "db-host"\nuser = "loader"\ncm_database = "CM"\n'
)
SECRET = {"CM_WAREHOUSE_PASSWORD": "not-a-real-password"}


def cm_catalog(*_: object) -> catalog.Listing:
    return cm_listing()


def no_warehouse_read(*_: object) -> catalog.Listing:
    raise AssertionError("the warehouse database was read")


@pytest.fixture
def found(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    monkeypatch.setattr(command, "cm_listing", cm_catalog)
    monkeypatch.setattr(command, "warehouse_listing", no_warehouse_read)
    return settings.load(tmp_path)


@pytest.fixture
def apart(found: settings.Settings, tmp_path: Path) -> settings.Settings:
    """Return the settings of a settings file naming a warehouse database, WH, apart from CM."""
    (tmp_path / "settings.toml").write_text(WORKSPACE + 'database = "WH"\n')
    return settings.load(tmp_path)


def test_script_for_an_empty_database_writes_the_whole_plan_and_reads_no_warehouse(
    found: settings.Settings,
) -> None:
    code, text = command.tables(found, "script", True, False, SECRET)
    path = found.output_folder / "scripts" / "CM-wh.sql"
    script = path.read_text(encoding="utf-8")
    # one schema, the twenty-five tables, their indexes and keys, and a description of each of the
    # twenty-five tables and of each of their 381 columns, the version's one `of` column among them
    schema, tables, indexes, keys, descriptions = 1, 25, 38, 3, 25 + 381
    assert (code, text) == (
        0,
        f"Wrote {path}: {schema + tables + indexes + keys + descriptions} statements",
    )
    assert re.findall(r"CREATE TABLE \[wh\]\.\[([a-z_]+)\]", script) == [
        *PLANNED_DIMENSIONS,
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
    ]
    assert script.split("\nGO\n")[1] == "CREATE SCHEMA [wh];"  # the first batch after the header


def complete(*_: object) -> catalog.Listing:
    """Return the listing of a warehouse database that has the whole plan."""
    from cmkit.warehouse import plan

    found = catalog.Listing({"wh"})
    for table in plan.plan(cm_catalog(), "wh").tables:
        found.tables[table.name] = catalog.Listed(
            columns={c.name: (c.sql_type, c.nullable) for c in table.columns},
            indexes={i.name for i in table.indexes},
            keys={k.name for k in table.keys},
            checks={name for name, _ in table.checks},
            description=table.description,
            column_descriptions={c.name: c.description for c in table.columns if c.description},
        )
    return found


def test_check_of_a_warehouse_with_the_whole_plan_says_ready_and_exits_0(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(command, "warehouse_listing", complete)
    assert command.tables(found, "check", False, False, SECRET) == (0, "CM: ready")


def test_check_lists_each_statement_lacking_and_each_difference_and_exits_1(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def short(*_: object) -> catalog.Listing:
        listing = complete()
        del listing.tables["dim_site"].columns["is_current"]
        del listing.tables["dim_site"].column_descriptions["is_current"]
        listing.tables["dim_site"].columns["name"] = ("nvarchar(max)", False)
        return listing

    monkeypatch.setattr(command, "warehouse_listing", short)
    code, text = command.tables(found, "check", False, False, SECRET)
    assert code == 1
    assert text.splitlines() == [
        "CM:",
        "  lacks: ALTER TABLE [wh].[dim_site] ADD [is_current] bit NOT NULL;",
        "  describes otherwise: EXEC sp_addextendedproperty @name = N'MS_Description', "
        "@value = N'1 for the row in effect now', @level0type = N'SCHEMA', @level0name = N'wh', "
        "@level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', "
        "@level2name = N'is_current';",
        "  wh.dim_site.name is nvarchar(max) NOT NULL, and the plan states nvarchar(255) NOT NULL",
    ]


def test_check_lists_the_descriptions_to_set_and_exits_0_where_the_structure_matches(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def other(*_: object) -> catalog.Listing:
        listing = complete()
        listing.tables["dim_site"].description = "Written by cmdb warehouse dimensions."
        return listing

    monkeypatch.setattr(command, "warehouse_listing", other)
    code, text = command.tables(found, "check", False, False, SECRET)
    assert code == 0
    assert text.splitlines()[0] == "CM:"
    assert text.splitlines()[1].startswith("  describes otherwise: EXEC sp_updateextendedproperty")
    assert len(text.splitlines()) == 2


def test_apply_refuses_a_plan_with_a_cm_table_lacking_naming_the_plan_command(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def short(*_: object) -> catalog.Listing:
        listing = cm_catalog()
        del listing.tables["service"]
        return listing

    monkeypatch.setattr(command, "cm_listing", short)
    with pytest.raises(Failure, match="cm warehouse tables plan"):
        command.tables(found, "apply", False, False, SECRET)


def test_a_load_refuses_a_warehouse_that_lacks_part_of_the_plan_naming_the_check() -> None:
    from cmkit.warehouse import plan

    planned = plan.plan(cm_catalog(), "wh")
    listing = complete()
    del listing.tables["fact_install"]
    with pytest.raises(
        Failure, match="CM lacks part of the wh plan; run cm warehouse tables check"
    ):
        command.whole(planned, listing, "CM")
    command.whole(planned, complete(), "CM")


def test_a_load_refuses_a_warehouse_holding_an_index_the_plan_replaces_naming_the_check() -> None:
    from cmkit.warehouse import plan

    planned = plan.plan(cm_catalog(), "wh")
    with pytest.raises(
        Failure, match="CM lacks part of the wh plan; run cm warehouse tables check"
    ):
        command.whole(planned, holding_the_old_install_identity(), "CM")


def test_plan_prints_the_count_of_dimensions_and_facts_and_each_cm_table_lacking(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert command.tables(found, "plan", False, False, SECRET) == (
        0,
        "CM: 10 dimensions, 14 facts, and the load control table in wh",
    )

    def short(*_: object) -> catalog.Listing:
        listing = cm_catalog()
        del listing.tables["service"]
        return listing

    monkeypatch.setattr(command, "cm_listing", short)
    assert command.tables(found, "plan", False, False, SECRET) == (
        1,
        "CM: 9 dimensions, 14 facts, and the load control table in wh\n"
        "dim_service: the CM tables have no service",
    )


def test_apply_as_a_dry_run_prints_the_script_and_runs_no_statement(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def short(*_: object) -> catalog.Listing:
        listing = complete()
        listing.tables["dim_site"].indexes.discard("ux_dim_site__current")
        return listing

    def no_run(*_: object) -> int:
        raise AssertionError("a statement was run")

    monkeypatch.setattr(command, "warehouse_listing", short)
    monkeypatch.setattr(command, "run_statements", no_run)
    code, text = command.tables(found, "apply", False, True, SECRET)
    assert code == 0
    assert text.splitlines()[-2:] == [
        "CREATE UNIQUE INDEX [ux_dim_site__current] ON [wh].[dim_site] ([natural_key])"
        " WHERE [is_current] = 1;",
        "GO",
    ]


def test_plan_prints_json_on_request(found: settings.Settings) -> None:
    code, text = command.tables(found, "plan", False, False, SECRET, as_json=True)
    planned = json.loads(text)
    assert (code, planned["database"], planned["lacking"]) == (0, "CM", [])
    assert [t["name"] for t in planned["tables"]] == [
        *PLANNED_DIMENSIONS,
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
    ]


def test_check_prints_json_on_request(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(command, "warehouse_listing", complete)
    code, text = command.tables(found, "check", False, False, SECRET, as_json=True)
    assert (code, json.loads(text)) == (
        0,
        {
            "database": "CM",
            "ready": True,
            "replaces": [],
            "lacks": [],
            "describes": [],
            "differences": [],
        },
    )


REPLACED = "DROP INDEX [ux_fact_install__identity] ON [wh].[fact_install];"


def holding_the_old_install_identity(*_: object) -> catalog.Listing:
    listing = complete()
    listing.tables["fact_install"].indexes.add("ux_fact_install__identity")
    return listing


def test_check_lists_each_index_the_plan_replaces_and_exits_1_as_text_and_json(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(command, "warehouse_listing", holding_the_old_install_identity)
    assert command.tables(found, "check", False, False, SECRET) == (
        1,
        f"CM:\n  replaces: {REPLACED}",
    )
    code, text = command.tables(found, "check", False, False, SECRET, as_json=True)
    assert (code, json.loads(text)) == (
        1,
        {
            "database": "CM",
            "ready": False,
            "replaces": [REPLACED],
            "lacks": [],
            "describes": [],
            "differences": [],
        },
    )


AT = datetime(2026, 10, 19, 21, 0)


FILTERS: dict[str, Callable[[dict[str, object], tuple[object, ...]], bool]] = {
    "WHERE [is_current] = 1": lambda row, _: row.get("is_current") == 1,
    "WHERE [row_status] <> N'unknown'": lambda row, _: row.get("row_status") != "unknown",
    "WHERE ([network] = %s OR [network] IS NULL) AND ([workspace] = %s OR [workspace] IS NULL)": (
        lambda row, values: (
            row.get("network") in (values[0], None) and row.get("workspace") in (values[1], None)
        )
    ),
}


class StandInRefused(BaseException):
    """A read the stand-in cannot answer as SQL Server would.

    It is a `BaseException`, so `database.answered`, which turns every `Exception` into a
    `Failure`, cannot hide it from a test that expects a `Failure`.
    """


def filters(rest: str) -> list[Callable[[dict[str, object], tuple[object, ...]], bool]]:
    """Return the tests of the `WHERE` a read states, refusing one the stand-in does not know."""
    where = rest.partition(" WHERE ")[2]
    if where and where not in {w.removeprefix("WHERE ") for w in FILTERS}:
        raise StandInRefused(f"the stand-in knows no such WHERE: {where}")
    return [test for clause, test in FILTERS.items() if where and clause.endswith(where)]


def answered(rows: list[dict[str, object]], columns: list[str]) -> None:
    """Refuse a read that selects a column the seeded rows of its table lack."""
    lacking = sorted({c for row in rows for c in columns if c not in row})
    if lacking:
        raise StandInRefused(
            f"the seeded rows have no column {lacking}, as SQL Server would refuse"
        )


class Server(Connection):
    """Stands in for the warehouse database: answers the load's reads, records its writes.

    `held` gives the rows a `SELECT` reads, by the table it names, such as `[wh].[dim_site]`,
    each a mapping of column to value, filtered by the three `WHERE` clauses the loads use. Every
    read's `WHERE` is checked, and its columns against its table's seeded rows, where it has any;
    `opened` records the database and the autocommit of each connection made, and `environs`
    the environment each was given, where the sign-in reads its password.
    """

    def __init__(self, refuse: str = "") -> None:
        super().__init__()
        self.refuse = refuse
        self.opened: list[tuple[str, object]] = []
        self.environs: list[object] = []
        self.held: dict[str, list[dict[str, object]]] = {}

    def answer(self, text: str, values: tuple[object, ...]) -> list[list[object]]:
        if self.refuse and self.refuse in text:
            raise OSError("refused for the test")
        if "SYSUTCDATETIME" in text:
            return [[AT]]
        if not text.startswith("SELECT "):
            return []
        selected, rest = text.removeprefix("SELECT ").split(" FROM ", 1)
        columns = [c.strip("[]") for c in selected.split(", ")]
        seeded = self.held.get(rest.split(" ", 1)[0], [])
        stated = filters(rest)
        answered(seeded, columns)
        rows = [r for r in seeded if all(test(r, values) for test in stated)]
        return [[row[c] for c in columns] for row in rows]

    def writes(self) -> list[str]:
        return [t for t in self.texts() if not t.startswith("SELECT ")]


DEFAULT_AUTOCOMMIT = inspect.signature(database.connect).parameters["autocommit"].default


@pytest.fixture
def server(found: settings.Settings, monkeypatch: pytest.MonkeyPatch) -> Server:
    """Put a stand-in warehouse in place of the connection, with the whole plan and no records."""
    stand_in = Server()

    @contextmanager
    def connect(
        given: Place,
        name: str,
        environ: object,
        autocommit: object = DEFAULT_AUTOCOMMIT,
    ) -> Iterator[Server]:
        assert given.server == "db-host"
        stand_in.opened.append((name, autocommit))
        stand_in.environs.append(environ)
        yield stand_in

    from kitcore import sqlserver as database

    monkeypatch.setattr(database, "connect", connect)
    monkeypatch.setattr(command, "warehouse_listing", complete)
    monkeypatch.setattr(command, "cm_records", lambda *_: no_records())
    return stand_in


DIMENSION_TABLES = (
    "dim_system",
    "dim_software",
    "dim_product_version",
    "dim_site",
    "dim_site_system",
    "dim_capability_configuration",
    "dim_information",
    "dim_service",
)


# The plan's dimensions: the CM tables' eight, then the two the facts load reads from the export.
PLANNED_DIMENSIONS = (*DIMENSION_TABLES, "dim_iteration", "dim_area_path")


def no_records() -> dict[str, list[dict[str, object]]]:
    """Return each dimension's records as the CM tables would give them with none."""
    return {t: [] for t in DIMENSION_TABLES}


DIMENSION_MESSAGE = (
    "dim_system opened 0, closed 0, retired 0, unchanged 0; "
    "dim_software opened 0, closed 0, retired 0, unchanged 0; "
    "dim_product_version opened 0, closed 0, retired 0, unchanged 0; "
    "dim_site opened 0, closed 0, retired 0, unchanged 0; "
    "dim_site_system opened 0, closed 0, retired 0, unchanged 0; "
    "dim_capability_configuration opened 0, closed 0, retired 0, unchanged 0; "
    "dim_information opened 0, closed 0, retired 0, unchanged 0; "
    "dim_service opened 0, closed 0, retired 0, unchanged 0"
)


def unknown_rows_added(server: Server) -> list[str]:
    """Return the table of each unknown row a load added, in the order it added them."""
    return re.findall(
        r"^IF NOT EXISTS \(SELECT 1 FROM \[wh\]\.\[([a-z_]+)\]",
        "\n".join(t for t in server.texts() if "SET IDENTITY_INSERT" in t),
        re.MULTILINE,
    )


def runs_recorded(server: Server) -> list[tuple[object, ...]]:
    """Return the values of each statement a load wrote to the load control table."""
    return [v for t, v in server.ran if "[load_control]" in t]


def test_a_dimension_load_adds_the_unknown_row_of_each_dimension(
    found: settings.Settings, server: Server
) -> None:
    command.dimensions(found, False, SECRET)
    assert unknown_rows_added(server) == list(DIMENSION_TABLES)


def test_a_dimension_load_records_its_run_under_the_settings_files_network_with_no_watermark(
    found: settings.Settings, server: Server
) -> None:
    command.dimensions(found, False, SECRET)
    assert runs_recorded(server) == [
        ("office", "Demo", AT, None, DIMENSION_MESSAGE, "dimensions", "office", "Demo"),
        (
            "dimensions",
            "office",
            "Demo",
            "dimensions",
            "office",
            "Demo",
            AT,
            None,
            DIMENSION_MESSAGE,
        ),
    ]


def test_a_dimension_load_commits_once(found: settings.Settings, server: Server) -> None:
    assert command.dimensions(found, False, SECRET)[0] == 0
    assert server.ended == ["commit"]


def test_a_dimension_loads_dry_run_writes_nothing_and_records_no_run(
    found: settings.Settings, server: Server
) -> None:
    code, text = command.dimensions(found, True, SECRET)
    assert code == 0
    assert server.writes() == []
    assert text.endswith("Dry run: nothing written")


def test_a_dimension_load_refused_part_way_rolls_back_and_never_commits(
    found: settings.Settings, server: Server
) -> None:
    server.refuse = "[dim_service]"
    with pytest.raises(Failure, match="refused for the test"):
        command.dimensions(found, False, SECRET)
    assert server.ended == ["rollback"]


def test_a_dimension_load_refuses_a_plan_not_ready_before_it_reads_the_warehouse(
    found: settings.Settings, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    def short(*_: object) -> catalog.Listing:
        listing = cm_catalog()
        del listing.tables["service"]
        return listing

    monkeypatch.setattr(command, "cm_listing", short)
    monkeypatch.setattr(command, "warehouse_listing", no_warehouse_read)
    with pytest.raises(Failure, match="cm warehouse tables plan"):
        command.dimensions(found, False, SECRET)
    assert server.ran == []


def test_a_dimension_load_refuses_a_warehouse_lacking_part_of_the_plan_before_it_writes(
    found: settings.Settings, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    def short(*_: object) -> catalog.Listing:
        listing = complete()
        del listing.tables["load_control"]
        return listing

    monkeypatch.setattr(command, "warehouse_listing", short)
    with pytest.raises(
        Failure, match="^CM lacks part of the wh plan; run cm warehouse tables check$"
    ):
        command.dimensions(found, False, SECRET)
    assert server.ran == []


def test_a_dimension_load_prints_its_counts_as_json_on_request(
    found: settings.Settings, server: Server
) -> None:
    code, text = command.dimensions(found, True, SECRET, as_json=True)
    body = json.loads(text)
    assert (code, body["database"], body["dry_run"]) == (0, "CM", True)
    assert body["dimensions"]["dim_site"] == {
        "opened": 0,
        "closed": 0,
        "retired": 0,
        "unchanged": 0,
    }


def written_export(folder: Path, parent: int | None = None) -> Path:
    from cmkit.record import export as record_export
    from cmkit.store import store

    store.create(folder)
    with store.connect(folder) as db:
        if parent is not None:
            db.execute(
                "insert into work_item (id, rev, type, title, state, parent_id, created, changed)"
                " values (7, 1, 'Bug', 'First', 'New', ?, '2026-10-01T08:00:00Z',"
                " '2026-10-01T09:00:00Z')",
                (parent,),
            )
        db.execute(
            "insert into work_item_state (work_item_id, rev, state, changed_by, changed_at)"
            " values (7, 1, 'New', 'Kel', '2026-10-01T09:00:00Z')"
        )
        db.execute(
            "insert into install (id, site_key, system_key, site, system, release, updates, "
            "media, date, installed_by, case_name, loaded_at) values (1, 'site a', 'system one', "
            "'Site A', 'System One', 'Planner 1.0', '', 'Disc', '2026-10-05', 'Jem', 'Case 1', "
            "'2026-10-06T00:00:00Z')"
        )
        db.commit()
    out = folder / "records"
    record_export.write(folder, out, ["work_item", "work_item_state", "install"], "Demo", "south")
    return out


UNKNOWN_NAMES = [
    "dim_product_version has no Planner 1.0",
    "dim_site has no Site A",
    "dim_site_system has no System One",
]
FACT_LINES = [
    "fact_work_item_transition: 1 read, 1 added, 0 changed, 0 unchanged",
    "fact_work_item_revision: 0 read, 0 added, 0 changed, 0 unchanged",
    "fact_install: 1 read, 1 added, 0 changed, 0 unchanged",
    *(f"fact_install: {name}" for name in UNKNOWN_NAMES),
    "dim_area_path: 0 opened, 0 closed, 0 retired, 0 unchanged",
    "fact_work_item_release: left as it was, since the export has no work_item_release records",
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
    "dim_iteration: left as it was, since the export has no iteration records",
]


FACTS_MESSAGE = (
    "fact_work_item_transition read 1, added 1, changed 0, unchanged 0; "
    "fact_work_item_revision read 0, added 0, changed 0, unchanged 0; "
    "fact_install read 1, added 1, changed 0, unchanged 0; "
    "dim_area_path opened 0, closed 0, retired 0, unchanged 0"
)


def test_a_facts_load_prints_each_facts_counts_and_each_name_no_row_has(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    code, text = command.load_facts(found, written_export(tmp_path), False, SECRET)
    assert (code, text.splitlines()) == (1, FACT_LINES)


def test_a_facts_load_adds_the_unknown_row_of_each_dimension_a_fact_joins(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    command.load_facts(found, written_export(tmp_path), False, SECRET)
    assert unknown_rows_added(server) == [
        "dim_site",
        "dim_site_system",
        "dim_product_version",
        "dim_area_path",
    ]


def test_a_facts_load_inserts_the_rows_each_fact_table_lacks(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    command.load_facts(found, written_export(tmp_path), False, SECRET)
    assert [
        t.split(" (", 1)[0] for t in server.writes() if t.startswith("INSERT INTO [wh].[fact_")
    ] == [
        "INSERT INTO [wh].[fact_work_item_transition]",
        "INSERT INTO [wh].[fact_install]",
    ]


def test_a_facts_load_records_its_run_under_the_exports_network_and_time(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    source = written_export(tmp_path)
    exported_at = json.loads((source / "manifest.json").read_text())["exported_at"]
    command.load_facts(found, source, False, SECRET)
    assert runs_recorded(server) == [
        ("south", "Demo", AT, exported_at, FACTS_MESSAGE, "facts", "south", "Demo"),
        (
            "facts",
            "south",
            "Demo",
            "facts",
            "south",
            "Demo",
            AT,
            exported_at,
            FACTS_MESSAGE,
        ),
    ]


def test_a_facts_load_commits_once(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    command.load_facts(found, written_export(tmp_path), False, SECRET)
    assert server.ended == ["commit"]


def test_a_facts_loads_dry_run_writes_nothing(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    code, text = command.load_facts(found, written_export(tmp_path), True, SECRET)
    assert server.writes() == []
    assert text.splitlines() == [
        *FACT_LINES,
        "fact_work_item_transition: add 7 1",
        "fact_install: add 1",
        "Dry run: nothing written",
    ]


def test_a_facts_load_refused_part_way_rolls_back_and_never_commits(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    server.refuse = "INSERT INTO [wh].[fact_install]"
    with pytest.raises(Failure, match="refused for the test"):
        command.load_facts(found, written_export(tmp_path), False, SECRET)
    assert server.ended == ["rollback"]


def test_a_facts_load_refuses_an_export_that_is_not_one_before_it_connects(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    with pytest.raises(Failure, match="No manifest"):
        command.load_facts(found, tmp_path, False, SECRET)
    assert server.ran == []


def test_a_facts_load_prints_its_result_as_json_on_request(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    code, text = command.load_facts(found, written_export(tmp_path), True, SECRET, as_json=True)
    body = json.loads(text)
    assert (code, body["dry_run"], body["unknown"]) == (1, True, UNKNOWN_NAMES)
    assert body["facts"] == {
        "fact_work_item_transition": {"read": 1, "added": 1, "changed": 0, "unchanged": 0},
        "fact_work_item_revision": {"read": 0, "added": 0, "changed": 0, "unchanged": 0},
        "fact_install": {"read": 1, "added": 1, "changed": 0, "unchanged": 0},
    }


class CmTables(Server):
    """Stands in for the CM database, answering each SELECT with its table's rows by column."""

    TABLES: dict[str, list[dict[str, object]]] = {
        "[cm].[actual_location]": [{"id": 1, "name": "Site A"}],
        "[cm].[fielded_capability]": [{"id": 3, "name": "System One", "location_id": 1}],
        "[cm].[system]": [{"id": 5, "name": "Planner", "product_type": "Application"}],
        "[cm].[system__companion_products]": [{"source_id": 5, "position": 1, "target_id": 5}],
        "[cm].[version]": [{"id": 7, "name": "Planner 1.0", "of_system_id": 5}],
    }

    def answer(self, text: str, values: tuple[object, ...]) -> list[list[object]]:
        selected, table = text.removeprefix("SELECT ").split(" FROM ", 1)
        columns = [c.strip("[]") for c in selected.split(", ")]
        held = cm_catalog().tables.get(table.removeprefix("[cm].[").removesuffix("]"))
        # a CM table the catalog fixture leaves out is read for its id and Name alone
        lacking = set(columns) - (set(held.columns) if held else {"id", "name"})
        assert not lacking, f"{table} has no column {sorted(lacking)}"
        return [[row.get(c) for c in columns] for row in self.TABLES.get(table, [])]


def test_the_cm_records_are_read_with_select_alone_and_their_keys_given_as_names(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from kitcore import sqlserver as database

    from cmkit.warehouse import plan

    stand_in = CmTables()

    @contextmanager
    def connect(given: Place, name: str, environ: object) -> Iterator[CmTables]:
        assert (given.server, name, environ) == ("db-host", "CM", SECRET)
        yield stand_in

    monkeypatch.setattr(database, "connect", connect)
    planned = plan.plan(cm_catalog(), "wh")
    found_records = command.cm_records(found, SECRET, planned)
    assert all(t.startswith("SELECT ") for t in stand_in.texts())
    assert found_records["dim_site"][0]["Name"] == "Site A"
    assert found_records["dim_system"][0]["companion_products"] == ["Planner"]
    assert found_records["dim_system"][0]["product_type"] == "Application"
    assert found_records["dim_product_version"][0]["of"] == "Planner"
    assert found_records["dim_site_system"][0]["location"] == "Site A"


def test_a_dimension_loads_dry_run_as_json_lists_each_row_it_would_change(
    found: settings.Settings, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    records = no_records()
    records["dim_site"] = [{"Name": "Site A"}]
    monkeypatch.setattr(command, "cm_records", lambda *_: records)
    code, text = command.dimensions(found, True, SECRET, as_json=True)
    rows = json.loads(text)["rows"]
    assert rows["dim_site"]["open"][0]["name"] == "Site A"
    assert (rows["dim_site"]["close"], rows["dim_site"]["retire"]) == ([], [])


def test_a_facts_loads_dry_run_as_json_lists_each_row_it_would_add_or_change(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    code, text = command.load_facts(found, written_export(tmp_path), True, SECRET, as_json=True)
    rows = json.loads(text)["rows"]
    assert rows["fact_install"] == {"add": [[1]], "change": []}
    assert rows["fact_work_item_transition"] == {"add": [[7, 1]], "change": []}


def test_a_dimension_load_writes_in_the_warehouse_database_with_autocommit_off(
    apart: settings.Settings, server: Server
) -> None:
    command.dimensions(apart, False, SECRET)
    assert (server.opened, server.environs) == ([("WH", False)], [SECRET])


def test_a_facts_load_writes_in_the_warehouse_database_with_autocommit_off(
    apart: settings.Settings, tmp_path: Path, server: Server
) -> None:
    command.load_facts(apart, written_export(tmp_path), False, SECRET)
    assert (server.opened, server.environs) == ([("WH", False)], [SECRET])


def test_the_cm_records_are_read_from_the_cm_database_not_the_warehouse_database(
    apart: settings.Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from kitcore import sqlserver as database

    from cmkit.warehouse import plan

    opened: list[str] = []

    @contextmanager
    def connect(given: Place, name: str, environ: object) -> Iterator[CmTables]:
        assert (given.server, environ) == ("db-host", SECRET)
        opened.append(name)
        yield CmTables()

    monkeypatch.setattr(database, "connect", connect)
    command.cm_records(apart, SECRET, plan.plan(cm_catalog(), "wh"))
    assert opened == ["CM"]


SITE_ATTRIBUTES = (
    "description",
    "location_kind",
    "parent",
    "address",
    "city",
    "state",
    "country",
    "security_level",
    "start_date",
    "end_date",
    "organization",
    "environment",
    "readiness",
    "capacity",
)


def site_row(key: int, name: str, description: str, current: int = 1) -> dict[str, object]:
    """Return a row of `dim_site` as the warehouse holds it: a description and no other value."""
    return {
        "dim_site_key": key,
        "natural_key": name.casefold(),
        "name": name,
        **dict.fromkeys(SITE_ATTRIBUTES),
        "description": description,
        "is_current": current,
        "row_status": "current",
    }


def values_written(server: Server, table: str) -> list[tuple[object, ...]]:
    """Return the values of each `UPDATE` and `INSERT` a load ran on one warehouse table."""
    return [
        v
        for t, v in server.ran
        if t.startswith((f"UPDATE [wh].[{table}] ", f"INSERT INTO [wh].[{table}] "))
    ]


def test_a_dimension_load_closes_a_changed_row_retires_a_gone_one_and_opens_the_next(
    found: settings.Settings, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    records = no_records()
    records["dim_site"] = [{"Name": "Site A", "description": "North"}]
    monkeypatch.setattr(command, "cm_records", lambda *_: records)
    server.held["[wh].[dim_site]"] = [
        site_row(3, "Site C", "", current=0),
        site_row(4, "Site A", "South"),
        site_row(5, "Site B", ""),
    ]
    command.dimensions(found, False, SECRET)
    unstated = [None] * (len(SITE_ATTRIBUTES) - 1)
    closed, retired, opened = (AT, 4), (AT, 5), ("site a", "Site A", "North", *unstated, AT)
    assert values_written(server, "dim_site") == [closed, retired, opened]


def test_a_dimension_load_that_is_not_a_dry_run_prints_its_lines_and_no_dry_run_line(
    found: settings.Settings, server: Server
) -> None:
    code, text = command.dimensions(found, False, SECRET)
    assert (code, text.splitlines()) == (
        0,
        [f"{t}: 0 opened, 0 closed, 0 retired, 0 unchanged" for t in DIMENSION_TABLES],
    )


def test_a_dimension_loads_dry_run_prints_the_rows_of_every_dimension_it_would_change(
    found: settings.Settings, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    records = no_records()
    records["dim_system"] = [{"Name": "Planner"}]
    records["dim_site"] = [{"Name": "Site A"}]
    monkeypatch.setattr(command, "cm_records", lambda *_: records)
    code, text = command.dimensions(found, True, SECRET)
    counts = {t: "0 opened" for t in DIMENSION_TABLES} | {
        "dim_system": "1 opened",
        "dim_site": "1 opened",
    }
    assert text.splitlines() == [
        *(f"{t}: {opened}, 0 closed, 0 retired, 0 unchanged" for t, opened in counts.items()),
        "dim_system: open Planner",
        "dim_site: open Site A",
        "Dry run: nothing written",
    ]


def joined(server: Server) -> None:
    """Give the stand-in a row of each dimension the export's install names, from Jan 1, 2026."""
    begun = datetime(2026, 1, 1)
    for table, key, name in (
        ("dim_site", 11, "site a"),
        ("dim_site_system", 12, "system one"),
        ("dim_product_version", 13, "planner 1.0"),
    ):
        server.held[f"[wh].[{table}]"] = [
            {f"{table}_key": -1, "natural_key": "", "row_status": "unknown"}
            | {"effective_from": None, "effective_to": None},
            {f"{table}_key": key, "natural_key": name, "effective_from": begun}
            | {"effective_to": None, "row_status": "current"},
        ]


def test_a_facts_load_whose_every_name_joins_a_row_exits_0(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    joined(server)
    assert command.load_facts(found, written_export(tmp_path), False, SECRET)[0] == 0


INSTALLED = {
    "install_number": 1,
    "dim_site_key": 11,
    "dim_site_system_key": 12,
    "dim_product_version_key": 13,
    "site": "Site A",
    "site_system": "System One",
    "release": "Planner 1.0",
    "updates": None,
    "media": "Disc",
    "installed_on": date(2026, 10, 5),
    "installed_by": "Jem",
    "evidence_origin": "observed",
}


def test_a_facts_load_updates_a_held_row_that_differs_and_writes_that_table_nothing_else(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    source = written_export(tmp_path)
    run = "Demo " + json.loads((source / "manifest.json").read_text())["exported_at"]
    joined(server)
    server.held["[wh].[fact_install]"] = [
        {
            **INSTALLED,
            "case_name": "Case 0",
            "observed_in_run": run,
            "network": "south",
            "workspace": "Demo",
        }
    ]
    command.load_facts(found, source, False, SECRET)
    others = [v for k, v in INSTALLED.items() if k not in ("install_number", "evidence_origin")]
    assert values_written(server, "fact_install") == [
        (*others, "Case 1", "observed", run, "south", "Demo", 1, "south", "Demo")
    ]


LACKING = "CREATE UNIQUE INDEX [ux_dim_site__current] ON [wh].[dim_site] ([natural_key]);"
DIFFERING = "wh.dim_site.name is nvarchar(max) NOT NULL, and the plan states nvarchar(255) NOT NULL"


def test_the_check_exits_1_where_a_statement_is_lacking_and_no_column_differs() -> None:
    assert command.checked("CM", [LACKING], [], [])[0] == 1


def test_the_check_exits_1_where_a_column_differs_and_no_statement_is_lacking() -> None:
    assert command.checked("CM", [], [], [DIFFERING])[0] == 1


def described_otherwise(*_: object) -> catalog.Listing:
    listing = complete()
    listing.tables["dim_site"].description = "Written by cmdb warehouse dimensions."
    return listing


def typed_otherwise(*_: object) -> catalog.Listing:
    listing = complete()
    listing.tables["dim_site"].columns["name"] = ("nvarchar(max)", False)
    return listing


@pytest.mark.parametrize("listing", [described_otherwise, typed_otherwise])
def test_the_checks_json_is_not_ready_where_only_descriptions_or_only_a_column_differ(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch, listing: object
) -> None:
    monkeypatch.setattr(command, "warehouse_listing", listing)
    text = command.tables(found, "check", False, False, SECRET, as_json=True)[1]
    assert json.loads(text)["ready"] is False


def test_apply_runs_what_the_warehouse_database_lacks_there_and_reports_how_many_ran(
    apart: settings.Settings, tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    def short(*_: object) -> catalog.Listing:
        listing = complete()
        listing.tables["dim_site"].indexes.discard("ux_dim_site__current")
        return listing

    monkeypatch.setattr(command, "warehouse_listing", short)
    result = command.tables(apart, "apply", False, False, SECRET)
    assert result == (0, "WH: ran 1 statements")
    assert server.environs == [SECRET]
    assert (server.opened, server.texts()) == (
        [("WH", True)],
        [
            "CREATE UNIQUE INDEX [ux_dim_site__current] ON [wh].[dim_site] ([natural_key])"
            " WHERE [is_current] = 1;"
        ],
    )


def test_a_facts_load_inserts_each_transition_with_its_values_and_the_exports_run(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    source = written_export(tmp_path)
    run = "Demo " + json.loads((source / "manifest.json").read_text())["exported_at"]
    command.load_facts(found, source, False, SECRET)
    inserted = [
        dict(
            zip(re.findall(r"\[([a-z_]+)\]", t.split(" (", 1)[1].split(")", 1)[0]), v, strict=True)
        )
        for t, v in server.ran
        if t.startswith("INSERT INTO [wh].[fact_work_item_transition] ")
    ]
    assert inserted == [
        {
            "work_item_number": 7,
            "revision": 1,
            "work_item_type": None,
            "from_state": None,
            "to_state": "New",
            "changed_at": datetime(2026, 10, 1, 9),
            "changed_by": "Kel",
            "parent_number": None,
            "iteration_path": None,
            "area_path": None,
            "story_points": None,
            "severity": None,
            "state_category": None,
            "title": None,
            "planned_increment": None,
            "change_type": None,
            "cause": None,
            "board_priority": None,
            "found_in_release": None,
            "duplicate_of": None,
            "evidence_origin": "observed",
            "observed_in_run": run,
            "network": "south",
            "workspace": "Demo",
        }
    ]


HELD_TRANSITION = {
    "work_item_number": 7,
    "revision": 1,
    "work_item_type": "Bug",
    "from_state": None,
    "to_state": "New",
    "changed_at": datetime(2026, 10, 1, 9),
    "changed_by": "Kel",
    "parent_number": None,
    "iteration_path": None,
    "area_path": None,
    "story_points": None,
    "severity": None,
    "state_category": None,
    "title": "First",
    "planned_increment": None,
    "change_type": None,
    "cause": None,
    "board_priority": None,
    "found_in_release": None,
    "duplicate_of": None,
    "evidence_origin": "observed",
    "network": "south",
    "workspace": "Demo",
}


def test_a_held_transition_with_no_parent_is_changed_by_a_load_naming_one_and_then_unchanged(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    source = written_export(tmp_path, parent=5)
    run = "Demo " + json.loads((source / "manifest.json").read_text())["exported_at"]
    table = "[wh].[fact_work_item_transition]"
    server.held[table] = [{**HELD_TRANSITION, "observed_in_run": run}]
    first = command.load_facts(found, source, False, SECRET)[1].splitlines()[0]
    server.held[table] = [{**HELD_TRANSITION, "observed_in_run": run, "parent_number": 5}]
    second = command.load_facts(found, source, False, SECRET)[1].splitlines()[0]
    assert [first, second] == [
        "fact_work_item_transition: 1 read, 0 added, 1 changed, 0 unchanged",
        "fact_work_item_transition: 1 read, 0 added, 0 changed, 1 unchanged",
    ]


def test_a_facts_load_names_the_record_types_of_the_export_it_does_not_load(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    from cmkit.record import export as record_export

    source = written_export(tmp_path)
    record_export.write(
        tmp_path,
        source,
        ["work_item", "work_item_state", "install", "commit"],
        "Demo",
        "south",
    )
    text = command.load_facts(found, source, False, SECRET)[1]
    assert text.splitlines() == [*FACT_LINES, "Not loaded: commit"]


def test_script_run_a_second_time_writes_the_script_again(found: settings.Settings) -> None:
    first = command.tables(found, "script", True, False, SECRET)
    path = found.output_folder / "scripts" / "CM-wh.sql"
    written = path.read_text(encoding="utf-8")
    path.write_text("an older script", encoding="utf-8")
    assert command.tables(found, "script", True, False, SECRET) == first
    assert path.read_text(encoding="utf-8") == written


class Catalog(Connection):
    """Stands in for a database's connection, answering each catalog query from `catalog.json`."""

    def __init__(self) -> None:
        super().__init__()
        self.given: dict[str, tuple[object, ...]] = {}

    def answer(self, text: str, values: tuple[object, ...]) -> list[list[object]]:
        name = next(n for n, query in catalog.QUERIES.items() if query == text)
        self.given[name] = values
        return catalog_rows()[name]


@pytest.fixture
def read(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, Catalog]]:
    """Put a stand-in for `database.connect` that records the database each read opens."""
    opened: list[tuple[str, Catalog]] = []

    @contextmanager
    def connect(given: Place, name: str, environ: object) -> Iterator[Catalog]:
        assert (given.server, environ) == ("db-host", SECRET)
        opened.append((name, Catalog()))
        yield opened[-1][1]

    monkeypatch.setattr(database, "connect", connect)
    return opened


def schema_given(schema: str) -> dict[str, tuple[object, ...]]:
    """Return the values each catalog query takes: all but the list of schemas name one schema."""
    return {"schemas": ()} | {
        query: (schema,)
        for query in ("columns", "references", "indexes", "keys", "checks", "descriptions")
    }


def test_the_cm_listing_reads_the_cm_tables_schema_of_the_cm_database(
    tmp_path: Path, read: list[tuple[str, Catalog]]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + 'database = "WH"\n')
    listing = command.cm_listing(settings.load(tmp_path), SECRET)
    [(name, connection)] = read
    assert (name, connection.given) == ("CM", schema_given("cm"))
    assert listing == cm_listing()


def test_the_warehouse_listing_reads_the_warehouse_schema_of_the_warehouse_database(
    tmp_path: Path, read: list[tuple[str, Catalog]]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + 'database = "WH"\nschema = "facts_wh"\n')
    command.warehouse_listing(settings.load(tmp_path), SECRET)
    [(name, connection)] = read
    assert (name, connection.given) == ("WH", schema_given("facts_wh"))


@pytest.fixture
def reads(
    found: settings.Settings, server: Server, monkeypatch: pytest.MonkeyPatch
) -> list[tuple[str, tuple[object, ...]]]:
    """Put recording stand-ins for the commands' reads, and return what each was given."""
    calls: list[tuple[str, tuple[object, ...]]] = []

    def recorded(name: str, answer: Callable[[], object]) -> Callable[..., object]:
        def read(*given: object) -> object:
            calls.append((name, given))
            return answer()

        return read

    monkeypatch.setattr(command, "cm_listing", recorded("cm", cm_catalog))
    monkeypatch.setattr(command, "warehouse_listing", recorded("wh", complete))
    monkeypatch.setattr(command, "cm_records", recorded("records", no_records))
    return calls


def test_check_reads_both_listings_with_the_settings_and_environment_it_took(
    found: settings.Settings, reads: list[tuple[str, tuple[object, ...]]]
) -> None:
    command.tables(found, "check", False, False, SECRET)
    assert reads == [("cm", (found, SECRET)), ("wh", (found, SECRET))]


def test_a_dimension_load_reads_its_listings_and_the_records_of_the_dimensions_planned(
    found: settings.Settings, reads: list[tuple[str, tuple[object, ...]]]
) -> None:
    command.dimensions(found, False, SECRET)
    (cm, wh, (name, given)) = reads
    planned = given[2]
    assert isinstance(planned, plan.Plan)
    assert (cm, wh, name, given[:2], [d.table for d in planned.dimensions]) == (
        ("cm", (found, SECRET)),
        ("wh", (found, SECRET)),
        "records",
        (found, SECRET),
        list(DIMENSION_TABLES),
    )


def test_a_facts_load_reads_both_listings_with_the_settings_and_environment_it_took(
    found: settings.Settings, reads: list[tuple[str, tuple[object, ...]]], tmp_path: Path
) -> None:
    command.load_facts(found, written_export(tmp_path), False, SECRET)
    assert reads == [("cm", (found, SECRET)), ("wh", (found, SECRET))]


def test_a_dimension_loads_dry_run_names_the_rows_it_would_close_and_retire(
    found: settings.Settings, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    records = no_records()
    records["dim_site"] = [{"Name": "Site A", "description": "North"}]
    monkeypatch.setattr(command, "cm_records", lambda *_: records)
    server.held["[wh].[dim_site]"] = [site_row(4, "Site A", "South"), site_row(5, "Site B", "")]
    text = command.dimensions(found, True, SECRET)[1]
    body = json.loads(command.dimensions(found, True, SECRET, as_json=True)[1])
    assert text.splitlines()[len(DIMENSION_TABLES) : -1] == [
        "dim_site: open Site A",
        "dim_site: close Site A",
        "dim_site: retire Site B",
    ]
    assert (body["rows"]["dim_site"]["close"], body["rows"]["dim_site"]["retire"]) == (
        ["Site A"],
        ["Site B"],
    )


def test_a_facts_load_of_an_export_with_no_transitions_loads_its_installs(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    from cmkit.record import export as record_export
    from cmkit.store import store

    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "insert into install (id, site_key, system_key, site, system, release, updates, "
            "media, date, installed_by, case_name, loaded_at) values (1, 'site a', 'system one', "
            "'Site A', 'System One', 'Planner 1.0', '', 'Disc', '2026-10-05', 'Jem', 'Case 1', "
            "'2026-10-06T00:00:00Z')"
        )
        db.commit()
    source = tmp_path / "records"
    types = ["work_item", "work_item_state", "install"]
    record_export.write(tmp_path, source, types, "Demo", "south")
    joined(server)
    assert command.load_facts(found, source, False, SECRET) == (
        0,
        "fact_work_item_transition: 0 read, 0 added, 0 changed, 0 unchanged\n"
        "fact_work_item_revision: 0 read, 0 added, 0 changed, 0 unchanged\n"
        "fact_install: 1 read, 1 added, 0 changed, 0 unchanged\n"
        "dim_area_path: 0 opened, 0 closed, 0 retired, 0 unchanged\n"
        "fact_work_item_release: left as it was, since the export has no work_item_release"
        " records\n"
        "fact_pi_objective: left as it was, since the export has no pi_objective records\n"
        "fact_atc_measure: left as it was, since the export has no atc_measure records\n"
        "fact_pull_request: left as it was, since the export has no pull_request records\n"
        "fact_atc_run: left as it was, since the export has no atc_run records\n"
        "fact_release: left as it was, since the export has no tag records\n"
        "fact_submission: left as it was, since the export has no submission records\n"
        "fact_release_scan: left as it was, since the export has no release_scan records\n"
        "fact_design_finding: left as it was, since the export has no design_finding records\n"
        "fact_design_reading: left as it was, since the export has no design_object records\n"
        "fact_site_expected: left as it was, since the export has no site_expected records\n"
        "dim_iteration: left as it was, since the export has no iteration records",
    )


def test_a_facts_load_refuses_a_warehouse_lacking_part_of_the_plan_naming_its_database(
    found: settings.Settings, server: Server, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def short(*_: object) -> catalog.Listing:
        listing = complete()
        del listing.tables["fact_install"]
        return listing

    monkeypatch.setattr(command, "warehouse_listing", short)
    with pytest.raises(
        Failure, match="^CM lacks part of the wh plan; run cm warehouse tables check$"
    ):
        command.load_facts(found, written_export(tmp_path), False, SECRET)
    assert server.ran == []


REBUILDABLE = WORKSPACE + "rebuildable = true\n"


def rebuildable(tmp_path: Path) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(REBUILDABLE)
    return settings.load(tmp_path)


def no_cm_read(*_: object) -> catalog.Listing:
    raise AssertionError("the CM database was read")


def test_the_drop_refuses_a_warehouse_not_marked_rebuildable_before_it_reads_a_database(
    found: settings.Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(command, "cm_listing", no_cm_read)
    with pytest.raises(Failure, match="warehouse.rebuildable"):
        command.tables(found, "drop", False, False, SECRET, confirm="CM")


def test_the_drop_refuses_a_confirm_that_names_another_database_naming_both(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(command, "cm_listing", no_cm_read)
    with pytest.raises(Failure, match="--confirm names Other, and the settings file names CM"):
        command.tables(rebuildable(tmp_path), "drop", False, False, SECRET, confirm="Other")


def dropped(server: Server) -> list[str]:
    return re.findall(r"^DROP TABLE \[wh\]\.\[([a-z_]+)\];$", "\n".join(server.writes()), re.M)


def test_the_drop_drops_the_planned_tables_facts_then_dimensions_then_control_in_one_transaction(
    tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    def holding_the_teams(*_: object) -> catalog.Listing:
        listing = complete()
        listing.tables["team_notes"] = catalog.Listed()
        return listing

    monkeypatch.setattr(command, "warehouse_listing", holding_the_teams)
    code, text = command.tables(rebuildable(tmp_path), "drop", False, False, SECRET, confirm="CM")
    assert (code, text) == (0, "CM: dropped 25 tables")
    assert dropped(server) == [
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
        *PLANNED_DIMENSIONS,
        "load_control",
    ]
    assert (server.opened, server.ended) == ([("CM", False)], ["commit"])
    assert server.environs == [SECRET]


def test_the_drop_s_dry_run_prints_the_statements_and_runs_none(
    tmp_path: Path, server: Server
) -> None:
    code, text = command.tables(rebuildable(tmp_path), "drop", False, True, SECRET, confirm="CM")
    assert code == 0
    assert "DROP TABLE [wh].[fact_install];" in text
    assert text.count("DROP TABLE ") == 25
    assert server.writes() == []


def test_the_drop_leaves_out_a_planned_table_the_warehouse_lacks(
    tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    def lacking_installs(*_: object) -> catalog.Listing:
        listing = complete()
        del listing.tables["fact_install"]
        return listing

    monkeypatch.setattr(command, "warehouse_listing", lacking_installs)
    code, text = command.tables(rebuildable(tmp_path), "drop", False, False, SECRET, confirm="CM")
    assert (code, text) == (0, "CM: dropped 24 tables")
    assert "fact_install" not in dropped(server)


APART_REBUILDABLE = WORKSPACE + 'database = "WH"\nrebuildable = true\n'


def apart_rebuildable(tmp_path: Path) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(APART_REBUILDABLE)
    return settings.load(tmp_path)


def test_the_drop_of_a_warehouse_apart_takes_the_warehouse_s_name_and_drops_there(
    tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    found = apart_rebuildable(tmp_path)
    with pytest.raises(Failure, match="--confirm names CM, and the settings file names WH"):
        command.tables(found, "drop", False, False, SECRET, confirm="CM")
    assert command.tables(found, "drop", False, False, SECRET, confirm="WH")[0] == 0
    assert server.opened == [("WH", False)]


def test_the_drop_prints_json_on_request(tmp_path: Path, server: Server) -> None:
    code, text = command.tables(
        rebuildable(tmp_path), "drop", False, False, SECRET, as_json=True, confirm="CM"
    )
    assert (code, json.loads(text)) == (0, {"database": "CM", "dropped": 25})


def test_the_drop_connects_as_the_rebuild_login_where_the_settings_file_names_one(
    tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    from kitcore import sqlserver as database

    signed: list[tuple[str, str]] = []
    connect = database.connect

    def noting(given: Place, *rest: Any, **named: Any) -> Any:
        signed.append((given.user, given.password_variable))
        return connect(given, *rest, **named)

    monkeypatch.setattr(database, "connect", noting)
    (tmp_path / "settings.toml").write_text(
        REBUILDABLE + 'rebuild_user = "rebuilder"\nrebuild_password_variable = "REBUILD_SECRET"\n'
    )
    found = settings.load(tmp_path)
    environ = {**SECRET, "REBUILD_SECRET": "not-a-real-password"}
    assert command.tables(found, "drop", False, False, environ, confirm="CM")[0] == 0
    assert signed == [("rebuilder", "REBUILD_SECRET")]
    signed.clear()
    assert command.tables(rebuildable(tmp_path), "drop", False, False, SECRET, confirm="CM")[0] == 0
    assert signed == [("loader", "CM_WAREHOUSE_PASSWORD")]


def test_the_drop_reads_the_catalogs_and_writes_its_dry_run_as_the_everyday_login(
    tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    read_as: list[str] = []

    def cm_read(given: settings.Settings, *_: object) -> catalog.Listing:
        read_as.append(given.warehouse_user)
        return cm_catalog()

    def warehouse_read(given: settings.Settings, *_: object) -> catalog.Listing:
        read_as.append(given.warehouse_user)
        return complete()

    monkeypatch.setattr(command, "cm_listing", cm_read)
    monkeypatch.setattr(command, "warehouse_listing", warehouse_read)
    (tmp_path / "settings.toml").write_text(REBUILDABLE + 'rebuild_user = "rebuilder"\n')
    found = settings.load(tmp_path)
    code, text = command.tables(found, "drop", False, True, SECRET, confirm="CM")
    assert (code, read_as, server.opened) == (0, ["loader", "loader"], [])
    assert text.count("DROP TABLE ") == 25


def test_control_prints_each_loaders_last_run_in_the_warehouse(
    found: settings.Settings, server: Server
) -> None:
    server.held["[wh].[load_control]"] = [
        {
            "loader": "facts",
            "network": "south",
            "workspace": "Demo",
            "last_run": AT,
            "watermark": "2026-10-19T20:00:00Z",
            "message": "fact_install read 1, added 1",
        }
    ]
    code, text = command.control(found, SECRET)
    assert code == 0
    assert text.splitlines()[0].split() == [
        "Loader",
        "Network",
        "Workspace",
        "Last",
        "run",
        "Watermark",
        "Message",
    ]
    assert "facts" in text and "2026-10-19T21:00:00" in text
    body = json.loads(command.control(found, SECRET, as_json=True)[1])
    assert body["rows"][0]["Loader"] == "facts" and body["database"] == "CM"


def test_settings_writes_the_warehouse_section_where_the_file_has_none(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "office"\n')
    plain = settings.load(tmp_path)
    code, text = command.write_settings(
        plain, server="db-host", cm_database="CM", user="loader", port=1433
    )
    assert code == 0 and "[warehouse]" in text
    written = settings.load(tmp_path)
    assert (written.warehouse_server, written.warehouse_cm_database, written.warehouse_user) == (
        "db-host",
        "CM",
        "loader",
    )
    assert written.warehouse_port == 1433
    with pytest.raises(Failure, match="has a warehouse section already"):
        command.write_settings(written, server="other", cm_database="CM", user="loader")


def test_settings_refuses_a_sql_sign_in_with_no_user_and_leaves_the_file(tmp_path: Path) -> None:
    body = '[workspace]\nname = "Demo"\nnetwork = "office"\n'
    (tmp_path / "settings.toml").write_text(body)
    with pytest.raises(Failure, match="warehouse.user"):
        command.write_settings(settings.load(tmp_path), server="db-host", cm_database="CM")
    assert (tmp_path / "settings.toml").read_text() == body


def test_a_facts_load_opens_the_iterations_and_the_area_paths_the_export_names(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    from cmkit.record import export as record_export
    from cmkit.store import store

    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "insert into work_item (id, rev, type, title, state, created, changed, area_path)"
            " values (7, 1, 'Bug', 'First', 'New', '2026-10-01T08:00:00Z',"
            " '2026-10-01T09:00:00Z', 'P\\Team A')"
        )
        db.execute("insert into iteration values ('P\\Iteration 1', '2026-10-05', '2026-10-16')")
        db.commit()
    source = tmp_path / "records"
    types = ["work_item", "work_item_state", "install", "iteration"]
    record_export.write(tmp_path, source, types, "Demo", "south")
    code, text = command.load_facts(found, source, False, SECRET)
    assert code == 0
    assert values_written(server, "dim_iteration")[-1] == (
        "p\\iteration 1",
        "P\\Iteration 1",
        date(2026, 10, 5),
        date(2026, 10, 16),
        None,
        AT,
    )
    assert values_written(server, "dim_area_path")[-1] == ("p\\team a", "P\\Team A", AT)
    assert "dim_iteration: 1 opened, 0 closed, 0 retired, 0 unchanged" in text.splitlines()


def test_a_facts_load_of_an_export_without_iteration_records_leaves_the_iterations_as_they_were(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    server.held["[wh].[dim_iteration]"] = [
        {"dim_iteration_key": 4, "natural_key": "p\\iteration 1", "name": "P\\Iteration 1"}
        | {"start": date(2026, 10, 5), "finish": date(2026, 10, 16), "is_current": 1}
    ]
    code, text = command.load_facts(found, written_export(tmp_path), False, SECRET)
    assert values_written(server, "dim_iteration") == []
    assert (
        "dim_iteration: left as it was, since the export has no iteration records"
        in text.splitlines()
    )


def test_a_facts_load_leaves_the_pull_requests_as_they_were_where_the_export_lacks_their_votes(
    found: settings.Settings, server: Server, tmp_path: Path
) -> None:
    from cmkit.record import export as record_export

    source = written_export(tmp_path)
    record_export.write(
        tmp_path,
        source,
        ["work_item", "work_item_state", "install", "pull_request"],
        "Demo",
        "south",
    )
    text = command.load_facts(found, source, False, SECRET)[1]
    lines = text.splitlines()
    assert (
        "fact_pull_request: left as it was, since the export has no pull_request_vote records"
        in lines
    )
    assert not [line for line in lines if line.startswith("fact_pull_request: ") and "read" in line]
