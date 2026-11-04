import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from cmkit.warehouse import catalog, compare, plan
from tests.unit.warehouse_catalog import cm_listing

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "warehouse"


def planned() -> plan.Plan:
    return plan.plan(cm_listing(), "wh")


def test_an_empty_database_lacks_the_schema_tables_indexes_keys_and_descriptions_in_order() -> None:
    found = compare.statements(planned().tables, catalog.Listing())
    kinds = [s.split(" [")[0].split(" @")[0].replace("UNIQUE ", "") for s in found]
    first = {kind: kinds.index(kind) for kind in dict.fromkeys(kinds)}
    assert list(first) == [
        "CREATE SCHEMA",
        "CREATE TABLE",
        "CREATE INDEX",
        "ALTER TABLE",
        "EXEC sp_addextendedproperty",
    ]
    assert found[0] == "CREATE SCHEMA [wh];"
    assert kinds == sorted(kinds, key=list(first).index)


def held(tables: list[plan.Table]) -> catalog.Listing:
    """Return the listing of a database that has every table, index, key, and description."""
    found = catalog.Listing({"wh"})
    for table in tables:
        found.tables[table.name] = catalog.Listed(
            columns={
                c.name: (c.sql_type.replace(" IDENTITY(1,1)", ""), c.nullable)
                for c in table.columns
            },
            indexes={i.name for i in table.indexes},
            keys={k.name for k in table.keys},
            checks={name for name, _ in table.checks},
            description=table.description,
            column_descriptions={c.name: c.description for c in table.columns if c.description},
        )
    return found


def site(tables: list[plan.Table]) -> plan.Table:
    return next(t for t in tables if t.name == "dim_site")


def test_a_table_that_lacks_one_column_lacks_only_that_columns_add() -> None:
    tables = planned().tables
    listing = held(tables)
    del listing.tables["dim_site"].columns["is_current"]
    del listing.tables["dim_site"].column_descriptions["is_current"]
    assert compare.lacking(tables, listing) == [
        "ALTER TABLE [wh].[dim_site] ADD [is_current] bit NOT NULL;"
    ]


def test_a_table_that_lacks_an_index_or_a_key_lacks_only_that_statement() -> None:
    tables = planned().tables
    listing = held(tables)
    listing.tables["dim_site"].indexes.discard("ux_dim_site__current")
    listing.tables["fact_install"].keys.discard("fk_fact_install__dim_site")
    assert compare.lacking(tables, listing) == [
        "CREATE UNIQUE INDEX [ux_dim_site__current] ON [wh].[dim_site] ([natural_key])"
        " WHERE [is_current] = 1;",
        "ALTER TABLE [wh].[fact_install] ADD CONSTRAINT [fk_fact_install__dim_site] FOREIGN KEY "
        "([dim_site_key]) REFERENCES [wh].[dim_site] ([dim_site_key]);",
    ]


def test_a_table_that_lacks_a_check_lacks_only_that_checks_add() -> None:
    tables = planned().tables
    listing = held(tables)
    listing.tables["dim_site"].checks.discard("ck_dim_site__row_status")
    assert compare.lacking(tables, listing) == [
        "ALTER TABLE [wh].[dim_site] ADD CONSTRAINT [ck_dim_site__row_status] CHECK "
        "([row_status] IN ('current', 'retired', 'unknown'));",
    ]


def test_a_table_that_lacks_two_checks_lacks_both_in_the_plans_order_after_its_keys() -> None:
    planned_tables = planned().tables
    index = next(i for i, t in enumerate(planned_tables) if t.name == "dim_site")
    second = ("ck_dim_site__name", "[name] <> ''")
    site = replace(planned_tables[index], checks=(*planned_tables[index].checks, second))
    tables = [*planned_tables[:index], site, *planned_tables[index + 1 :]]
    listing = held(tables)
    listing.tables["dim_site"].checks.clear()
    listing.tables["fact_install"].keys.discard("fk_fact_install__dim_site")
    assert compare.lacking(tables, listing) == [
        "ALTER TABLE [wh].[fact_install] ADD CONSTRAINT [fk_fact_install__dim_site] FOREIGN KEY "
        "([dim_site_key]) REFERENCES [wh].[dim_site] ([dim_site_key]);",
        "ALTER TABLE [wh].[dim_site] ADD CONSTRAINT [ck_dim_site__row_status] CHECK "
        "([row_status] IN ('current', 'retired', 'unknown'));",
        "ALTER TABLE [wh].[dim_site] ADD CONSTRAINT [ck_dim_site__name] CHECK ([name] <> '');",
    ]


