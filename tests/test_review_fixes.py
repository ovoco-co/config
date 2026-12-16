"""Defects the December 2026 review found, each with the test that shows it fixed.

See docs/architecture/review-2026-12.md for each finding.
"""

from decimal import Decimal

import pytest
from kitcore.pin import version_key

from cmkit.warehouse import facts, history, plan

pytest.importorskip("cmdbkit")
from cmdbkit.tables import removed  # noqa: E402


def test_area_paths_differing_in_case_are_one_record_under_the_latest_spelling() -> None:
    found = facts.area_records(
        [{"area_path": "Proj\\team"}, {"area_path": "Proj\\Other"}, {"area_path": "Proj\\Team"}]
    )
    assert found == [{"Name": "Proj\\Other"}, {"Name": "Proj\\Team"}]


def test_a_dimension_opens_one_row_for_one_natural_key() -> None:
    dimension = plan.Dimension("dim_area_path", "work_item")
    changes = history.changes(dimension, [{"Name": "P\\team"}, {"Name": "P\\Team"}], {})
    assert [row["name"] for row in changes.opened] == ["P\\Team"]


def test_drops_keeps_a_removed_table_the_plan_has_again() -> None:
    found = removed.drops(
        removed.Removed(tables=frozenset({"server"})),
        "cm",
        {"server": {"id"}},
        {"server": 5},
        {},
        cutover=False,
        planned={"server": {"id"}},
    )
    assert found.statements == []
    assert found.tables == set()


def test_drops_still_drops_a_removed_table_the_plan_lacks() -> None:
    found = removed.drops(
        removed.Removed(tables=frozenset({"server"})),
        "cm",
        {"server": {"id"}},
        {"server": 0},
        {},
        cutover=False,
        planned={},
    )
    assert found.tables == {"server"}


@pytest.mark.parametrize(
    "earlier, later",
    [
        ("0.26.0rc2", "0.26.0rc10"),
        ("0.26.0.dev1", "0.26.0a1"),
        ("0.26.0a1", "0.26.0b1"),
        ("0.26.0b1", "0.26.0rc1"),
        ("0.26.0rc1", "0.26.0"),
        ("0.26.0", "0.26.0+local.1"),
        ("0.26.0+local.1", "0.26.0.post1"),
        ("0.26.0.post2", "0.26.0.post10"),
        ("0.26.0.post10", "0.26.1"),
    ],
)
def test_versions_sort_in_pep_440_order(earlier: str, later: str) -> None:
    assert version_key(earlier) < version_key(later)


def test_trailing_zeros_make_no_other_version() -> None:
    assert version_key("0.13") == version_key("0.13.0")


@pytest.mark.parametrize(
    "stated, held",
    [(1.3, Decimal("1.30")), (1.333, Decimal("1.33")), (1.325, Decimal("1.33")), (2, Decimal("2"))],
)
def test_a_number_equals_the_decimal_sql_server_stored_for_it(stated: float, held: Decimal) -> None:
    assert history.same(stated, held)


def test_a_changed_number_is_still_a_change() -> None:
    assert not history.same(1.4, Decimal("1.30"))
