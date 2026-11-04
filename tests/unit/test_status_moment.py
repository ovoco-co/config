from pathlib import Path

import pytest

from cmkit.record import store
from cmkit.status import moment
from tests.unit.status_store import loaded, set_moment


def test_the_moment_is_the_finish_of_the_latest_run_of_the_loader(tmp_path: Path) -> None:
    loaded(tmp_path)
    set_moment(tmp_path, "work-items", "2026-10-01T08:00:00Z")
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run)"
            " VALUES ('work-items', '2026-10-02T08:00:00Z', '2026-10-02T08:00:05Z', '{}', 0)"
        )
        assert moment.of(db, "work-items") == "2026-10-02T08:00:05Z"


def test_a_dry_run_is_not_a_moment(tmp_path: Path) -> None:
    loaded(tmp_path)
    set_moment(tmp_path, "work-items", "2026-10-01T08:00:00Z")
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run)"
            " VALUES ('work-items', '2026-10-03T08:00:00Z', '2026-10-03T08:00:05Z', '{}', 1)"
        )
        assert moment.of(db, "work-items") == "2026-10-01T08:00:00Z"


def test_no_run_of_the_loader_raises_naming_the_load_to_run(tmp_path: Path) -> None:
    loaded(tmp_path, code=False)
    with store.connect(tmp_path) as db, pytest.raises(moment.NoLoad) as error:
        moment.of(db, "code")
    assert str(error.value) == "No code load has run; run cm record load code"


def test_days_are_whole_days_from_a_time_to_the_moment() -> None:
    assert moment.days("2026-10-01T09:00:00Z", "2026-10-04T08:59:59Z") == 2
    assert moment.days("2026-10-01T09:00:00.123Z", "2026-10-04T09:00:01Z") == 3
    assert moment.days("2026-10-01T09:00:00.0828015Z", "2026-10-04T09:00:01Z") == 3
    assert moment.days("", "2026-10-04T09:00:00Z") == ""
