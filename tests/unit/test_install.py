from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.api import moment
from cmkit.install import compare, expected, reports
from cmkit.store import store

WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n'
SHEET = (
    "Site,System,Release,Updates\n"
    "North,Planner 1,R-1.0,U1;U2\n"
    "North,Planner 2,R-1.0,\n"
    "South,Planner 1,R-2.0,U3\n"
    "East,Planner 1,R-2.0,U1;U2\n"
)
TABLE = (
    "Date,Site,System,Release,Updates,Media,Installed By,Case\n"
    "2026-09-01,North,Planner 1,R-0.9,,M-1,Riley,\n"
    "2026-10-01,North,Planner 1,R-1.0,U2; U1,M-2,Riley,\n"
    "2026-10-02,South,Planner 1,R-1.0,U3,M-2,Rue,\n"
    "2026-10-03,east,planner 1,R-2.0,U1,M-3,Rue,C-7\n"
    "2026-10-04,West,Planner 9,R-2.0,,M-3,Rue,\n"
)


@pytest.fixture
def workspace(tmp_path: Path) -> settings_module.Settings:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    return settings_module.load(tmp_path)


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def test_a_sheet_is_read_with_its_columns_in_any_order_and_a_byte_order_mark(
    tmp_path: Path,
) -> None:
    path = write(tmp_path, "s.csv", "﻿Release, site ,System\nR-1, North ,P1\n")
    rows = sheet.read(path, ["Site", "System", "Release"])
    assert rows == [(2, {"Site": "North", "System": "P1", "Release": "R-1"})]


def test_a_missing_file_and_a_missing_column_raise_naming_them(tmp_path: Path) -> None:
    with pytest.raises(sheet.NoFile) as missing:
        sheet.read(tmp_path / "none.csv", ["Site"])
    assert str(missing.value) == f"No file: {tmp_path / 'none.csv'}"
    path = write(tmp_path, "s.csv", "Site,System\nNorth,P1\n")
    with pytest.raises(sheet.NoColumn) as column:
        sheet.read(path, ["Site", "System", "Release"])
    assert str(column.value) == f"{path} has no Release column"


def test_updates_are_a_list_split_on_semicolons_and_keyed_without_case_or_spaces() -> None:
    assert sheet.updates(" U2 ; U1;;") == ["U2", "U1"]
    assert sheet.updates("") == []
    assert sheet.key("  North Site ") == "north site"


def test_expected_load_makes_the_store_equal_to_the_sheet(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    report = expected.load(workspace, write(tmp_path, "s.csv", SHEET), tmp_path, dry_run=False)
    assert (report.read, len(report.added), report.unchanged) == (4, 4, 0)
    assert not report.flagged()
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "SELECT site, system, release, updates FROM site_expected ORDER BY site, system"
        ).fetchall()
    assert rows[0] == ("East", "Planner 1", "R-2.0", "U1;U2") and len(rows) == 4


