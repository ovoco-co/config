from pathlib import Path

from cmkit.record import load_objectives
from cmkit.record.load_objectives import Objective

HEADER = "Increment,Area path,Objective,Committed,Planned value,Achieved value\n"


def written(folder: Path, body: str, header: str = HEADER) -> Path:
    path = folder / "objectives.csv"
    path.write_text(header + body)
    return path


def test_each_row_gives_an_objective_with_its_values_and_an_empty_achieved_value_is_none(
    tmp_path: Path,
) -> None:
    sheet = written(
        tmp_path,
        "PI-1,P\\Team A,Plan by day,yes,8,8\n"
        "PI-1,P\\Team A,Label the window,Yes,5,\n"
        "PI-1,P\\Team B,Share the plan,no,3,2\n",
    )
    found, skipped = load_objectives.rows(sheet)
    assert skipped == []
    assert found == [
        Objective("PI-1", "P\\Team A", "Plan by day", True, 8, 8),
        Objective("PI-1", "P\\Team A", "Label the window", True, 5, None),
        Objective("PI-1", "P\\Team B", "Share the plan", False, 3, 2),
    ]


def test_a_sheet_with_no_achieved_value_column_reads_none_for_each(tmp_path: Path) -> None:
    sheet = written(
        tmp_path,
        "PI-1,P\\Team A,Plan by day,yes,8\n",
        "Increment,Area path,Objective,Committed,Planned value\n",
    )
    found, _ = load_objectives.rows(sheet)
    assert found[0].achieved is None


def test_each_faulty_row_is_skipped_naming_its_line_and_its_fault(tmp_path: Path) -> None:
    sheet = written(
        tmp_path,
        "PI-1,P\\Team A,Plan by day,yes,8,8\n"
        "PI-1,,Label the window,yes,5,\n"
        "PI-1,P\\Team A,Share the plan,maybe,3,2\n"
        "PI-1,P\\Team A,Print the plan,no,11,\n"
        "PI-1,P\\Team A,Fold the plan,no,4,0\n"
        "PI-1,P\\team a,plan by day,no,2,\n",
    )
    _, skipped = load_objectives.rows(sheet)
    assert skipped == [
        (3, "no Area path"),
        (4, "Committed maybe is not yes or no"),
        (5, "Planned value 11 is not a whole number from 1 to 10"),
        (6, "Achieved value 0 is not a whole number from 1 to 10"),
        (7, "the objective plan by day of PI-1 and P\\team a is on line 2 already"),
    ]


def test_a_load_keeps_each_load_apart_with_its_time_and_a_dry_run_writes_nothing(
    tmp_path: Path,
) -> None:
    from cmkit import settings
    from cmkit.record import store

    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    store.create(tmp_path)
    s = settings.load(tmp_path)
    sheet = written(tmp_path, "PI-1,P\\Team A,Plan by day,yes,8,\nPI-2,P\\Team A,Share,no,3,\n")
    dry = load_objectives.load(s, sheet, tmp_path, dry_run=True, at="2026-10-01T00:00:00Z")
    assert (dry.read, dry.written) == ({"PI-1": 1, "PI-2": 1}, False)
    load_objectives.load(s, sheet, tmp_path, dry_run=False, at="2026-10-01T00:00:00Z")
    later = written(tmp_path, "PI-1,P\\Team A,Plan by day,yes,8,6\n")
    made = load_objectives.load(s, later, tmp_path, dry_run=False, at="2026-12-01T00:00:00Z")
    assert made.written
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "SELECT increment, objective, achieved, loaded_at FROM pi_objective ORDER BY id"
        ).fetchall()
    assert rows == [
        ("PI-1", "Plan by day", None, "2026-10-01T00:00:00Z"),
        ("PI-2", "Share", None, "2026-10-01T00:00:00Z"),
        ("PI-1", "Plan by day", 6, "2026-12-01T00:00:00Z"),
    ]


def test_a_sheet_with_a_skipped_row_writes_nothing(tmp_path: Path) -> None:
    from cmkit import settings
    from cmkit.record import store

    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    store.create(tmp_path)
    s = settings.load(tmp_path)
    sheet = written(tmp_path, "PI-1,P\\Team A,Plan by day,yes,8,\nPI-1,P\\Team A,Fold,no,12,\n")
    made = load_objectives.load(s, sheet, tmp_path, dry_run=False, at="2026-10-01T00:00:00Z")
    assert (made.written, made.skipped) == (
        False,
        [(3, "Planned value 12 is not a whole number from 1 to 10")],
    )
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM pi_objective").fetchone() == (0,)


def test_a_load_adds_the_table_to_a_store_an_earlier_kit_made(tmp_path: Path) -> None:
    from cmkit import settings
    from cmkit.record import store

    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("DROP TABLE pi_objective")
        db.commit()
    s = settings.load(tmp_path)
    sheet = written(tmp_path, "PI-1,P\\Team A,Plan by day,yes,8,\n")
    made = load_objectives.load(s, sheet, tmp_path, dry_run=False, at="2026-10-01T00:00:00Z")
    assert made.written
