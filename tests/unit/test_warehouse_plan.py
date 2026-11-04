from pathlib import Path

import pytest

from cmkit.warehouse import catalog, plan
from tests.unit.warehouse_catalog import cm_listing

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "warehouse"
DIMENSIONS = [
    ("dim_system", "system"),
    ("dim_software", "software"),
    ("dim_product_version", "version"),
    ("dim_site", "actual_location"),
    ("dim_site_system", "fielded_capability"),
    ("dim_capability_configuration", "capability_configuration"),
    ("dim_information", "information"),
    ("dim_service", "service"),
]


def cm() -> catalog.Listing:
    return cm_listing()


def test_the_eight_dimensions_are_planned_each_from_its_cm_table() -> None:
    found = plan.plan(cm(), "wh")
    assert [(d.table, d.source) for d in found.dimensions] == DIMENSIONS
    dimensions = [t.name for t in found.tables if t.kind == "dimension"]
    assert dimensions == [*(table for table, _ in DIMENSIONS), "dim_iteration", "dim_area_path"]


def test_a_cm_table_the_database_lacks_is_listed_and_its_dimension_is_not_planned() -> None:
    listing = cm()
    del listing.tables["service"]
    found = plan.plan(listing, "wh")
    assert found.lacking == ["dim_service: the CM tables have no service"]
    assert "dim_service" not in [t.name for t in found.tables]
    assert not found.ready


def test_a_catalog_with_all_eight_cm_tables_gives_a_ready_plan() -> None:
    found = plan.plan(cm(), "wh")
    assert found.lacking == []
    assert found.ready


def dimension(name: str, listing: catalog.Listing | None = None) -> plan.Dimension:
    found = plan.plan(listing or cm(), "wh")
    return next(d for d in found.dimensions if d.table == name)


def columns(name: str, listing: catalog.Listing | None = None) -> list[str]:
    return [a.column for a in dimension(name, listing).attributes]


def test_the_records_own_columns_are_no_attribute() -> None:
    found = columns("dim_system")
    assert "description" in found
    assert not {"id", "name", "created_at", "updated_at"} & set(found)


def table(name: str, listing: catalog.Listing | None = None) -> plan.Table:
    return next(t for t in plan.plan(listing or cm(), "wh").tables if t.name == name)


def column(name: str, column_name: str) -> plan.Column:
    return next(c for c in table(name).columns if c.name == column_name)


def test_an_int_column_with_a_foreign_key_is_a_reference_kept_as_the_name_it_names() -> None:
    owner = next(a for a in dimension("dim_system").attributes if a.source == "developed_by_id")
    assert (owner.column, owner.kind) == ("developed_by", "reference")
    assert "developed_by_id" not in columns("dim_system")
    assert column("dim_system", "developed_by").sql_type == "nvarchar(255)"


def with_column(source: str, name: str, sql_type: str) -> catalog.Listing:
    listing = cm()
    listing.tables[source].columns[name] = (sql_type, True)
    return listing


def test_an_int_column_with_no_foreign_key_is_a_number_even_where_it_ends_in_id() -> None:
    listing = with_column("system", "build_id", "int")
    build = next(a for a in dimension("dim_system", listing).attributes if a.source == "build_id")
    assert (build.column, build.kind) == ("build_id", "number")
    assert (
        next(c for c in table("dim_system", listing).columns if c.name == "build_id").sql_type
        == "int"
    )


def kind_and_type(dimension_name: str, listing: catalog.Listing, name: str) -> tuple[str, str]:
    kind = next(a.kind for a in dimension(dimension_name, listing).attributes if a.source == name)
    return kind, next(c.sql_type for c in table(dimension_name, listing).columns if c.name == name)


def test_a_bit_column_is_a_flag_and_a_date_column_a_date() -> None:
    listing = with_column("system", "is_active", "bit")
    assert kind_and_type("dim_system", listing, "is_active") == ("flag", "bit")
    assert kind_and_type("dim_system", listing, "support_ends_on") == ("date", "date")


