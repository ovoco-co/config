from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.api import moment
from cmkit.record import load_work_items
from cmkit.service import impact, register, requests
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import WORKSPACE

SERVICE = (
    "[service]\n"
    'request_type = "User Story"\n'
    'change_type = "Feature"\n'
    'service_field = "Custom.Service"\n'
    'board = ["cm-lead", "Fen"]\n'
)
SHEET = (
    "Service,Owner,Host,Version,Support End,Depends On,Criticality\n"
    "Work Tracking,Jem,host-1,2022.1,2027-01-10,Database,High\n"
    "Build Agents,Fen,host-2,4.2,,Work Tracking,High\n"
    "Evidence Store,Rue,host-3,1.0,2026-11-20,Build Agents; Database,Medium\n"
    "Database,Jem,host-4,2019,2026-09-01,,High\n"
    "Log Viewer,Fen,host-5,3.1,2028-01-01,,Low\n"
)


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    return path


def workspace(folder: Path, extra: str = SERVICE) -> settings_module.Settings:
    (folder / "settings.toml").write_text(WORKSPACE + extra)
    store.create(folder)
    return settings_module.load(folder)


def registered(folder: Path) -> settings_module.Settings:
    s = workspace(folder)
    register.load(s, write(folder, "services.csv", SHEET), folder, dry_run=False)
    with store.connect(folder) as db:
        db.execute(
            "UPDATE load_run SET finished = '2026-10-11T08:00:00Z' WHERE loader = 'services'"
        )
    return s