def test_a_later_sheet_reports_added_changed_and_removed(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    expected.load(workspace, write(tmp_path, "s.csv", SHEET), tmp_path, dry_run=False)
    later = (
        "Site,System,Release,Updates\n"
        "North,Planner 1,R-1.1,U1;U2\n"
        "north,planner 2,R-1.0,\n"
        "West,Planner 1,R-2.0,\n"
        "East,Planner 1,R-2.0,U2;U1;U4\n"
    )
    report = expected.load(workspace, write(tmp_path, "t.csv", later), tmp_path, dry_run=False)
    assert report.added == ["West / Planner 1"]
    assert report.changed == ["East / Planner 1", "North / Planner 1"]
    assert report.removed == ["South / Planner 1"] and report.unchanged == 1
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM site_expected").fetchone()[0] == 4
        assert db.execute(
            "SELECT site FROM site_expected WHERE system_key = 'planner 2'"
        ).fetchone() == ("North",)


def test_an_invalid_or_repeated_row_is_skipped_and_named_with_its_line(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    text = "Site,System,Release,Updates\nNorth,P1,,\n,P2,R-1,\nNorth,P3,R-1,\nnorth,p3,R-2,\n"
    report = expected.load(workspace, write(tmp_path, "s.csv", text), tmp_path, dry_run=False)
    assert report.skipped == [
        (2, "no Release"),
        (3, "no Site"),
        (5, "North / P3 is on line 4 already"),
    ]
    assert report.flagged() and report.added == ["North / P3"]


def test_a_dry_run_of_either_load_leaves_the_store_as_it_was(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    a = expected.load(workspace, write(tmp_path, "s.csv", SHEET), tmp_path, dry_run=True)
    b = reports.load(workspace, write(tmp_path, "t.csv", TABLE), tmp_path, dry_run=True)
    assert len(a.added) == 4 and b.new == 5
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM site_expected").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM install").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM load_run").fetchone()[0] == 0


def test_installs_are_written_once_and_a_second_load_adds_only_the_new(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    first = reports.load(workspace, write(tmp_path, "t.csv", TABLE), tmp_path, dry_run=False)
    assert (first.read, first.new, first.already) == (5, 5, 0)
    more = TABLE + "2026-10-05,North,Planner 2,R-1.0,,M-2,Riley,\n"
    second = reports.load(workspace, write(tmp_path, "u.csv", more), tmp_path, dry_run=False)
    assert (second.read, second.new, second.already) == (6, 1, 5)
    with store.connect(tmp_path) as db:
        row = db.execute(
            "SELECT site, system, release, updates, media, date, installed_by, case_name"
            " FROM install WHERE date = '2026-10-03'"
        ).fetchone()
    assert row == ("east", "planner 1", "R-2.0", "U1", "M-3", "2026-10-03", "Rue", "C-7")


def test_an_install_row_with_a_bad_date_or_a_blank_is_skipped_and_named(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    text = (
        "Site,System,Release,Updates,Media,Date,Installed By\n"
        "North,P1,R-1,,M,10/01/2026,Riley\n"
        "North,P1,R-1,,M,,Riley\n"
        "North,,R-1,,M,2026-10-01,Riley\n"
        "North,P1,R-1,,M,2026-13-01,Riley\n"
        "North,P1,R-1,,M,2026-10-01,Riley\n"
    )
    report = reports.load(workspace, write(tmp_path, "t.csv", text), tmp_path, dry_run=False)
    assert report.skipped == [
        (2, "date 10/01/2026 is not year-month-day"),
        (3, "no Date"),
        (4, "no System"),
        (5, "date 2026-13-01 is not year-month-day"),
    ]
    assert report.new == 1 and report.flagged()


def test_the_table_reads_without_a_case_column(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    text = "Site,System,Release,Updates,Media,Date,Installed By\nN,P,R,,M,2026-10-01,Riley\n"
    assert reports.load(workspace, write(tmp_path, "t.csv", text), tmp_path, dry_run=False).new == 1


def both(workspace: settings_module.Settings, folder: Path) -> None:
    expected.load(workspace, write(folder, "s.csv", SHEET), folder, dry_run=False)
    reports.load(workspace, write(folder, "t.csv", TABLE), folder, dry_run=False)


def test_compare_gives_each_site_system_its_difference(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    both(workspace, tmp_path)
    report = compare.rows(workspace, tmp_path, every=True)
    assert (
        list(report.rows[0])
        == compare.COLUMNS
        == [
            "Site",
            "System",
            "Expected release",
            "Installed release",
            "Expected updates",
            "Installed updates",
            "Installed on",
            "Difference",
        ]
    )
    found = {(r["Site"], r["System"]): r["Difference"] for r in report.rows}
    assert found == {
        ("East", "Planner 1"): "updates differ",
        ("North", "Planner 1"): "matches",
        ("North", "Planner 2"): "not installed",
        ("South", "Planner 1"): "release differs",
        ("West", "Planner 9"): "not expected",
    }


def test_compare_lists_only_the_differences_unless_asked_for_all(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    both(workspace, tmp_path)
    report = compare.rows(workspace, tmp_path, every=False)
    assert "matches" not in {r["Difference"] for r in report.rows} and len(report.rows) == 4
    assert compare.flagged(report.rows)
    assert not compare.flagged([{"Difference": "matches"}])


def test_compare_reads_the_latest_install_by_date_then_by_order(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    both(workspace, tmp_path)
    rows = {(r["Site"], r["System"]): r for r in compare.rows(workspace, tmp_path, every=True).rows}
    north = rows[("North", "Planner 1")]
    assert (north["Installed release"], north["Installed on"]) == ("R-1.0", "2026-10-01")
    assert (north["Expected updates"], north["Installed updates"]) == ("U1;U2", "U2;U1")
    same_day = TABLE + "2026-10-01,North,Planner 1,R-1.1,,M-4,Riley,\n"
    reports.load(workspace, write(tmp_path, "v.csv", same_day), tmp_path, dry_run=False)
    rows = {(r["Site"], r["System"]): r for r in compare.rows(workspace, tmp_path, every=True).rows}
    assert rows[("North", "Planner 1")]["Installed release"] == "R-1.1"
    assert rows[("North", "Planner 1")]["Difference"] == "release differs"


def test_compare_states_the_earlier_of_the_two_loads_and_needs_both(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    expected.load(workspace, write(tmp_path, "s.csv", SHEET), tmp_path, dry_run=False)
    with pytest.raises(moment.NoLoad) as error:
        compare.rows(workspace, tmp_path, every=False)
    assert str(error.value) == "No installs load has run; run cm install report <file>"
    reports.load(workspace, write(tmp_path, "t.csv", TABLE), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute(
            "UPDATE load_run SET finished = '2026-10-02T00:00:00Z' WHERE loader = 'expected'"
        )
        db.execute(
            "UPDATE load_run SET finished = '2026-10-05T00:00:00Z' WHERE loader = 'installs'"
        )
    assert compare.rows(workspace, tmp_path, every=False).as_of == "2026-10-02T00:00:00Z"


def test_listing_is_newest_first_and_takes_a_site(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    both(workspace, tmp_path)
    rows = reports.rows(tmp_path, None)
    assert list(rows[0]) == reports.COLUMNS
    assert [r["Date"] for r in rows] == sorted((r["Date"] for r in rows), reverse=True)
    assert [r["System"] for r in reports.rows(tmp_path, " NORTH ")] == ["Planner 1", "Planner 1"]


def test_a_sheet_with_a_blank_line_a_short_row_and_an_empty_file(tmp_path: Path) -> None:
    path = write(
        tmp_path, "s.csv", "Site,System,Release\nNorth,P1,R-1\n,,\nSouth,P2\nEast,P3,R-3\n"
    )
    rows = sheet.read(path, ["Site", "System", "Release"])
    assert [(line, cells["Site"], cells["Release"]) for line, cells in rows] == [
        (2, "North", "R-1"),
        (4, "South", ""),
        (5, "East", "R-3"),
    ]
    empty = write(tmp_path, "e.csv", "")
    with pytest.raises(sheet.NoColumn, match="has no Site column"):
        sheet.read(empty, ["Site"])


def test_a_later_table_corrects_an_install_it_repeats(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    reports.load(workspace, write(tmp_path, "t.csv", TABLE), tmp_path, dry_run=False)
    fixed = TABLE.replace(
        "2026-10-03,east,planner 1,R-2.0,U1,M-3", "2026-10-03,east,planner 1,R-2.0,U1;U2,M-4"
    )
    second = reports.load(workspace, write(tmp_path, "u.csv", fixed), tmp_path, dry_run=False)
    assert (second.new, second.already) == (0, 4)
    assert second.corrected == ["east / planner 1 2026-10-03"]
    assert "Corrected: east / planner 1 2026-10-03" in reports.text(second)
    with store.connect(tmp_path) as db:
        assert db.execute(
            "SELECT updates, media FROM install WHERE date = '2026-10-03'"
        ).fetchone() == ("U1;U2", "M-4")
        assert db.execute("SELECT COUNT(*) FROM install").fetchone() == (5,)