def test_text_of_either_length_is_kept_as_nvarchar_max() -> None:
    listing = with_column("system", "code", "nvarchar(255)")
    assert kind_and_type("dim_system", listing, "code") == ("text", "nvarchar(max)")
    assert kind_and_type("dim_system", listing, "product_type") == ("text", "nvarchar(max)")


def test_a_column_of_a_type_the_kit_does_not_know_is_no_attribute() -> None:
    listing = with_column("system", "reviewed_at", "datetime2")
    assert "reviewed_at" not in columns("dim_system", listing)


def test_a_link_table_is_a_list_column_with_one_target_column_or_one_per_type() -> None:
    listing = cm()
    listing.tables["system__related"] = catalog.Listed(
        columns={
            "id": ("int", False),
            "source_id": ("int", False),
            "system_id": ("int", True),
            "information_id": ("int", True),
            "position": ("int", False),
        },
        references={"source_id": "system", "system_id": "system", "information_id": "information"},
    )
    found = {a.column: a for a in dimension("dim_system", listing).attributes}
    assert (found["companion_products"].kind, found["companion_products"].source) == (
        "references",
        "system__companion_products",
    )
    assert (found["related"].kind, found["related"].source) == ("references", "system__related")
    related = next(c for c in table("dim_system", listing).columns if c.name == "related")
    assert related.sql_type == "nvarchar(max)"


def lists(name: str) -> list[str]:
    return [a.source for a in dimension(name).attributes if a.kind == "references"]


def test_a_link_table_of_another_types_table_is_not_this_ones() -> None:
    assert lists("dim_system") == ["system__companion_products"]
    assert lists("dim_service") == [
        "service__exhibits",
        "service__policies",
        "service__supports",
    ]


def test_a_table_named_like_a_link_whose_source_is_another_table_is_not_a_list() -> None:
    listing = cm()
    listing.tables["system__notes"] = catalog.Listed(
        columns={"source_id": ("int", False), "target_id": ("int", False)},
        references={"source_id": "information", "target_id": "information"},
    )
    assert "notes" not in columns("dim_system", listing)


def test_an_attribute_whose_column_the_dimension_already_uses_has_none() -> None:
    listing = cm()
    held = listing.tables["system"].columns
    held |= {"natural_key": ("nvarchar(255)", True), "row_status": ("nvarchar(255)", True)}
    held |= {"is_current": ("bit", True), "effective_from": ("date", True)}
    held |= {"effective_to": ("date", True)}
    taken = {"natural_key", "row_status", "is_current", "effective_from", "effective_to"}
    assert not taken & set(columns("dim_system", listing))


def typed(found: plan.Table) -> list[tuple[str, str, bool]]:
    return [(c.name, c.sql_type, c.nullable) for c in found.columns]


def test_a_dimension_has_its_key_its_name_its_attributes_and_its_history() -> None:
    site = table("dim_site")
    columns = typed(site)
    assert columns[:3] == [
        ("dim_site_key", "int IDENTITY(1,1)", False),
        ("natural_key", "nvarchar(255)", False),
        ("name", "nvarchar(255)", False),
    ]
    assert columns[-4:] == [
        ("effective_from", "datetime2", False),
        ("effective_to", "datetime2", True),
        ("is_current", "bit", False),
        ("row_status", "nvarchar(16)", False),
    ]
    assert all(nullable for _, _, nullable in columns[3:-4])
    assert site.primary_key == ("pk_dim_site", ("dim_site_key",))


def test_a_dimension_has_its_current_index_its_history_index_and_its_status_check() -> None:
    site = table("dim_site")
    assert site.indexes == (
        plan.Index("ux_dim_site__current", ("natural_key",), True, "[is_current] = 1"),
        plan.Index("ix_dim_site__natural_key", ("natural_key", "effective_from"), False),
    )
    assert site.checks == (
        ("ck_dim_site__row_status", "[row_status] IN ('current', 'retired', 'unknown')"),
    )


def test_a_dimensions_description_is_its_cm_tables_then_the_loader_that_writes_it() -> None:
    assert table("dim_site").description == (
        "The actual_location table. Written by cm warehouse dimensions."
    )
    listing = cm()
    listing.tables["actual_location"].description = None
    assert table("dim_site", listing).description == "Written by cm warehouse dimensions."


