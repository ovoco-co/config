"""What a CMDB load or amend changes, compared by Name, with renames found by identity."""

import pytest

pytest.importorskip("cmdbkit")
from cmdbkit.records import changes  # noqa: E402
from cmdbkit.records.rows import Rows  # noqa: E402

TABLE = "data_item_description"
IDENTITY = {TABLE: ("did_number", "revision")}


def _rows(**named: dict[str, object]) -> Rows:
    return Rows(rows={TABLE: dict(named)})


def _did(number: str, revision: str, title: str = "t") -> dict[str, object]:
    return {"did_number": number, "revision": revision, "title": title}


def test_a_record_of_a_held_identity_under_a_new_name_is_a_rename() -> None:
    found = changes.changes(
        _rows(**{"DID-1 rev B": _did("DI-1", "B")}),
        _rows(**{"DI-1 B": _did("DI-1", "B")}),
        IDENTITY,
    )
    assert found.renamed == {TABLE: {"DID-1 rev B": "DI-1 B"}}
    assert found.added == {} and found.unrecorded == {}


def test_a_rename_changes_the_values_that_differ() -> None:
    found = changes.changes(
        _rows(**{"New": _did("DI-1", "B", "later")}),
        _rows(**{"Old": _did("DI-1", "B", "earlier")}),
        IDENTITY,
    )
    assert found.changed == {TABLE: {"New": {"title": "later"}}}


def test_a_name_in_other_capitals_is_a_rename_without_an_identity() -> None:
    found = changes.changes(_rows(Web1=_did("DI-1", "A")), _rows(web1=_did("DI-2", "A")), {})
    assert found.renamed == {TABLE: {"Web1": "web1"}}


def test_an_identity_in_other_capitals_is_one_identity() -> None:
    found = changes.changes(_rows(New=_did("di-1", "b")), _rows(Old=_did("DI-1", "B")), IDENTITY)
    assert found.renamed == {TABLE: {"New": "Old"}}


def test_a_new_identity_is_an_add_and_a_removal() -> None:
    found = changes.changes(_rows(New=_did("DI-2", "A")), _rows(Old=_did("DI-1", "A")), IDENTITY)
    assert found.renamed == {}
    assert found.added == {TABLE: ["New"]}
    assert found.unrecorded == {TABLE: ["Old"]}


def test_an_identity_stated_in_part_renames_nothing() -> None:
    found = changes.changes(
        _rows(New={"did_number": "DI-1", "revision": None, "title": "t"}),
        _rows(Old={"did_number": "DI-1", "revision": None, "title": "t"}),
        IDENTITY,
    )
    assert found.renamed == {}
