"""What every Controls adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.controls import Control, Controls


def _day(day: str = "2026-12-01", by: str = "Lead") -> Control:
    return Control(
        "app",
        "develop",
        day,
        decided_by=by,
        reason="the rule starts",
        recorded_at="2026-12-15T21:04:05Z",
        plan="all teams",
        decided_account="corp/lead",
    )


def a_branch_with_none_has_none(controls: Controls) -> None:
    assert controls.get("app", "develop") is None


def a_recorded_day_reads_back_whole(controls: Controls) -> None:
    controls.put(_day())
    held = controls.get("app", "develop")
    assert held == _day()


def a_later_day_replaces_the_earlier(controls: Controls) -> None:
    controls.put(_day())
    controls.put(_day("2026-12-10", by="Other"))
    held = controls.get("APP", "develop")
    assert held is not None
    assert (held.controlled_from, held.decided_by) == ("2026-12-10", "Other")


def each_branch_keeps_its_own(controls: Controls) -> None:
    controls.put(_day())
    other = _day("2026-11-01")
    other.branch = "main"
    controls.put(other)
    develop = controls.get("app", "develop")
    main = controls.get("app", "main")
    assert develop is not None and develop.controlled_from == "2026-12-01"
    assert main is not None and main.controlled_from == "2026-11-01"


ALL = [
    a_branch_with_none_has_none,
    a_recorded_day_reads_back_whole,
    a_later_day_replaces_the_earlier,
    each_branch_keeps_its_own,
]