def described(listing: catalog.Listing, name: str) -> str:
    return next(c.description for c in table("dim_system", listing).columns if c.name == name)


def test_an_attributes_description_is_its_cm_columns_or_else_its_name_in_words() -> None:
    listing = cm()
    assert described(listing, "developed_by") == "The developed_by_id column of system."
    assert described(listing, "companion_products") == "The system__companion_products table."
    del listing.tables["system"].column_descriptions["product_type"]
    assert described(listing, "product_type") == "product type"


def test_a_dimensions_key_natural_key_and_name_are_described() -> None:
    site = {c.name: c.description for c in table("dim_site").columns}
    assert site["dim_site_key"] == "The row's key. -1 is the unknown row"
    assert site["natural_key"] == (
        "The Name in lower case with outer spaces taken off, which a fact joins by"
    )
    assert site["name"] == "The Name as the record spells it"


def test_the_transition_fact_has_its_columns_and_its_identity() -> None:
    transitions = table("fact_work_item_transition")
    assert transitions.kind == "fact"
    assert typed(transitions)[:8] == [
        ("fact_work_item_transition_key", "int IDENTITY(1,1)", False),
        ("work_item_number", "int", False),
        ("revision", "int", False),
        ("work_item_type", "nvarchar(128)", True),
        ("from_state", "nvarchar(128)", True),
        ("to_state", "nvarchar(128)", True),
        ("changed_at", "datetime2", True),
        ("changed_by", "nvarchar(255)", True),
    ]
    assert transitions.primary_key == (
        "pk_fact_work_item_transition",
        ("fact_work_item_transition_key",),
    )
    assert transitions.indexes == (
        plan.Index(
            "ux_fact_work_item_transition__network_workspace_identity",
            ("network", "workspace", "work_item_number", "revision"),
            True,
        ),
    )


def test_the_install_fact_has_its_columns_a_key_per_dimension_and_its_identity() -> None:
    installs = table("fact_install")
    assert typed(installs)[:13] == [
        ("fact_install_key", "int IDENTITY(1,1)", False),
        ("install_number", "int", False),
        ("dim_site_key", "int", False),
        ("dim_site_system_key", "int", False),
        ("dim_product_version_key", "int", False),
        ("site", "nvarchar(255)", True),
        ("site_system", "nvarchar(255)", True),
        ("release", "nvarchar(255)", True),
        ("updates", "nvarchar(max)", True),
        ("media", "nvarchar(255)", True),
        ("installed_on", "date", True),
        ("installed_by", "nvarchar(255)", True),
        ("case_name", "nvarchar(255)", True),
    ]
    assert installs.indexes == (
        plan.Index(
            "ux_fact_install__network_workspace_identity",
            ("network", "workspace", "install_number"),
            True,
        ),
        plan.Index("ix_fact_install__dim_site", ("dim_site_key",), False),
        plan.Index("ix_fact_install__dim_site_system", ("dim_site_system_key",), False),
        plan.Index("ix_fact_install__dim_product_version", ("dim_product_version_key",), False),
    )
    assert installs.keys == (
        plan.Key("fk_fact_install__dim_site", "dim_site_key", "dim_site", "dim_site_key"),
        plan.Key(
            "fk_fact_install__dim_site_system",
            "dim_site_system_key",
            "dim_site_system",
            "dim_site_system_key",
        ),
        plan.Key(
            "fk_fact_install__dim_product_version",
            "dim_product_version_key",
            "dim_product_version",
            "dim_product_version_key",
        ),
    )


NETWORK = "The network whose record export the row came from, as its manifest names it"
WORKSPACE_COLUMN = "The workspace whose record export the row came from, as its manifest names it"


