import sqlite3
from pathlib import Path

from cmkit import settings as settings_module
from cmkit.change import approval, listing

NEW = ("New", "Edo", "T1")
APPROVED = ("Approved", "Kel", "T2")
ACTIVE = ("Active", "Dev", "T3")


def test_a_change_never_moved_into_the_approved_state_has_no_approval() -> None:
    assert approval.stands([NEW, ACTIVE], "Approved", []) is None
    assert approval.stands([], "Approved", []) is None


def test_a_change_in_the_approved_state_is_approved_by_the_person_who_moved_it() -> None:
    assert approval.stands([NEW, APPROVED], "Approved", []) == ("Kel", "T2")


def test_an_approval_stands_when_the_change_moves_on_to_a_later_state() -> None:
    closed = ("Closed", "Dev", "T4")
    assert approval.stands([NEW, APPROVED, ACTIVE, closed], "Approved", []) == ("Kel", "T2")


def test_an_approval_stands_for_a_change_that_was_active_before_it() -> None:
    assert approval.stands([NEW, ACTIVE, APPROVED, ("Active", "Dev", "T5")], "Approved", []) == (
        "Kel",
        "T2",
    )


def test_a_change_sent_back_to_the_state_it_started_in_is_no_longer_approved() -> None:
    assert approval.stands([NEW, APPROVED, ("New", "Kel", "T4")], "Approved", []) is None


def test_a_change_moved_to_a_withdrawn_state_is_no_longer_approved() -> None:
    removed = ("removed", "Kel", "T4")
    assert approval.stands([NEW, APPROVED, removed], "Approved", ["Removed"]) is None


def test_a_change_approved_again_after_being_sent_back_has_the_later_approval() -> None:
    again = ("Approved", "Jem", "T5")
    history = [NEW, APPROVED, ("New", "Kel", "T4"), again, ACTIVE]
    assert approval.stands(history, "Approved", []) == ("Jem", "T5")


def test_an_approval_by_a_person_off_the_approvers_line_does_not_count() -> None:
    assert approval.allowed("Kel", ["kel ", "Jem"]) and not approval.allowed("Dev", ["Kel"])
    assert approval.allowed("Anyone", [])


def _db(rows: list[tuple[int, int, str, str, str]]) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.execute("create table work_item_state (work_item_id, rev, state, changed_by, changed_at)")
    db.executemany("insert into work_item_state values (?,?,?,?,?)", rows)
    return db


def test_standing_reads_each_work_items_history_in_revision_order() -> None:
    db = _db(
        [
            (7, 3, "Active", "Dev", "T3"),
            (7, 1, "New", "Edo", "T1"),
            (7, 2, "Approved", "Kel", "T2"),
            (8, 1, "New", "Edo", "T1"),
        ]
    )
    assert approval.standing(db, "Approved", ["Removed"]) == {7: ("Kel", "T2")}


def test_the_branch_list_leaves_out_an_approval_by_a_person_who_may_not_approve(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "D"\nnetwork = "n"\n[work_tracking]\napprovers = ["Jem"]\n'
    )
    s = settings_module.load(tmp_path)
    db = _db([(7, 1, "New", "Edo", "T1"), (7, 2, "Approved", "Kel", "T2")])
    assert listing.approved(db, s) == {}
    db = _db([(7, 1, "New", "Edo", "T1"), (7, 2, "Approved", "jem", "T2")])
    assert listing.approved(db, s) == {7: ("jem", "T2")}
