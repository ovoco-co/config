from datetime import date
from pathlib import Path
from typing import Any

import pytest

from cmdbkit import model
from cmdbkit.records import changes, files, rows

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Part": {
        "status": {"type": 1, "referenceType": "Status", "required": True},
        "fielded": {"type": 0, "defaultTypeId": 4},
        "count": {"type": 0, "defaultTypeId": 1},
        "owner": {"type": 1, "referenceType": "Team"},
        "places": {"type": 1, "referenceType": ["Status", "Site"], "max": -1},
    },
    "Team": {"lead": {"type": 1, "referenceType": "Person"}},
    "Person": {"team": {"type": 1, "referenceType": "Team", "required": True}},
    "Status": {},
    "Site": {},
}
MODEL = model.Model(Path("."), [{"name": n} for n in ATTRIBUTES], ATTRIBUTES)
RECORDS: dict[str, list[dict[str, Any]]] = {
    "Part": [
        {
            "Name": "P1",
            "status": "Active",
            "fielded": "2026-10-14",
            "count": 3,
            "places": ["Site A", "Active"],
        }
    ],
    "Team": [{"Name": "CM", "lead": "Jo"}],
    "Person": [{"Name": "Jo", "team": "CM"}],
    "Status": [{"Name": "Active"}],
    "Site": [{"Name": "Site A"}],
}


def wanted() -> rows.Rows:
    return rows.wanted(MODEL, files.Found(RECORDS))


def test_each_type_comes_after_the_targets_of_its_required_references() -> None:
    assert rows.order(MODEL) == ["Team", "Person", "Status", "Part", "Site"]
    assert rows.early_of(MODEL, "Part") == {"status_id"}
    assert rows.early_of(MODEL, "Team") == set()


def test_a_record_s_row_has_its_values_by_column_and_its_references_by_name() -> None:
    assert wanted().rows["part"]["P1"] == {
        "status_id": "Active",
        "fielded": date(2026, 10, 14),
        "count": 3,
        "owner_id": None,
    }
    assert wanted().targets["part"] == {"status_id": "status", "owner_id": "team"}


def test_a_many_valued_reference_is_its_link_rows_in_order_with_each_target_s_table() -> None:
    assert wanted().links["part__places"] == {"P1": [("site", "Site A"), ("status", "Active")]}
    assert wanted().sources["part__places"] == "part"


def held_from(found: rows.Rows) -> rows.Rows:
    return rows.Rows(
        {t: {n: dict(r) for n, r in v.items()} for t, v in found.rows.items()},
        {t: {n: list(v) for n, v in s.items()} for t, s in found.links.items()},
        found.targets,
        found.sources,
    )


def test_against_an_empty_database_every_record_is_added_and_against_the_same_rows_none() -> None:
    empty = rows.Rows({t: {} for t in wanted().rows}, {t: {} for t in wanted().links})
    found = changes.changes(wanted(), empty)
    assert found.added == {
        "part": ["P1"],
        "team": ["CM"],
        "person": ["Jo"],
        "status": ["Active"],
        "site": ["Site A"],
    }
    assert found.links == {"part__places": ["P1"]}
    assert changes.changes(wanted(), held_from(wanted())).empty


def test_a_changed_value_is_a_change_of_that_column_alone() -> None:
    held = held_from(wanted())
    held.rows["part"]["P1"]["count"] = 2
    assert changes.changes(wanted(), held).changed == {"part": {"P1": {"count": 3}}}


def test_a_link_list_that_differs_is_replaced_whole_and_one_that_matches_is_left() -> None:
    held = held_from(wanted())
    held.links["part__places"]["P1"] = [("status", "Active"), ("site", "Site A")]
    assert changes.changes(wanted(), held).links == {"part__places": ["P1"]}
    held.links["part__places"]["P1"] = [("site", "Site A"), ("status", "Active")]
    assert changes.changes(wanted(), held).links == {}


def test_a_row_the_files_lack_is_named_and_not_changed() -> None:
    held = held_from(wanted())
    held.rows["status"]["Retired"] = {}
    found = changes.changes(wanted(), held)
    assert found.unrecorded == {"status": ["Retired"]}
    assert found.changed == {} and found.added == {}


def test_a_reference_in_the_identity_is_set_in_the_first_pass_and_orders_the_types() -> None:
    attributes: dict[str, dict[str, Any]] = {
        "Build": {
            "part": {"type": 1, "referenceType": "Part", "identity": 1},
            "number": {"type": 0, "identity": 2},
        },
        "Part": {},
    }
    found = model.Model(Path("."), [{"name": n} for n in attributes], attributes)
    assert rows.early_of(found, "Build") == {"part_id"}
    assert rows.order(found) == ["Part", "Build"]


def test_first_references_that_form_a_cycle_are_refused_naming_the_types() -> None:
    attributes: dict[str, dict[str, Any]] = {
        "Team": {"lead": {"type": 1, "referenceType": "Person", "required": True}},
        "Person": {"team": {"type": 1, "referenceType": "Team", "required": True}},
    }
    found = model.Model(Path("."), [{"name": n} for n in attributes], attributes)
    with pytest.raises(rows.Cycle, match="Team, Person"):
        rows.order(found)


def test_a_reference_to_one_of_several_types_fills_the_column_of_the_type_holding_it() -> None:
    attributes: dict[str, dict[str, Any]] = {
        "Copy": {"of": {"type": 1, "referenceType": ["Status", "Site"]}},
        "Status": {},
        "Site": {},
    }
    either = model.Model(Path("."), [{"name": n} for n in attributes], attributes)
    found = files.Found(
        {
            "Copy": [{"Name": "C1", "of": "Site A"}, {"Name": "C2", "of": "Status: Shared"}],
            "Status": [{"Name": "Shared"}],
            "Site": [{"Name": "Site A"}, {"Name": "Shared"}],
        }
    )
    wanted = rows.wanted(either, found)
    assert wanted.rows["copy"]["C1"] == {"of_status_id": None, "of_site_id": "Site A"}
    assert wanted.rows["copy"]["C2"] == {"of_status_id": "Shared", "of_site_id": None}
    assert wanted.targets["copy"] == {"of_status_id": "status", "of_site_id": "site"}
    assert rows.first_of(either, "Copy") == {}


def test_a_typed_value_in_a_list_links_the_record_of_its_type() -> None:
    found = files.Found(
        {
            "Part": [{"Name": "P1", "status": "Active", "places": ["Site: Shared"]}],
            "Status": [{"Name": "Active"}, {"Name": "Shared"}],
            "Site": [{"Name": "Shared"}],
        }
    )
    plain = model.Model(Path("."), [{"name": n} for n in ATTRIBUTES], ATTRIBUTES)
    assert rows.wanted(plain, found).links["part__places"] == {"P1": [("site", "Shared")]}


def test_a_required_reference_to_several_types_is_set_first_after_each_type_it_names() -> None:
    attributes: dict[str, dict[str, Any]] = {
        "Copy": {"of": {"type": 1, "referenceType": ["Status", "Site"], "required": True}},
        "Status": {},
        "Site": {},
    }
    either = model.Model(Path("."), [{"name": n} for n in attributes], attributes)
    assert rows.first_of(either, "Copy") == {"of": ["Status", "Site"]}
    assert rows.early_of(either, "Copy") == {"of_status_id", "of_site_id"}
    assert rows.order(either) == ["Status", "Site", "Copy"]