def test_each_fact_ends_with_where_its_rows_came_from_its_network_and_its_workspace() -> None:
    for name in ("fact_work_item_transition", "fact_work_item_revision", "fact_install"):
        assert typed(table(name))[-4:] == [
            ("evidence_origin", "nvarchar(16)", False),
            ("observed_in_run", "nvarchar(255)", True),
            ("network", "nvarchar(16)", True),
            ("workspace", "nvarchar(64)", True),
        ]
        assert table(name).columns[-2].description == NETWORK
        assert table(name).columns[-1].description == WORKSPACE_COLUMN


def test_load_control_has_a_row_per_loader_and_names_both_loads() -> None:
    control = table("load_control")
    assert typed(control) == [
        ("load_control_key", "int IDENTITY(1,1)", False),
        ("loader", "nvarchar(64)", False),
        ("network", "nvarchar(16)", True),
        ("workspace", "nvarchar(64)", True),
        ("last_run", "datetime2", True),
        ("watermark", "nvarchar(255)", True),
        ("message", "nvarchar(max)", True),
    ]
    assert control.indexes == (
        plan.Index(
            "ux_load_control__loader_network_workspace", ("loader", "network", "workspace"), True
        ),
    )
    assert control.columns[2].description == "The network the loader ran on"
    assert control.description == (
        "One row per loader, with its last run. "
        "Written by cm warehouse dimensions and cm warehouse facts."
    )


def test_each_tables_description_names_only_cm_warehouse_verbs_the_kit_has(
    capsys: pytest.CaptureFixture[str],
) -> None:
    import re

    from cmkit import cli

    cli.main([])
    verbs = set(re.findall(r"^  cm warehouse ([a-z]+)", capsys.readouterr().out, re.MULTILINE))
    tables = plan.plan(cm(), "wh").tables
    assert [t.name for t in tables if "Written by " not in t.description] == []
    written = {
        t.name: set(re.findall(r"cm warehouse ([a-z]+)", t.description.split("Written by ", 1)[1]))
        for t in tables
    }
    assert verbs == {"tables", "dimensions", "facts", "control", "settings"}
    assert {name: named <= verbs and bool(named) for name, named in written.items()} == {
        name: True for name in written
    }


def test_a_list_columns_targets_are_the_link_tables_keyed_columns_but_source_id() -> None:
    listing = cm()
    listing.tables["system__related"] = catalog.Listed(
        columns={
            "id": ("int", False),
            "source_id": ("int", False),
            "information_id": ("int", True),
        },
        references={"source_id": "system", "information_id": "information"},
    )
    found = {a.column: a for a in dimension("dim_system", listing).attributes}
    assert found["related"].targets == (("information_id", "information"),)


def test_each_facts_description_says_what_a_row_is_and_where_its_rows_came_from() -> None:
    described = {
        name: (table(name).description, {c.name: c.description for c in table(name).columns})
        for name in ("fact_work_item_transition", "fact_install")
    }
    origin = {
        "evidence_origin": "observed: a record of this workspace, from the kit",
        "observed_in_run": "The record export the row came from, by its workspace and time",
    }
    assert {name: (text, {c: d[c] for c in origin}) for name, (text, d) in described.items()} == {
        "fact_work_item_transition": (
            "One row per state change of a work item, from the record export. "
            "Written by cm warehouse facts.",
            origin,
        ),
        "fact_install": (
            "One row per install at a site system, as an install report states it. "
            "Written by cm warehouse facts.",
            origin,
        ),
    }


VALUE_COLUMNS = [
    ("iteration_path", "nvarchar(512)", True),
    ("area_path", "nvarchar(512)", True),
    ("story_points", "decimal(9,2)", True),
    ("severity", "nvarchar(64)", True),
    ("state_category", "nvarchar(32)", True),
    ("title", "nvarchar(512)", True),
    ("planned_increment", "nvarchar(128)", True),
    ("change_type", "nvarchar(128)", True),
    ("cause", "nvarchar(128)", True),
    ("board_priority", "nvarchar(64)", True),
    ("found_in_release", "nvarchar(255)", True),
    ("duplicate_of", "int", True),
]


