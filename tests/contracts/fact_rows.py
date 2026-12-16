"""What every FactRows adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.fact_rows import FactRows


def none_is_held_at_first(facts: FactRows) -> None:
    assert facts.rows("account") == [] and facts.rows("install") == []


def rows_are_kept_once_by_key_and_read_as_kept(facts: FactRows) -> None:
    rows = [
        {"unique_name": "corp\\b", "display_name": "B"},
        {"unique_name": "corp\\a", "display_name": "A"},
        {"unique_name": "corp\\b", "display_name": "Twice"},
    ]
    assert facts.add("account", rows) == 2
    assert facts.add("account", [{"unique_name": "corp\\a", "display_name": "Again"}]) == 0
    assert [r["display_name"] for r in facts.rows("account")] == ["B", "A"]


def a_numbered_type_numbers_its_rows(facts: FactRows) -> None:
    facts.add("gate_run", [{"repository": "App", "status": "pass"}])
    facts.add("gate_run", [{"repository": "App", "status": "fail"}])
    assert [(r["id"], r["status"]) for r in facts.rows("gate_run")] == [(1, "pass"), (2, "fail")]


def replacing_and_updating_by_a_filter(facts: FactRows) -> None:
    facts.add("group_member", [{"group_name": "Leads", "unique_name": "corp\\a"}])
    facts.add("group_member", [{"group_name": "Devs", "unique_name": "corp\\b"}])
    facts.replace(
        "group_member", [{"group_name": "Leads", "unique_name": "corp\\c"}], {"group_name": "Leads"}
    )
    assert [r["unique_name"] for r in facts.rows("group_member", {"group_name": "Leads"})] == [
        "corp\\c"
    ]
    assert facts.rows("group_member", {"group_name": "Devs"})[0]["unique_name"] == "corp\\b"
    assert facts.update("account", {"unique_name": "nobody"}, {"display_name": "X"}) == 0
    facts.add("account", [{"unique_name": "corp\\a", "display_name": "A"}])
    assert facts.update("account", {"unique_name": "corp\\a"}, {"display_name": "Ann"}) == 1
    assert facts.rows("account")[0]["display_name"] == "Ann"


ALL = [
    none_is_held_at_first,
    rows_are_kept_once_by_key_and_read_as_kept,
    a_numbered_type_numbers_its_rows,
    replacing_and_updating_by_a_filter,
]
