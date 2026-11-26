from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.api import moment
from cmkit.change import show
from cmkit.excerpt import components, sheets
from cmkit.record import load_files
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import ER, FR, loaded

MAP = (
    "Pattern,Component\n"
    "route-summary.txt,Summary View\n"
    "last-*.txt,Route Engine\n"
    "*board*,Board\n"
    "flicker.txt,Display\n"
    "planning-*,Planner\n"
)
INTERFACES = (
    "Interface,Side A,Side B\n"
    "Route data,Route Engine,Summary View\n"
    "Board feed,Board,Summary View\n"
    "Flicker bus,Display,Board\n"
)


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    return path


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    s = loaded(tmp_path, tags=True)
    load_files.load(s, FakeReader(), tmp_path, dry_run=False)
    sheets.load_map(s, write(tmp_path, "map.csv", MAP), tmp_path, dry_run=False)
    sheets.load_interfaces(s, write(tmp_path, "if.csv", INTERFACES), tmp_path, dry_run=False)
    return s


def test_a_files_component_is_that_of_the_first_pattern_that_fits() -> None:
    lines = [("src/ui/*", "Screen"), ("src/*", "Core"), ("*.md", "Notes")]
    assert components.component_of("src/ui/map.c", lines) == "Screen"
    assert components.component_of("src/route.c", lines) == "Core"
    assert components.component_of("docs/a.md", lines) == "Notes"
    assert components.component_of("build.sh", lines) is None
    assert components.component_of("SRC/route.c", lines) is None


def test_the_interfaces_of_a_component_set_are_those_with_either_side_in_it() -> None:
    known = [("Route data", "Engine", "View"), ("Board feed", "Board", "View"), ("Bus", "A", "B")]
    assert components.interfaces_of({"Engine"}, known) == ["Route data"]
    assert components.interfaces_of({"View"}, known) == ["Board feed", "Route data"]
    assert components.interfaces_of(set(), known) == []


