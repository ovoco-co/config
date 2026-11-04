from datetime import date, datetime

from cmkit.warehouse import history, plan


def test_a_name_as_a_fact_joins_it_is_in_lower_case_with_outer_spaces_taken_off() -> None:
    assert history.natural("  Site A ") == "site a"
    assert history.natural(None) == ""


PRODUCT = plan.Dimension(
    "dim_product",
    "product",
    (
        plan.Attribute("product_type", "text", "product_type"),
        plan.Attribute("companion_products", "references", "product__companion_products"),
    ),
)


def test_a_records_row_has_its_natural_key_its_name_its_attributes_and_a_list_joined() -> None:
    record = {
        "Name": " Planner",
        "product_type": "Application",
        "companion_products": ["Router", "Mail"],
    }
    assert history.row_of(PRODUCT, record) == {
        "natural_key": "planner",
        "name": " Planner",
        "product_type": "Application",
        "companion_products": "Router;Mail",
    }


def test_a_date_and_its_text_form_are_the_same_value_and_two_dates_are_not() -> None:
    assert history.same(date(2026, 1, 5), "2026-01-05")
    assert not history.same(date(2026, 1, 5), date(2026, 1, 6))
    assert history.same("Application", "Application")


SITE = plan.Dimension("dim_site", "deployment_site", (plan.Attribute("code", "text", "code"),))
HELD = {"site a": {"dim_site_key": 4, "natural_key": "site a", "name": "Site A", "code": "SA"}}


def test_a_record_equal_to_its_current_row_is_counted_unchanged() -> None:
    found = history.changes(SITE, [{"Name": "Site A", "code": "SA"}], HELD)
    assert (found.opened, found.closed, found.retired, found.unchanged) == ([], [], [], 1)


def test_a_record_with_no_current_row_is_opened() -> None:
    found = history.changes(SITE, [{"Name": "Site B", "code": "SB"}], {})
    assert found.opened == [{"natural_key": "site b", "name": "Site B", "code": "SB"}]
    assert (found.closed, found.unchanged) == ([], 0)


def test_a_record_that_differs_in_one_column_closes_its_current_row_and_is_opened() -> None:
    found = history.changes(SITE, [{"Name": "Site A", "code": "SA-2"}], HELD)
    assert found.closed == [4]
    assert found.opened == [{"natural_key": "site a", "name": "Site A", "code": "SA-2"}]


def test_a_current_row_whose_record_is_gone_is_retired() -> None:
    found = history.changes(SITE, [], HELD)
    assert (found.retired, found.opened, found.closed) == ([4], [], [])


def test_no_records_and_no_current_rows_give_nothing_to_change() -> None:
    found = history.changes(SITE, [], {})
    assert (found.opened, found.closed, found.retired, found.unchanged) == ([], [], [], 0)


FIRST = history.Version(1, "site a", datetime(2026, 3, 1, 9), datetime(2026, 3, 10, 14))
SECOND = history.Version(2, "site a", datetime(2026, 3, 10, 14), None)
SITES = [SECOND, FIRST]


def test_a_fact_joins_the_row_in_effect_at_the_end_of_its_day() -> None:
    assert history.resolve(SITES, "Site A", date(2026, 3, 10)) == 2
    assert history.resolve(SITES, "Site A", date(2026, 3, 5)) == 1


def test_a_row_that_ends_exactly_at_the_days_end_is_not_in_effect_and_the_next_is() -> None:
    end = datetime(2026, 3, 10, 23, 59, 59, 999999)
    ending = history.Version(1, "site a", datetime(2026, 3, 1), end)
    following = history.Version(2, "site a", end, None)
    assert history.resolve([ending, following], "Site A", date(2026, 3, 10)) == 2
    assert history.resolve([ending, following], "Site A", date(2026, 3, 9)) == 1


def test_a_fact_before_the_first_row_joins_the_first_row() -> None:
    assert history.resolve(SITES, "Site A", date(2026, 2, 1)) == 1


RETIRED = [
    history.Version(1, "site b", datetime(2026, 3, 1), datetime(2026, 3, 5)),
    history.Version(2, "site b", datetime(2026, 3, 5), datetime(2026, 3, 8)),
]


def test_a_fact_after_the_last_rows_retirement_joins_the_last_row() -> None:
    assert history.resolve(RETIRED, "Site B", date(2026, 4, 1)) == 2


def test_a_fact_with_no_day_joins_the_latest_row() -> None:
    assert history.resolve(SITES, "Site A", None) == 2
    assert history.resolve(RETIRED, "Site B", None) == 2


def test_a_blank_name_and_a_name_no_row_has_each_join_the_unknown_row() -> None:
    assert history.resolve(SITES, "  ", date(2026, 3, 5)) == -1
    assert history.resolve(SITES, "Site Z", date(2026, 3, 5)) == -1


def test_a_name_with_other_capitals_or_outer_spaces_joins_the_same_row() -> None:
    for name in ("Site A", " site a ", "SITE A"):
        assert history.resolve(SITES, name, date(2026, 3, 5)) == 1


DAYS_END = datetime(2026, 3, 10, 23, 59, 59, 999999)
THREE = [
    history.Version(1, "site c", datetime(2026, 3, 1), DAYS_END),
    history.Version(2, "site c", DAYS_END, datetime(2026, 3, 15)),
    history.Version(3, "site c", datetime(2026, 3, 15), datetime(2026, 3, 20)),
]


def test_a_row_that_begins_at_the_very_end_of_a_facts_day_is_in_effect_for_it() -> None:
    assert history.resolve(THREE, "Site C", date(2026, 3, 10)) == 2


def test_of_three_rows_a_fact_before_the_first_joins_it_and_one_after_the_last_joins_that() -> None:
    before, after = date(2026, 2, 1), date(2026, 4, 1)
    joined = (history.resolve(THREE, "Site C", before), history.resolve(THREE, "Site C", after))
    assert joined == (1, 3), "before the first row, then after the last"


TWO_HELD = {
    **HELD,
    "site b": {"dim_site_key": 5, "natural_key": "site b", "name": "Site B", "code": "SB"},
}


def test_two_records_each_equal_to_its_current_row_are_counted_as_two_unchanged() -> None:
    records = [{"Name": "Site A", "code": "SA"}, {"Name": "Site B", "code": "SB"}]
    found = history.changes(SITE, records, TWO_HELD)
    assert (found.opened, found.closed, found.retired, found.unchanged) == ([], [], [], 2)


def test_a_record_after_an_unchanged_one_is_still_compared_and_a_changed_one_opened() -> None:
    records = [{"Name": "Site A", "code": "SA"}, {"Name": "Site B", "code": "SB-2"}]
    found = history.changes(SITE, records, TWO_HELD)
    assert (found.opened, found.closed, found.retired, found.unchanged) == (
        [{"natural_key": "site b", "name": "Site B", "code": "SB-2"}],
        [5],
        [],
        1,
    )


def test_a_path_dimension_keeps_the_rows_of_projects_the_export_does_not_have() -> None:
    current = {
        "rehearsal-features\\iteration 1": {"natural_key": "rehearsal-features\\iteration 1"},
        "mission-planning\\iteration 1": {"natural_key": "mission-planning\\iteration 1"},
        "mission-planning": {"natural_key": "mission-planning"},
    }
    records = [{"Name": "Mission-Planning\\Iteration 2"}]
    assert sorted(history.of_projects(current, records)) == [
        "mission-planning",
        "mission-planning\\iteration 1",
    ]
    assert history.of_projects(current, []) == {}