def test_the_revision_fact_has_a_row_per_revision_with_the_values_the_metrics_count() -> None:
    revisions = table("fact_work_item_revision")
    assert revisions.kind == "fact"
    assert typed(revisions)[:-4] == [
        ("fact_work_item_revision_key", "int IDENTITY(1,1)", False),
        ("work_item_number", "int", False),
        ("revision", "int", False),
        ("changed_at", "datetime2", True),
        ("work_item_type", "nvarchar(128)", True),
        ("state", "nvarchar(128)", True),
        ("parent_number", "int", True),
        *VALUE_COLUMNS,
    ]
    assert revisions.indexes[0].columns == ("network", "workspace", "work_item_number", "revision")
    assert revisions.description == (
        "One row per revision of a work item, from the record export. "
        "Written by cm warehouse facts."
    )


def test_the_transition_fact_names_the_work_items_parent_after_who_moved_it() -> None:
    columns = typed(table("fact_work_item_transition"))
    moved_by = [name for name, _, _ in columns].index("changed_by")
    assert columns[moved_by + 1 :] == [
        ("parent_number", "int", True),
        *VALUE_COLUMNS,
        ("evidence_origin", "nvarchar(16)", False),
        ("observed_in_run", "nvarchar(255)", True),
        ("network", "nvarchar(16)", True),
        ("workspace", "nvarchar(64)", True),
    ]
    assert (
        column("fact_work_item_transition", "parent_number").description
        == "The work item's parent at this revision. NULL for a work item with none"
    )


def test_each_fact_and_load_control_name_the_index_they_replace_and_no_other_table_one() -> None:
    replaced = {t.name: t.replaces for t in plan.plan(cm(), "wh").tables if t.replaces}
    assert replaced == {
        "fact_work_item_transition": (
            "ux_fact_work_item_transition__identity",
            "ux_fact_work_item_transition__network_identity",
        ),
        "fact_work_item_revision": (
            "ux_fact_work_item_revision__identity",
            "ux_fact_work_item_revision__network_identity",
        ),
        "fact_install": ("ux_fact_install__identity", "ux_fact_install__network_identity"),
        "fact_work_item_release": (
            "ux_fact_work_item_release__identity",
            "ux_fact_work_item_release__network_identity",
        ),
        "fact_pi_objective": (
            "ux_fact_pi_objective__identity",
            "ux_fact_pi_objective__network_identity",
        ),
        "fact_atc_measure": (
            "ux_fact_atc_measure__identity",
            "ux_fact_atc_measure__network_identity",
        ),
        "fact_pull_request": (
            "ux_fact_pull_request__identity",
            "ux_fact_pull_request__network_identity",
        ),
        "fact_atc_run": ("ux_fact_atc_run__identity", "ux_fact_atc_run__network_identity"),
        "fact_release": ("ux_fact_release__identity", "ux_fact_release__network_identity"),
        "fact_submission": (
            "ux_fact_submission__identity",
            "ux_fact_submission__network_identity",
        ),
        "fact_release_scan": (
            "ux_fact_release_scan__identity",
            "ux_fact_release_scan__network_identity",
        ),
        "fact_design_finding": (
            "ux_fact_design_finding__identity",
            "ux_fact_design_finding__network_identity",
        ),
        "fact_design_reading": (
            "ux_fact_design_reading__identity",
            "ux_fact_design_reading__network_identity",
        ),
        "fact_site_expected": (
            "ux_fact_site_expected__identity",
            "ux_fact_site_expected__network_identity",
        ),
        "load_control": ("ux_load_control__loader", "ux_load_control__loader_network"),
    }


def test_the_key_columns_a_check_holds_are_one_reference_named_for_its_attribute() -> None:
    found = {a.column: a for a in dimension("dim_product_version").attributes}
    assert (found["of"].kind, found["of"].source, found["of"].targets) == (
        "reference",
        "of",
        (
            ("of_software_id", "software"),
            ("of_hardware_model_id", "hardware_model"),
            ("of_system_id", "system"),
        ),
    )
    assert not {"of_software", "of_hardware_model", "of_system"} & set(found)
    assert column("dim_product_version", "of").sql_type == "nvarchar(255)"