def test_the_map_and_the_interfaces_are_made_equal_to_their_sheets(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    report = sheets.load_map(s, write(tmp_path, "map.csv", MAP), tmp_path, dry_run=False)
    assert (report.read, report.kept, report.skipped) == (5, 5, [])
    shorter = "Pattern,Component\n*.txt,Everything\n,Lost\nx,\n"
    report = sheets.load_map(s, write(tmp_path, "map.csv", shorter), tmp_path, dry_run=False)
    assert report.kept == 1 and report.skipped == [(3, "no Pattern"), (4, "no Component")]
    with store.connect(tmp_path) as db:
        # a sheet with a skipped row is not loaded, and the earlier map stays
        assert db.execute("SELECT COUNT(*) FROM component_map").fetchone() == (5,)
    good = "Pattern,Component\n*.txt,Everything\n"
    sheets.load_map(s, write(tmp_path, "map.csv", good), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT position, pattern, component FROM component_map").fetchall() == [
            (1, "*.txt", "Everything")
        ]
    report = sheets.load_interfaces(s, write(tmp_path, "if.csv", INTERFACES), tmp_path, True)
    assert report.kept == 3 and report.dry_run
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM interface").fetchone() == (0,)
    bad = "Interface,Side A,Side B\nBus,A,\nBus2,A,B\nbus2,C,D\n"
    report = sheets.load_interfaces(s, write(tmp_path, "if.csv", bad), tmp_path, False)
    assert report.kept == 1
    assert report.skipped == [(2, "no Side B"), (4, "Bus2 is on line 3 already")]


def test_the_component_list_of_a_change(ready: settings_module.Settings, tmp_path: Path) -> None:
    found = components.rows(ready, tmp_path, 217)
    assert found.rows == [
        {"Kind": "component", "Name": "Route Engine", "Files": 1, "Note": ""},
        {"Kind": "component", "Name": "Summary View", "Files": 1, "Note": ""},
        {"Kind": "interface", "Name": "Board feed", "Files": "", "Note": ""},
        {"Kind": "interface", "Name": "Route data", "Files": "", "Note": ""},
    ]
    assert found.unmapped == [] and found.change == 217
    assert found.names() == [
        ("component", "Route Engine"),
        ("component", "Summary View"),
        ("interface", "Board feed"),
        ("interface", "Route data"),
    ]


def test_a_file_that_fits_no_pattern_is_named_and_left_out_of_the_names(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with store.connect(tmp_path) as db:
        db.execute("DELETE FROM component_map WHERE component = 'Route Engine'")
    found = components.rows(ready, tmp_path, 217)
    assert found.unmapped == ["last-leg.txt"]
    assert ("component", "Route Engine") not in found.names()
    assert [r["Name"] for r in found.rows if r["Kind"] == "component"] == ["Summary View"]


def test_a_marked_component_is_shown_with_its_reason_and_left_out_of_the_names(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    first = components.mark(
        tmp_path, 217, "Summary View", "Text only", "Fen", "2026-10-11T10:00:00Z"
    )
    assert first is None
    found = components.rows(ready, tmp_path, 217)
    row = next(r for r in found.rows if r["Name"] == "Summary View")
    assert row["Note"] == "not affected: Text only (Fen)"
    assert found.names() == [("component", "Route Engine"), ("interface", "Route data")]
    replaced = components.mark(tmp_path, 217, "Summary View", "Second thought", "Jem", "T2")
    assert replaced == ("Fen", "Text only")
    row = next(r for r in components.rows(ready, tmp_path, 217).rows if r["Name"] == "Summary View")
    assert row["Note"] == "not affected: Second thought (Jem)"
    components.clear(tmp_path, 217, "Summary View")
    assert len(components.rows(ready, tmp_path, 217).names()) == 4


def test_a_marked_interface_is_shown_with_its_reason_and_left_out_of_the_names(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    assert components.spelled(tmp_path, "board FEED") == "Board feed"
    components.mark(tmp_path, 217, "Board feed", "Reads no board", "Fen", "2026-10-11T10:00:00Z")
    found = components.rows(ready, tmp_path, 217)
    row = next(r for r in found.rows if r["Name"] == "Board feed")
    assert row["Note"] == "not affected: Reads no board (Fen)"
    assert ("interface", "Board feed") not in found.names()
    assert ("interface", "Route data") in found.names()


def test_a_name_that_is_neither_a_component_nor_an_interface_is_not_spelled(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    assert components.spelled(tmp_path, "No such thing") is None


def test_work_under_a_change_an_unknown_id_and_a_missing_load_raise(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with pytest.raises(show.NotAChange):
        components.rows(ready, tmp_path, 221)
    with pytest.raises(show.NotInStore):
        components.rows(ready, tmp_path, 99999)
    (tmp_path / "bare").mkdir()
    bare = loaded(tmp_path / "bare")
    with pytest.raises(moment.NoLoad, match="No files load has run; run cm record load files"):
        components.rows(bare, tmp_path / "bare", 217)
    load_files.load(bare, FakeReader(), tmp_path / "bare", dry_run=False)
    with pytest.raises(moment.NoLoad, match="No map load has run; run cm excerpt map <file>"):
        components.rows(bare, tmp_path / "bare", 217)


def test_produce_writes_the_names_file_and_the_excerpt_row(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    found = components.rows(ready, tmp_path, 217)
    path = components.produce(ready, tmp_path, found, "2026-10-11T10:00:00Z")
    assert path == tmp_path / "output" / "reports" / "excerpt-217-20261011-100000.csv"
    assert path.read_text().splitlines() == [
        "Kind,Name",
        "component,Route Engine",
        "component,Summary View",
        "interface,Board feed",
        "interface,Route data",
    ]
    with store.connect(tmp_path) as db:
        row = db.execute(
            "SELECT change_id, produced_at, components, interfaces, unmapped, file FROM excerpt"
        ).fetchone()
    assert row == (217, "2026-10-11T10:00:00Z", 2, 2, 0, path.relative_to(tmp_path).as_posix())


def test_check_gives_each_change_of_a_release_its_state(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    rows = components.check(ready, tmp_path, FR, None)
    assert [(r["Change"], r["Excerpt"]) for r in rows] == [
        (217, "not produced"),
        (218, "not produced"),
    ]
    assert list(rows[0]) == ["Change", "Type", "Title", "Excerpt", "Produced at"]
    components.produce(ready, tmp_path, components.rows(ready, tmp_path, 217), "T1")
    with store.connect(tmp_path) as db:
        db.execute("DELETE FROM component_map WHERE component = 'Planner'")
    components.produce(ready, tmp_path, components.rows(ready, tmp_path, 218), "T2")
    rows = components.check(ready, tmp_path, FR, None)
    assert [(r["Change"], r["Excerpt"], r["Produced at"]) for r in rows] == [
        (217, "produced", "T1"),
        (218, "unmapped files", "T2"),
    ]
    assert components.flagged(rows) and not components.flagged(rows[:1])
    assert [r["Change"] for r in components.check(ready, tmp_path, ER, None)] == [222, 223]


def test_a_commit_whose_files_are_not_read_is_named_and_the_command_exits_1(
    ready: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    assert components.rows(ready, tmp_path, 217).unread == []
    with store.connect(tmp_path) as db:
        commit = db.execute(
            "SELECT commit_id FROM commit_file WHERE path = 'route-summary.txt' LIMIT 1"
        ).fetchone()[0]
        db.execute("DELETE FROM commit_scan WHERE commit_id = ?", (commit,))
        db.execute("DELETE FROM commit_file WHERE commit_id = ?", (commit,))
    assert components.rows(ready, tmp_path, 217).unread == [commit]
    capsys.readouterr()
    assert cli.main(["--workspace", str(tmp_path), "excerpt", "components", "217"]) == 1
    out = capsys.readouterr().out
    assert f"Files not read for commit {commit[:8]}; run cm record load files" in out


def test_a_map_line_with_a_repository_fits_that_repositorys_files_alone() -> None:
    lines = [("tests/*", "Planner Tests", "Planner"), ("tests/*", "Other Tests", "")]
    assert components.component_of("tests/a.py", lines, "planner") == "Planner Tests"
    assert components.component_of("tests/a.py", lines, "Viewer") == "Other Tests"
    assert components.component_of("tests/a.py", lines) == "Other Tests"


def test_the_map_keeps_a_sheets_repository_column_and_reads_a_sheet_without_one(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with_column = "Pattern,Component,Repository\nroute-*,Summary View,Example-Project\n*,Rest,\n"
    loaded_map = sheets.load_map(ready, write(tmp_path, "m2.csv", with_column), tmp_path, False)
    assert (loaded_map.kept, loaded_map.skipped) == (2, [])
    with store.connect(tmp_path) as db:
        kept = db.execute(
            "SELECT pattern, component, repository FROM component_map ORDER BY position"
        ).fetchall()
    assert kept == [("route-*", "Summary View", "Example-Project"), ("*", "Rest", "")]
    names = {r["Name"] for r in components.rows(ready, tmp_path, 217).rows}
    assert "Summary View" in names
    sheets.load_map(ready, write(tmp_path, "m3.csv", MAP), tmp_path, False)
    with store.connect(tmp_path) as db:
        assert {r[0] for r in db.execute("SELECT repository FROM component_map")} == {""}


def test_a_map_line_for_another_repository_leaves_this_repositorys_file_to_a_later_line(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    other = "Pattern,Component,Repository\nroute-*,Not Ours,History\n*,Rest,\n"
    sheets.load_map(ready, write(tmp_path, "m4.csv", other), tmp_path, False)
    names = {
        r["Name"] for r in components.rows(ready, tmp_path, 217).rows if r["Kind"] == "component"
    }
    assert names == {"Rest"}