def test_a_description_absent_or_stated_otherwise_is_listed_apart_from_the_structure() -> None:
    tables = planned().tables
    listing = held(tables)
    listing.tables["dim_site"].description = "Written by cmdb warehouse dimensions."
    del listing.tables["dim_site"].column_descriptions["is_current"]
    assert compare.lacking(tables, listing) == []
    assert compare.described(tables, listing) == [
        "EXEC sp_updateextendedproperty @name = N'MS_Description', "
        "@value = N'The actual_location table. Written by cm warehouse dimensions.', "
        "@level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', "
        "@level1name = N'dim_site';",
        "EXEC sp_addextendedproperty @name = N'MS_Description', "
        "@value = N'1 for the row in effect now', @level0type = N'SCHEMA', @level0name = N'wh', "
        "@level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', "
        "@level2name = N'is_current';",
    ]


def test_a_column_typed_or_nullable_otherwise_is_reported_with_both_phrases() -> None:
    tables = planned().tables
    listing = held(tables)
    listing.tables["dim_site"].columns["name"] = ("nvarchar(max)", False)
    listing.tables["dim_site"].columns["effective_to"] = ("datetime2", False)
    assert compare.differences(tables, listing) == [
        "wh.dim_site.name is nvarchar(max) NOT NULL, and the plan states nvarchar(255) NOT NULL",
        "wh.dim_site.effective_to is datetime2 NOT NULL, and the plan states datetime2 NULL",
    ]


def test_a_columns_type_is_compared_with_its_identity_clause_and_case_set_aside() -> None:
    tables = planned().tables
    listing = held(tables)
    listing.tables["dim_site"].columns["dim_site_key"] = ("INT", False)
    listing.tables["dim_site"].columns["name"] = ("NVARCHAR(255)", False)
    assert compare.differences(tables, listing) == []


def test_a_table_the_plan_does_not_state_is_reported() -> None:
    tables = planned().tables
    listing = held(tables)
    listing.tables["dim_vendor"] = catalog.Listed()
    assert compare.differences(tables, listing) == ["wh.dim_vendor is not a table the plan states"]


def test_a_database_that_matches_the_plan_lacks_nothing_and_differs_in_nothing() -> None:
    tables = planned().tables
    listing = held(tables)
    assert compare.statements(tables, listing) == []
    assert compare.differences(tables, listing) == []


