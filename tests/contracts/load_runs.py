"""What every LoadRuns adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.load_runs import LoadRuns


def none_is_held_at_first(runs: LoadRuns) -> None:
    assert runs.latest("work-items") is None and runs.counts("work-items") is None


def the_latest_run_of_a_loader_is_found(runs: LoadRuns) -> None:
    runs.record("work-items", "2026-12-01T10:00:00Z", "2026-12-01T10:05:00Z", {"read": 1})
    runs.record("work-items", "2026-12-02T10:00:00Z", "2026-12-02T10:05:00Z", {"read": 2})
    runs.record("code", "2026-12-03T10:00:00Z", "2026-12-03T10:05:00Z", {})
    assert runs.latest("work-items") == "2026-12-02T10:05:00Z"
    assert runs.counts("work-items") == {"read": 2}
    assert runs.latest("tags") is None


ALL = [none_is_held_at_first, the_latest_run_of_a_loader_is_found]
