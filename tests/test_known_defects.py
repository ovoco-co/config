"""Defects the December 2026 review confirmed, each pinned as a strict expected failure.

When a fix lands, its test starts to pass, strict xfail turns that into a failure, and the fix
removes the marker. See docs/architecture/review-2026-12.md.
"""

from decimal import Decimal

import pytest
from kitcore.pin import version_key

from cmkit.warehouse import facts, history

pytest.importorskip("cmdbkit")
from cmdbkit.tables import removed  # noqa: E402

KNOWN = pytest.mark.xfail(strict=True, reason="known defect; see review-2026-12.md")


@KNOWN
def test_area_paths_differing_in_case_are_one_record() -> None:
    found = facts.area_records([{"area_path": "Proj\\team"}, {"area_path": "Proj\\Team"}])
    assert len(found) == 1


@KNOWN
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


@KNOWN
def test_release_candidates_sort_by_number() -> None:
    assert version_key("0.26.0rc10") > version_key("0.26.0rc2")


@KNOWN
def test_a_stored_decimal_equals_the_exported_float() -> None:
    assert history.same(1.3, Decimal("1.30"))