PARENT = "ALTER TABLE [wh].[fact_work_item_transition] ADD [parent_number] int NULL;"
NETWORKS = [
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [network] nvarchar(16) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [workspace] nvarchar(64) NULL;",
    "ALTER TABLE [wh].[fact_install] ADD [network] nvarchar(16) NULL;",
    "ALTER TABLE [wh].[fact_install] ADD [workspace] nvarchar(64) NULL;",
    "ALTER TABLE [wh].[load_control] ADD [network] nvarchar(16) NULL;",
    "ALTER TABLE [wh].[load_control] ADD [workspace] nvarchar(64) NULL;",
]
VALUE_NAMES = [
    "iteration_path",
    "area_path",
    "story_points",
    "severity",
    "state_category",
    "title",
    "planned_increment",
    "change_type",
    "cause",
    "board_priority",
    "found_in_release",
    "duplicate_of",
]
VALUES = [
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [iteration_path] nvarchar(512) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [area_path] nvarchar(512) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [story_points] decimal(9,2) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [severity] nvarchar(64) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [state_category] nvarchar(32) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [title] nvarchar(512) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [planned_increment] nvarchar(128) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [change_type] nvarchar(128) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [cause] nvarchar(128) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [board_priority] nvarchar(64) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [found_in_release] nvarchar(255) NULL;",
    "ALTER TABLE [wh].[fact_work_item_transition] ADD [duplicate_of] int NULL;",
]
NEW_TABLES = [
    "dim_iteration",
    "dim_area_path",
    "fact_work_item_revision",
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
]
DIM_INDEXES = [
    "CREATE UNIQUE INDEX [ux_dim_iteration__current] ON [wh].[dim_iteration] ([natural_key]) "
    "WHERE [is_current] = 1;",
    "CREATE INDEX [ix_dim_iteration__natural_key] ON [wh].[dim_iteration] "
    "([natural_key], [effective_from]);",
    "CREATE UNIQUE INDEX [ux_dim_area_path__current] ON [wh].[dim_area_path] ([natural_key]) "
    "WHERE [is_current] = 1;",
    "CREATE INDEX [ix_dim_area_path__natural_key] ON [wh].[dim_area_path] "
    "([natural_key], [effective_from]);",
]
IDENTITIES = [
    "CREATE UNIQUE INDEX [ux_fact_work_item_transition__network_workspace_identity] "
    "ON [wh].[fact_work_item_transition] ([network], [workspace], [work_item_number], [revision]);",
    "CREATE UNIQUE INDEX [ux_fact_work_item_revision__network_workspace_identity] "
    "ON [wh].[fact_work_item_revision] ([network], [workspace], [work_item_number], [revision]);",
    "CREATE UNIQUE INDEX [ux_fact_install__network_workspace_identity] "
    "ON [wh].[fact_install] ([network], [workspace], [install_number]);",
    "CREATE UNIQUE INDEX [ux_fact_work_item_release__network_workspace_identity] "
    "ON [wh].[fact_work_item_release] ([network], [workspace], [work_item_number]);",
    "CREATE UNIQUE INDEX [ux_fact_pi_objective__network_workspace_identity] "
    "ON [wh].[fact_pi_objective] ([network], [workspace], [increment], [area_path], [objective],"
    " [loaded_at]);",
    "CREATE UNIQUE INDEX [ux_fact_atc_measure__network_workspace_identity] "
    "ON [wh].[fact_atc_measure] ([network], [workspace], [repository], [build_id], [job_attempt],"
    " [kind], [part], [measure]);",
    "CREATE UNIQUE INDEX [ux_fact_pull_request__network_workspace_identity] "
    "ON [wh].[fact_pull_request] ([network], [workspace], [repository], [pull_request_number]);",
    "CREATE UNIQUE INDEX [ux_fact_atc_run__network_workspace_identity] "
    "ON [wh].[fact_atc_run] ([network], [workspace], [repository], [build_id], [job_attempt]);",
    "CREATE UNIQUE INDEX [ux_fact_release__network_workspace_identity] "
    "ON [wh].[fact_release] ([network], [workspace], [tag]);",
    "CREATE UNIQUE INDEX [ux_fact_submission__network_workspace_identity] "
    "ON [wh].[fact_submission] ([network], [workspace], [contract], [delivery_order],"
    " [deliverable], [due]);",
    "CREATE UNIQUE INDEX [ux_fact_release_scan__network_workspace_identity] "
    "ON [wh].[fact_release_scan] ([network], [workspace], [tag], [tool], [category]);",
    "CREATE UNIQUE INDEX [ux_fact_design_finding__network_workspace_identity] "
    "ON [wh].[fact_design_finding] ([network], [workspace], [tag], [finding]);",
    "CREATE UNIQUE INDEX [ux_fact_design_reading__network_workspace_identity] "
    "ON [wh].[fact_design_reading] ([network], [workspace], [release], [database], [side]);",
    "CREATE UNIQUE INDEX [ux_fact_site_expected__network_workspace_identity] "
    "ON [wh].[fact_site_expected] ([network], [workspace], [site], [system]);",
    "CREATE UNIQUE INDEX [ux_load_control__loader_network_workspace] "
    "ON [wh].[load_control] ([loader], [network], [workspace]);",
]


