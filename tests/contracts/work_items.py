"""What every WorkItems adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.work_items import (
    FieldValue,
    Iteration,
    Revision,
    StateChange,
    WorkItems,
)


def _rev(item: int, rev: int, state: str = "Active", **more: object) -> Revision:
    return Revision(
        item,
        rev,
        "Bug",
        f"Item {item}",
        state,
        changed="2026-12-01T10:00:00.123Z",
        **more,  # type: ignore[arg-type]
    )


def none_is_held_at_first(items: WorkItems) -> None:
    assert items.revisions() == [] and items.latest() == [] and items.states() == []
    assert items.fields() == [] and items.categories() == {} and items.iterations() == []


def revisions_are_kept_once_and_the_latest_found(items: WorkItems) -> None:
    items.add([_rev(7, 1, "New"), _rev(7, 2), _rev(3, 1)], [StateChange(7, 1, "New", "Dev")])
    items.add([_rev(7, 2, "Changed")], [StateChange(7, 1, "Other")])
    assert [(r.id, r.rev) for r in items.revisions()] == [(3, 1), (7, 1), (7, 2)]
    assert [(r.id, r.rev, r.state) for r in items.latest()] == [(3, 1, "Active"), (7, 2, "Active")]
    assert items.states() == [StateChange(7, 1, "New", "Dev")]
    assert items.latest()[1].changed == "2026-12-01T10:00:00.123Z"


def a_reload_fills_values_and_accounts(items: WorkItems) -> None:
    items.add([_rev(7, 1)], [StateChange(7, 1, "Active", "Dev")])
    filled = items.fill(
        [_rev(7, 1, area_path=r"App\Team", story_points=3.0), _rev(9, 1)],
        [StateChange(7, 1, "Active", "Dev", None, "corp/dev")],
    )
    assert filled == (1, 1)
    assert items.latest()[0].area_path == r"App\Team"
    assert items.states()[0].changed_account == "corp/dev"
    items.fill_iteration_paths({(7, 1): r"App\Sprint 1"})
    assert items.latest()[0].iteration_path == r"App\Sprint 1"


def named_fields_are_replaced_for_the_items_read(items: WorkItems) -> None:
    items.replace_fields(
        ["Svc"], {7, 8}, [FieldValue(7, "Svc", "Ledger", 2), FieldValue(8, "Svc", "Billing", 1)]
    )
    items.replace_fields(["Svc"], {7}, [FieldValue(7, "Svc", "Bank", 3)])
    assert [(f.work_item_id, f.value) for f in items.fields("Svc")] == [(7, "Bank"), (8, "Billing")]
    assert items.fields("Other") == []


def categories_and_iterations_are_kept(items: WorkItems) -> None:
    items.put_categories({("Bug", "Active"): "InProgress"})
    items.put_categories({("Bug", "Active"): "Proposed", ("Bug", "Done"): "Completed"})
    assert items.categories() == {("Bug", "Active"): "Proposed", ("Bug", "Done"): "Completed"}
    items.replace_iterations(
        "App", [Iteration("App"), Iteration(r"App\S1", "2026-12-01T00:00:00.000Z")]
    )
    items.replace_iterations("Other", [Iteration(r"Other\S1")])
    items.replace_iterations("App", [Iteration(r"App\S2")])
    assert [i.path for i in items.iterations()] == [r"App\S2", r"Other\S1"]


ALL = [
    none_is_held_at_first,
    revisions_are_kept_once_and_the_latest_found,
    a_reload_fills_values_and_accounts,
    named_fields_are_replaced_for_the_items_read,
    categories_and_iterations_are_kept,
]