def test_a_reference_held_by_no_check_or_keyed_to_another_table_stays_its_own() -> None:
    listing = cm()
    listing.tables["version"].columns["of_record_id"] = ("int", True)
    listing.tables["version"].references["of_record_id"] = "software"
    found = {a.column: a for a in dimension("dim_product_version", listing).attributes}
    assert found["sponsor_version"].targets == (("sponsor_version_id", "version"),)
    assert found["of_record"].targets == (("of_record_id", "software"),)
    assert ("of_record_id", "software") not in found["of"].targets


def test_a_grouped_reference_sits_where_its_first_key_column_sits() -> None:
    assert columns("dim_product_version")[:3] == ["description", "of", "version_number"]


def test_a_check_holding_one_key_column_gives_a_reference_of_that_one_target() -> None:
    listing = cm()
    listing.tables["service"].columns["part_service_id"] = ("int", True)
    listing.tables["service"].references["part_service_id"] = "service"
    listing.tables["service"].checks.add("ck_service__part")
    found = {a.column: a for a in dimension("dim_service", listing).attributes}
    assert found["part"].targets == (("part_service_id", "service"),)
    assert "part_service" not in found


def test_a_grouped_reference_sits_at_its_first_key_column_with_a_column_between_its_keys() -> None:
    listing = cm()
    held = listing.tables["version"].columns
    order = list(held.items())
    at = [name for name, _ in order].index("of_hardware_model_id")
    listing.tables["version"].columns = dict(
        [*order[:at], ("between", ("nvarchar(max)", True)), *order[at:]]
    )
    found = columns("dim_product_version", listing)
    assert found[:4] == ["description", "of", "between", "version_number"]


def test_the_iterations_and_area_paths_are_dimensions_from_the_record_export() -> None:
    found = plan.plan(cm(), "wh")
    assert [(d.table, d.source) for d in found.from_export] == [
        ("dim_iteration", "iteration"),
        ("dim_area_path", "work_item"),
    ]
    iteration = table("dim_iteration")
    assert iteration.kind == "dimension"
    assert typed(iteration)[1:5] == [
        ("natural_key", "nvarchar(512)", False),
        ("name", "nvarchar(512)", False),
        ("start", "date", True),
        ("finish", "date", True),
    ]
    assert iteration.description == (
        "An iteration of the project, with its first and last day, from the record export. "
        "Written by cm warehouse facts."
    )
    assert table("dim_area_path").description == (
        "An area path the work items name, which names a team, from the record export. "
        "Written by cm warehouse facts."
    )
    assert "dim_iteration" not in [d.table for d in found.dimensions]


def test_the_release_fact_has_a_row_per_work_item_with_its_delivering_tag() -> None:
    releases = table("fact_work_item_release")
    assert typed(releases)[:-4] == [
        ("fact_work_item_release_key", "int IDENTITY(1,1)", False),
        ("work_item_number", "int", False),
        ("tag", "nvarchar(255)", True),
        ("repository", "nvarchar(255)", True),
        ("tagged_at", "datetime2", True),
    ]
    assert releases.indexes[0].columns == ("network", "workspace", "work_item_number")


def test_the_objective_fact_has_a_row_per_objective_and_load() -> None:
    objectives = table("fact_pi_objective")
    assert typed(objectives)[:-4] == [
        ("fact_pi_objective_key", "int IDENTITY(1,1)", False),
        ("increment", "nvarchar(128)", False),
        ("area_path", "nvarchar(255)", False),
        ("objective", "nvarchar(300)", False),
        ("committed", "bit", False),
        ("planned", "int", False),
        ("achieved", "int", True),
        ("loaded_at", "datetime2", False),
    ]
    assert objectives.indexes[0].columns == (
        "network",
        "workspace",
        "increment",
        "area_path",
        "objective",
        "loaded_at",
    )


def test_the_iteration_dimension_has_its_increment() -> None:
    assert ("increment", "nvarchar(255)", True) in typed(table("dim_iteration"))


