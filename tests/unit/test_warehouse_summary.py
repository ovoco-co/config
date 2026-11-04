from cmkit.warehouse import facts, history, summary

ROW = {"natural_key": "site b", "name": "Site B"}


def test_a_dimensions_line_gives_its_rows_opened_closed_retired_and_unchanged() -> None:
    counts = {"dim_site": summary.dimension_counts(history.Changes([ROW], [4], [5, 6], 3))}
    assert summary.dimension_lines(counts) == [
        "dim_site: 1 opened, 1 closed, 2 retired, 3 unchanged"
    ]


def test_a_dimension_loads_dry_run_names_each_row_it_would_open_close_and_retire() -> None:
    current = {
        "site a": {"dim_site_key": 4, "name": "Site A"},
        "site c": {"dim_site_key": 5, "name": "Site C"},
    }
    found = history.Changes([ROW], [4], [5], 0)
    assert summary.dry_run_rows("dim_site", "dim_site_key", found, current) == [
        "dim_site: open Site B",
        "dim_site: close Site A",
        "dim_site: retire Site C",
    ]


def test_the_dry_run_line_says_nothing_was_written() -> None:
    assert summary.DRY_RUN == "Dry run: nothing written"


def test_the_load_control_message_gives_each_tables_counts() -> None:
    counts = {"dim_site": {"opened": 2, "unchanged": 1}, "dim_product": {"opened": 0}}
    assert summary.control_message(counts) == (
        "dim_site opened 2, unchanged 1; dim_product opened 0"
    )


FACT_ROW = {"install_number": 1}


def test_a_facts_line_gives_its_rows_read_added_changed_and_unchanged() -> None:
    found = facts.Changes([FACT_ROW], [FACT_ROW], 3)
    counts = {"fact_install": summary.fact_counts(5, found)}
    assert summary.fact_lines(counts, [], []) == [
        "fact_install: 5 read, 1 added, 1 changed, 3 unchanged"
    ]


def test_each_name_no_row_has_and_each_blank_name_is_a_line_of_the_install_fact() -> None:
    unknown = ["dim_site_system has no System Two", "install 3 names no system"]
    assert summary.fact_lines({}, unknown, []) == [
        "fact_install: dim_site_system has no System Two",
        "fact_install: install 3 names no system",
    ]


def test_the_types_not_loaded_are_one_line_and_there_is_none_where_every_type_was() -> None:
    assert summary.fact_lines({}, [], ["commit", "tag"]) == ["Not loaded: commit, tag"]
    assert summary.fact_lines({}, [], []) == []


def test_a_facts_dry_run_names_each_row_it_would_add_and_change() -> None:
    found = facts.Changes([{"install_number": 2}], [{"install_number": 1}], 0)
    assert summary.fact_dry_run_rows("fact_install", found, ("install_number",)) == [
        "fact_install: add 2",
        "fact_install: change 1",
    ]


def test_the_facts_load_exits_1_where_a_name_joined_no_row_and_0_where_each_did() -> None:
    assert summary.code_of(["dim_site has no Site Z"]) == 1
    assert summary.code_of([]) == 0


def test_a_facts_dry_run_names_a_row_of_a_two_column_identity_by_both_values() -> None:
    found = facts.Changes([{"work_item_number": 7, "revision": 2}], [], 0)
    identity = ("work_item_number", "revision")
    assert summary.fact_dry_run_rows("fact_work_item_transition", found, identity) == [
        "fact_work_item_transition: add 7 2"
    ]