def test_the_settings_read_the_service_lines_and_require_names_the_first_absent(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    assert (s.service_request_type, s.service_change_type) == ("User Story", "Feature")
    assert s.service_field == "Custom.Service" and s.service_board == ["cm-lead", "Fen"]
    s.require_service()
    (tmp_path / "bare").mkdir()
    bare = workspace(tmp_path / "bare", '[service]\nrequest_type = "Request"\n')
    with pytest.raises(settings_module.SettingMissing, match="service.change_type"):
        bare.require_service()
    assert bare.service_board == []


def test_register_makes_the_store_equal_to_the_sheet_and_reports_the_differences(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    first = register.load(s, write(tmp_path, "s.csv", SHEET), tmp_path, dry_run=False)
    assert (first.read, len(first.added), first.unchanged) == (5, 5, 0) and not first.flagged()
    later = (
        SHEET.replace("Log Viewer,Fen,host-5,3.1", "log viewer,Fen,host-5,3.2").replace(
            "Evidence Store,Rue,host-3,1.0,2026-11-20,Build Agents; Database,Medium\n", ""
        )
        + "Wiki,Jem,host-6,1,,,Low\n"
    )
    second = register.load(s, write(tmp_path, "s.csv", later), tmp_path, dry_run=False)
    assert second.added == ["Wiki"] and second.changed == ["Log Viewer"]
    assert second.removed == ["Evidence Store"] and second.unchanged == 3
    rows = register.rows(tmp_path)
    assert [r["Service"] for r in rows] == [
        "Build Agents",
        "Database",
        "Log Viewer",
        "Wiki",
        "Work Tracking",
    ]
    assert (
        list(rows[0])
        == register.COLUMNS
        == [
            "Service",
            "Owner",
            "Host",
            "Version",
            "Support end",
            "Criticality",
            "Depends on",
        ]
    )
    assert rows[2]["Version"] == "3.2" and rows[4]["Depends on"] == "Database"


def test_a_bad_row_is_skipped_and_an_unknown_dependency_is_named(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    text = (
        "Service,Owner,Host,Version,Support End,Depends On,Criticality\n"
        ",Jem,h,1,,,High\n"
        "A,,h,1,,,High\n"
        "B,Jem,h,1,next year,,High\n"
        "C,Jem,h,1,,D; c,High\n"
        "c,Jem,h,1,,,High\n"
    )
    report = register.load(s, write(tmp_path, "s.csv", text), tmp_path, dry_run=False)
    assert report.skipped == [
        (2, "no Service"),
        (3, "no Owner"),
        (4, "date next year is not year-month-day"),
        (6, "C is on line 5 already"),
    ]
    assert report.unknown == ["C needs D", "C needs c"] and report.flagged()
    assert register.rows(tmp_path) == []  # a sheet with a skipped row is not loaded


def test_a_dry_run_register_leaves_the_store_as_it_was(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    report = register.load(s, write(tmp_path, "s.csv", SHEET), tmp_path, dry_run=True)
    assert len(report.added) == 5 and register.rows(tmp_path) == []


def test_the_support_state_of_a_day() -> None:
    assert register.support("2026-10-10", "2026-10-11", 90) == ("ended", -1)
    assert register.support("2026-10-11", "2026-10-11", 90) == ("ends soon", 0)
    assert register.support("2027-01-09", "2026-10-11", 90) == ("ends soon", 90)
    assert register.support("2027-01-10", "2026-10-11", 90) == ("", 91)
    assert register.support("", "2026-10-11", 90) == ("", "")


def test_support_lists_the_ended_and_the_ending_soonest_first(tmp_path: Path) -> None:
    registered(tmp_path)
    report = register.ending(tmp_path, 90)
    assert report.as_of == "2026-10-11T08:00:00Z"
    assert [(r["Service"], r["Support"], r["Days left"]) for r in report.rows] == [
        ("Database", "ended", -40),
        ("Evidence Store", "ends soon", 40),
    ]
    assert list(report.rows[0]) == [
        "Service",
        "Owner",
        "Version",
        "Support end",
        "Days left",
        "Support",
    ]
    assert [r["Service"] for r in register.ending(tmp_path, 100).rows] == [
        "Database",
        "Evidence Store",
        "Work Tracking",
    ]
    assert [r["Service"] for r in register.ending(tmp_path, 0).rows] == ["Database"]


def test_support_without_a_services_load_raises_naming_it(tmp_path: Path) -> None:
    workspace(tmp_path)
    with pytest.raises(moment.NoLoad) as error:
        register.ending(tmp_path, 90)
    assert str(error.value) == "No services load has run; run cm service register <file>"


def test_the_services_reached_through_dependencies() -> None:
    needs = {"b": ["a"], "c": ["b"], "d": ["a", "c"], "e": [], "a": []}
    assert impact.reached("a", needs) == {"b": ["b", "a"], "d": ["d", "a"], "c": ["c", "b", "a"]}
    assert impact.reached("e", needs) == {}
    ring = {"a": ["b"], "b": ["a"], "c": ["c", "a"]}
    assert impact.reached("a", ring) == {"b": ["b", "a"], "c": ["c", "a"]}


def test_impact_lists_each_service_that_depends_on_one_with_its_path(tmp_path: Path) -> None:
    registered(tmp_path)
    rows = impact.rows(tmp_path, " database ")
    assert rows == [
        {
            "Service": "Evidence Store",
            "Criticality": "Medium",
            "Through": "Evidence Store > Database",
        },
        {"Service": "Work Tracking", "Criticality": "High", "Through": "Work Tracking > Database"},
        {
            "Service": "Build Agents",
            "Criticality": "High",
            "Through": "Build Agents > Work Tracking > Database",
        },
    ]
    assert impact.rows(tmp_path, "Log Viewer") == []
    with pytest.raises(impact.NoService) as error:
        impact.rows(tmp_path, "Mail")
    assert str(error.value) == "Service Mail is not in the register"


def loaded_requests(folder: Path, named: dict[int, str]) -> settings_module.Settings:
    s = registered(folder)
    reader = FakeReader()
    for item in reader.items:
        if int(item["id"]) in named:
            item["fields"]["Custom.Service"] = named[int(item["id"])]
    load_work_items.load(s, reader, folder, dry_run=False)
    return s


def test_the_work_item_load_writes_the_service_fields_current_value(tmp_path: Path) -> None:
    loaded_requests(tmp_path, {217: "Database", 220: "Mail"})
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "SELECT work_item_id, field, value FROM work_item_field ORDER BY work_item_id"
        ).fetchall()
    assert rows == [(217, "Custom.Service", "Database"), (220, "Custom.Service", "Mail")]
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    for item in reader.items:
        if int(item["id"]) == 217:
            item["fields"]["Custom.Service"] = "Build Agents"
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT work_item_id, value FROM work_item_field").fetchall() == [
            (217, "Build Agents")
        ]


def test_a_dry_run_work_item_load_writes_no_field(tmp_path: Path) -> None:
    s = registered(tmp_path)
    reader = FakeReader()
    reader.items[0]["fields"]["Custom.Service"] = "Database"
    load_work_items.load(s, reader, tmp_path, dry_run=True)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM work_item_field").fetchone() == (0,)


def test_requests_gives_each_request_and_change_its_finding(tmp_path: Path) -> None:
    s = loaded_requests(tmp_path, {217: " database ", 218: "Mail", 220: "Build Agents"})
    rows = requests.rows(s, tmp_path)
    assert (
        list(rows[0])
        == requests.COLUMNS
        == [
            "Id",
            "Kind",
            "Title",
            "Service",
            "State",
            "Decided by",
            "Decided at",
            "Finding",
        ]
    )
    found = {r["Id"]: r for r in rows}
    assert sorted(found) == [217, 218, 220]
    assert (found[217]["Kind"], found[220]["Kind"]) == ("change", "request")
    assert (found[217]["Service"], found[217]["Finding"]) == ("Database", "")
    assert found[217]["Decided by"] == "cm-lead" and found[217]["Decided at"] != ""
    assert found[218]["Finding"] == "unknown service" and found[218]["Decided by"] == ""
    assert found[220]["Finding"] == ""
    assert requests.flagged(rows) and not requests.flagged([found[217], found[220]])


def test_a_change_approved_by_a_person_not_on_the_board_is_flagged_when_a_board_is_stated(
    tmp_path: Path,
) -> None:
    s = loaded_requests(tmp_path, {217: "Database"})
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + SERVICE.replace('["cm-lead", "Fen"]', '["Fen"]')
    )
    strict = settings_module.load(tmp_path)
    found = {r["Id"]: r for r in requests.rows(strict, tmp_path)}
    assert found[217]["Finding"] == "approved outside the board"
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + SERVICE.replace('board = ["cm-lead", "Fen"]\n', "")
    )
    assert {r["Id"]: r for r in requests.rows(settings_module.load(tmp_path), tmp_path)}[217][
        "Finding"
    ] == ""
    assert {r["Id"]: r for r in requests.rows(s, tmp_path)}[217]["Finding"] == ""