def test_a_warehouse_cmdb_kit_built_lacks_the_parent_and_network_columns_besides_descriptions() -> (
    None
):
    rows: dict[str, list[list[Any]]] = json.loads((FIXTURES / "wh-catalog.json").read_text())
    listing = catalog.listing_of(rows)
    tables = planned().tables
    lacking = compare.lacking(tables, listing)
    made, rest = lacking[: len(NEW_TABLES)], lacking[len(NEW_TABLES) :]
    # A warehouse made before the work item values gains their tables whole, and the columns.
    assert [m.split("(", 1)[0] for m in made] == [
        f"CREATE TABLE [wh].[{name}] " for name in NEW_TABLES
    ]
    assert rest == [PARENT, *VALUES, *NETWORKS, *DIM_INDEXES, *IDENTITIES]
    assert compare.differences(tables, listing) == []
    described = compare.described(tables, listing)
    targets = {
        (
            s.split("@level1name = N'")[1].split("'")[0],
            s.partition("@level2name = N'")[2][:-2] or None,
        )
        for s in described
    }
    every = {(t.name, None) for t in tables} | {(t.name, c.name) for t in tables for c in t.columns}
    assert (targets, len(described)) == (every, len(every))
    added = [s for s in described if s.startswith("EXEC sp_addextendedproperty ")]
    updated = [s for s in described if s.startswith("EXEC sp_updateextendedproperty ")]
    new = {t.name: ["", *(c.name for c in t.columns)] for t in tables if t.name in NEW_TABLES}
    assert ([s.partition("@level2name = N'")[2][:-2] for s in added], len(updated)) == (
        [
            *new["dim_iteration"],
            *new["dim_area_path"],
            "parent_number",
            *VALUE_NAMES,
            "network",
            "workspace",
            *new["fact_work_item_revision"],
            "network",
            "workspace",
            *new["fact_work_item_release"],
            *new["fact_pi_objective"],
            *new["fact_atc_measure"],
            *new["fact_pull_request"],
            *new["fact_atc_run"],
            *new["fact_release"],
            *new["fact_submission"],
            *new["fact_release_scan"],
            *new["fact_design_finding"],
            *new["fact_design_reading"],
            *new["fact_site_expected"],
            "network",
            "workspace",
        ],
        len(every) - (1 + len(VALUE_NAMES) + 6) - sum(len(names) for names in new.values()),
    )


def test_a_table_the_database_lacks_does_not_stop_the_comparison_of_the_tables_after_it() -> None:
    tables = planned().tables
    listing = held(tables)
    del listing.tables["dim_system"]
    listing.tables["dim_site"].columns["name"] = ("nvarchar(max)", False)
    assert compare.differences(tables, listing) == [
        "wh.dim_site.name is nvarchar(max) NOT NULL, and the plan states nvarchar(255) NOT NULL"
    ]


DROP_TRANSITION_IDENTITY = (
    "DROP INDEX [ux_fact_work_item_transition__identity] ON [wh].[fact_work_item_transition];"
)


def test_a_held_index_a_planned_table_replaces_is_dropped_and_no_other_index() -> None:
    tables = planned().tables
    listing = held(tables)
    assert compare.replaced(tables, listing) == []
    listing.tables["fact_work_item_transition"].indexes.add(
        "ux_fact_work_item_transition__identity"
    )
    listing.tables["fact_install"].indexes.add("ix_fact_install__by_hand")
    assert compare.replaced(tables, listing) == [DROP_TRANSITION_IDENTITY]


def test_a_replaced_index_is_dropped_before_the_index_that_takes_its_place_is_created() -> None:
    tables = planned().tables
    listing = held(tables)
    transitions = listing.tables["fact_work_item_transition"]
    transitions.indexes = {"ux_fact_work_item_transition__identity"}
    found = compare.statements(tables, listing)
    created = next(
        i
        for i, s in enumerate(found)
        if "[ux_fact_work_item_transition__network_workspace_identity]" in s
    )
    assert found.index(DROP_TRANSITION_IDENTITY) < created