def test_the_atc_measure_fact_has_a_row_per_run_and_measure() -> None:
    measures = table("fact_atc_measure")
    assert typed(measures)[:-4] == [
        ("fact_atc_measure_key", "int IDENTITY(1,1)", False),
        ("project", "nvarchar(255)", True),
        ("repository", "nvarchar(255)", False),
        ("build_id", "nvarchar(64)", False),
        ("job_attempt", "int", False),
        ("branch", "nvarchar(255)", True),
        ("commit_hash", "nvarchar(64)", True),
        ("kind", "nvarchar(64)", False),
        ("part", "nvarchar(128)", False),
        ("measure", "nvarchar(200)", False),
        ("value", "float", True),
    ]


def test_the_pull_request_fact_keeps_its_review_result_and_no_name() -> None:
    assert typed(table("fact_pull_request"))[:-4] == [
        ("fact_pull_request_key", "int IDENTITY(1,1)", False),
        ("repository", "nvarchar(255)", False),
        ("pull_request_number", "int", False),
        ("target_branch", "nvarchar(255)", True),
        ("status", "nvarchar(32)", True),
        ("opened_at", "datetime2", True),
        ("completed_at", "datetime2", True),
        ("review", "nvarchar(32)", True),
        ("approvals", "int", True),
        ("rejections", "int", True),
        ("policy_bypassed", "bit", True),
    ]


def test_the_atc_run_fact_has_a_row_per_run() -> None:
    assert typed(table("fact_atc_run"))[:-4] == [
        ("fact_atc_run_key", "int IDENTITY(1,1)", False),
        ("project", "nvarchar(255)", True),
        ("repository", "nvarchar(255)", False),
        ("build_id", "nvarchar(64)", False),
        ("job_attempt", "int", False),
        ("branch", "nvarchar(255)", True),
        ("commit_hash", "nvarchar(64)", True),
        ("job_status", "nvarchar(64)", True),
        ("stored_at", "datetime2", True),
    ]


def test_the_release_fact_has_a_row_per_tag_and_no_name() -> None:
    assert typed(table("fact_release"))[:-4] == [
        ("fact_release_key", "int IDENTITY(1,1)", False),
        ("tag", "nvarchar(255)", False),
        ("repository", "nvarchar(255)", True),
        ("commit_hash", "nvarchar(64)", True),
        ("tagged_at", "datetime2", True),
    ]


def test_the_submission_fact_has_a_row_per_submission_and_its_decision() -> None:
    assert typed(table("fact_submission"))[:-4] == [
        ("fact_submission_key", "int IDENTITY(1,1)", False),
        ("contract", "nvarchar(128)", False),
        ("delivery_order", "nvarchar(128)", False),
        ("deliverable", "nvarchar(64)", False),
        ("document", "nvarchar(255)", True),
        ("revision", "nvarchar(32)", True),
        ("due", "date", False),
        ("submitted", "date", True),
        ("decision", "nvarchar(64)", True),
        ("decided", "date", True),
    ]


def test_the_release_quality_facts_have_their_columns() -> None:
    assert typed(table("fact_release_scan"))[1:-4] == [
        ("tag", "nvarchar(255)", False),
        ("tool", "nvarchar(128)", False),
        ("category", "nvarchar(64)", False),
        ("findings", "int", True),
        ("scanned_on", "date", True),
        ("source", "nvarchar(32)", True),
    ]
    assert typed(table("fact_design_finding"))[1:-4] == [
        ("tag", "nvarchar(255)", False),
        ("database", "nvarchar(128)", True),
        ("source", "nvarchar(64)", True),
        ("finding", "nvarchar(400)", False),
        ("change", "nvarchar(255)", True),
        ("found_at", "datetime2", True),
    ]
    assert typed(table("fact_design_reading"))[1:-4] == [
        ("release", "nvarchar(255)", False),
        ("database", "nvarchar(128)", False),
        ("side", "nvarchar(32)", False),
        ("objects", "int", True),
        ("read_at", "datetime2", True),
    ]
    assert typed(table("fact_site_expected"))[1:-4] == [
        ("site", "nvarchar(255)", False),
        ("system", "nvarchar(255)", False),
        ("release", "nvarchar(255)", True),
        ("updates", "nvarchar(512)", True),
    ]