def test_requests_without_the_service_lines_or_the_loads_raises(tmp_path: Path) -> None:
    bare = workspace(tmp_path, "")
    with pytest.raises(settings_module.SettingMissing, match="service.request_type"):
        requests.rows(bare, tmp_path)
    (tmp_path / "x").mkdir()
    s = workspace(tmp_path / "x")
    with pytest.raises(moment.NoLoad, match="No work-items load has run"):
        requests.rows(s, tmp_path / "x")


def test_a_change_names_its_service_in_its_own_field_when_the_settings_file_names_one(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + SERVICE + 'change_field = "Custom.ConfigurationItem"\n'
    )
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    assert s.service_change_field == "Custom.ConfigurationItem"
    register.load(s, write(tmp_path, "services.csv", SHEET), tmp_path, dry_run=False)
    reader = FakeReader()
    for item in reader.items:
        if int(item["id"]) == 217:
            item["fields"]["Custom.ConfigurationItem"] = "Database"
            item["fields"]["Custom.Service"] = "Mail"
        if int(item["id"]) == 220:
            item["fields"]["Custom.Service"] = "Build Agents"
            item["fields"]["Custom.ConfigurationItem"] = "Mail"
    load_work_items.load(s, reader, tmp_path, dry_run=False)
    found = {r["Id"]: r for r in requests.rows(s, tmp_path)}
    assert (found[217]["Kind"], found[217]["Service"], found[217]["Finding"]) == (
        "change",
        "Database",
        "",
    )
    assert (found[220]["Kind"], found[220]["Service"], found[220]["Finding"]) == (
        "request",
        "Build Agents",
        "",
    )


def test_a_change_type_item_with_no_service_is_no_service_change_and_a_request_is_flagged(
    tmp_path: Path,
) -> None:
    s = loaded_requests(tmp_path, {217: "Database"})
    found = {r["Id"]: r for r in requests.rows(s, tmp_path)}
    assert sorted(found) == [217, 220]
    assert found[220]["Finding"] == "no service named"


def test_a_repeated_service_is_named_though_its_first_row_was_skipped(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    text = (
        "Service,Owner,Host,Version,Support End,Depends On,Criticality\n"
        "Pipelines,Jem,h,1,next year,,High\n"
        "Pipelines,Jem,h,1,,,High\n"
    )
    report = register.load(s, write(tmp_path, "s.csv", text), tmp_path, dry_run=False)
    assert report.skipped == [
        (2, "date next year is not year-month-day"),
        (3, "Pipelines is on line 2 already"),
    ]


def test_the_requests_command_writes_its_table_to_a_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded_requests(tmp_path, {217: "Database", 220: "Build Agents"})
    cli.main(["--workspace", str(tmp_path), "service", "requests"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("As of ")
    written = Path(lines[-1].removeprefix("File: "))
    assert written.parent == tmp_path / "output" / "reports"
    assert written.name.startswith("service-requests-") and "Database" in written.read_text()
