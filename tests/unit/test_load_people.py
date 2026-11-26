import json
from pathlib import Path

import pytest

from cmkit import ado, cli
from cmkit import settings as settings_module
from cmkit.record import load_people
from cmkit.store import store
from tests.fakes import FakeClient, FakeReader

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
)
ANA = "EXAMPLE\\ana.diaz"
LEE = "EXAMPLE\\lee.park"
SAM = "EXAMPLE\\sam.roe"
BUILD = "Build\\0f0f0f0f-1111-2222-3333-444444444444"


def workspace(folder: Path) -> settings_module.Settings:
    (folder / "settings.toml").write_text(WORKSPACE)
    store.create(folder)
    return settings_module.load(folder)


def accounts(folder: Path) -> dict[str, str]:
    with store.connect(folder) as db:
        return dict(db.execute("SELECT unique_name, display_name FROM account").fetchall())


def members(folder: Path) -> set[tuple[str, str]]:
    with store.connect(folder) as db:
        return set(db.execute("SELECT group_name, unique_name FROM group_member").fetchall())


def test_the_first_load_writes_each_account_and_each_group_it_is_a_direct_member_of(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    report = load_people.load(s, FakeReader(), tmp_path, dry_run=False)
    assert report.read == {"group": 4, "account": 4, "membership": 5}
    assert accounts(tmp_path) == {
        ANA: "Ana Diaz",
        LEE: "Lee Park",
        SAM: "Sam Roe",
        BUILD: "Example-Project Build Service",
    }
    assert members(tmp_path) == {
        ("Contributors", ANA),
        ("Contributors", LEE),
        ("Contributors", BUILD),
        ("Example Team", ANA),
        ("Readers", SAM),
    }


def test_a_group_that_is_a_member_of_a_group_is_no_account_and_is_not_followed(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    assert "g;Example Team" in reader.people_groups["Contributors"]
    load_people.load(s, reader, tmp_path, dry_run=False)
    assert "Example Team" not in " ".join(accounts(tmp_path))
    assert ("Contributors", ANA) in members(tmp_path)
    reader.people_groups["Contributors"].remove("u;ana")
    load_people.load(s, reader, tmp_path, dry_run=False)
    assert ("Contributors", ANA) not in members(tmp_path)


def test_the_first_load_names_each_account_added_with_its_groups(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    report = load_people.load(s, FakeReader(), tmp_path, dry_run=False)
    assert report.added[0] == {
        "unique_name": BUILD,
        "display_name": "Example-Project Build Service",
        "groups": ["Contributors"],
    }
    assert [a["unique_name"] for a in report.added] == [BUILD, ANA, LEE, SAM]
    assert report.added[1]["groups"] == ["Contributors", "Example Team"]
    assert report.changed == [] and report.absent == []


def test_a_second_load_with_nothing_changed_names_no_difference_and_writes_no_row(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_people.load(s, reader, tmp_path, dry_run=False)
    before = (accounts(tmp_path), members(tmp_path))
    report = load_people.load(s, reader, tmp_path, dry_run=False)
    assert (report.added, report.changed, report.absent) == ([], [], [])
    assert (accounts(tmp_path), members(tmp_path)) == before


def test_an_account_that_joined_a_group_and_left_another_is_named_changed(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_people.load(s, reader, tmp_path, dry_run=False)
    reader.people_groups["Contributors"].remove("u;lee")
    reader.people_groups["Readers"].append("u;lee")
    report = load_people.load(s, reader, tmp_path, dry_run=False)
    assert report.changed == [
        {
            "unique_name": LEE,
            "display_name": "Lee Park",
            "was_display_name": None,
            "joined": ["Readers"],
            "left": ["Contributors"],
        }
    ]
    assert report.added == [] and report.absent == []
    assert ("Readers", LEE) in members(tmp_path)
    assert ("Contributors", LEE) not in members(tmp_path)


def test_an_account_whose_display_name_changed_is_named_changed_with_the_earlier_name(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_people.load(s, reader, tmp_path, dry_run=False)
    reader.people_accounts["u;sam"] = ("Sam Roe-Lind", SAM)
    report = load_people.load(s, reader, tmp_path, dry_run=False)
    assert report.changed == [
        {
            "unique_name": SAM,
            "display_name": "Sam Roe-Lind",
            "was_display_name": "Sam Roe",
            "joined": [],
            "left": [],
        }
    ]
    assert accounts(tmp_path)[SAM] == "Sam Roe-Lind"


def test_an_account_in_no_group_of_the_server_is_named_once_and_leaves_the_store(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_people.load(s, reader, tmp_path, dry_run=False)
    reader.people_groups["Readers"].remove("u;sam")
    report = load_people.load(s, reader, tmp_path, dry_run=False)
    assert report.absent == [{"unique_name": SAM, "display_name": "Sam Roe", "groups": ["Readers"]}]
    assert SAM not in accounts(tmp_path)
    assert all(name != SAM for _, name in members(tmp_path))
    again = load_people.load(s, reader, tmp_path, dry_run=False)
    assert again.absent == []


def test_a_dry_run_reports_and_leaves_the_store_as_it_was(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    report = load_people.load(s, FakeReader(), tmp_path, dry_run=True)
    assert report.dry_run and len(report.added) == 4
    assert accounts(tmp_path) == {} and members(tmp_path) == set()
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM load_run").fetchone()[0] == 0


def test_a_load_records_its_run_with_what_it_read_and_how_many_it_named(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    load_people.load(s, FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        loader, counts, dry = db.execute("SELECT loader, counts, dry_run FROM load_run").fetchone()
    assert (loader, dry) == ("people", 0)
    assert json.loads(counts) == {
        "read": {"group": 4, "account": 4, "membership": 5},
        "added": 4,
        "changed": 0,
        "absent": 0,
    }


def test_the_differences_of_an_unchanged_reading_are_empty() -> None:
    names = {ANA: "Ana Diaz"}
    groups = {ANA: {"Readers"}}
    assert load_people.differences(names, groups, names, groups) == ([], [], [])


def test_the_differences_name_added_changed_and_absent_accounts_in_name_order() -> None:
    added, changed, absent = load_people.differences(
        {ANA: "Ana Diaz", SAM: "Sam Roe"},
        {ANA: {"Readers"}, SAM: {"Readers", "Contributors"}},
        {ANA: "Ana Diaz", LEE: "Lee Park"},
        {ANA: {"Contributors"}, LEE: {"Readers"}},
    )
    assert added == [{"unique_name": LEE, "display_name": "Lee Park", "groups": ["Readers"]}]
    assert changed == [
        {
            "unique_name": ANA,
            "display_name": "Ana Diaz",
            "was_display_name": None,
            "joined": ["Contributors"],
            "left": ["Readers"],
        }
    ]
    assert absent == [
        {"unique_name": SAM, "display_name": "Sam Roe", "groups": ["Contributors", "Readers"]}
    ]


def test_the_text_has_a_line_for_each_account_under_the_kind_of_its_difference(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_people.load(s, reader, tmp_path, dry_run=False)
    reader.people_groups["Readers"].remove("u;sam")
    reader.people_groups["Readers"].append("u;lee")
    reader.people_accounts["u;ana"] = ("Ana Diaz-Ortiz", ANA)
    reader.people_accounts["u;kim"] = ("Kim Vale", "EXAMPLE\\kim.vale")
    reader.people_groups["Example Team"].append("u;kim")
    lines = load_people.text(load_people.load(s, reader, tmp_path, dry_run=True)).splitlines()
    assert lines[0].startswith("Load people, ")
    assert lines[1:] == [
        "Dry run: nothing written",
        "Read: group 4, account 4, membership 6",
        "Added: 1",
        "  EXAMPLE\\kim.vale (Kim Vale): Example Team",
        "Changed: 2",
        "  EXAMPLE\\ana.diaz (Ana Diaz-Ortiz): display name was Ana Diaz",
        "  EXAMPLE\\lee.park (Lee Park): joined Readers",
        "No longer on the server: 1",
        "  EXAMPLE\\sam.roe (Sam Roe): was in Readers",
    ]


def test_the_text_of_a_load_with_no_difference_has_the_three_counts_at_zero(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_people.load(s, reader, tmp_path, dry_run=False)
    lines = load_people.text(load_people.load(s, reader, tmp_path, dry_run=False)).splitlines()
    assert lines[1:] == [
        "Read: group 4, account 4, membership 5",
        "Added: 0",
        "Changed: 0",
        "No longer on the server: 0",
    ]


def test_the_load_keeps_no_field_of_an_account_but_its_two_names() -> None:
    from cmkit.store import types

    assert [f.name for f in types.by_name("account").fields] == ["unique_name", "display_name"]
    assert [f.name for f in types.by_name("group_member").fields] == ["group_name", "unique_name"]
    assert types.by_name("account").loader == types.by_name("group_member").loader == "people"


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    monkeypatch.setattr(load_people, "Client", FakeClient)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    FakeClient.reset()
    cli.main(["--workspace", str(tmp_path), "record", "create"])
    return tmp_path


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    capsys.readouterr()
    code = cli.main(argv)
    out, err = capsys.readouterr()
    return code, out, err


def test_the_command_exits_0_with_differences_and_keeps_its_report_file(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = run(["--workspace", str(folder), "record", "load", "people"], capsys)
    assert code == 0, err
    assert "Added: 4" in out and "  EXAMPLE\\ana.diaz (Ana Diaz): Contributors, Example Team" in out
    assert FakeClient.made[0].token == "secret-token"
    kept = list((folder / "output" / "reports").glob("people-*.json"))
    assert len(kept) == 1
    assert json.loads(kept[0].read_text())["read"] == {"group": 4, "account": 4, "membership": 5}


def test_the_command_with_json_prints_the_report_as_json(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["--workspace", str(folder), "--json", "record", "load", "people"]
    code, out, _ = run(argv, capsys)
    body = json.loads(out)
    assert code == 0 and body["loader"] == "people"
    assert sorted(body) == [
        "absent",
        "added",
        "changed",
        "dry_run",
        "finished",
        "loader",
        "read",
        "started",
    ]


def test_a_dry_run_of_the_command_writes_no_report_file_and_no_row(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["--workspace", str(folder), "record", "load", "people", "--dry-run"]
    code, out, _ = run(argv, capsys)
    assert code == 0 and "Dry run: nothing written" in out
    assert not (folder / "output" / "reports").exists()
    assert accounts(folder) == {}


def test_the_command_adds_the_two_tables_to_a_store_made_before_the_kit_had_them(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import sqlite3

    with sqlite3.connect(folder / "record.db") as db:
        db.execute("DROP TABLE account")
        db.execute("DROP TABLE group_member")
    code, _, err = run(["--workspace", str(folder), "record", "load", "people"], capsys)
    assert code == 0, err
    assert len(accounts(folder)) == 4


def test_the_command_exits_2_and_names_the_variable_when_the_token_is_not_set(
    folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("CM_TOKEN")
    code, _, err = run(["--workspace", str(folder), "record", "load", "people"], capsys)
    assert (code, err.strip()) == (2, "Environment variable CM_TOKEN is not set")
    assert FakeClient.made == []


@pytest.mark.parametrize(
    "failure",
    [
        ado.CredentialRefused("http://server/DefaultCollection refused the credential (401)"),
        ado.Unreachable("Could not reach http://server/DefaultCollection: down"),
        ado.ServerError("http://server/DefaultCollection answered 500 for http://server/x"),
    ],
)
def test_the_command_exits_2_with_the_servers_fault_and_leaves_the_store_as_it_was(
    failure: Exception, folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.failure = failure
    code, _, err = run(["--workspace", str(folder), "record", "load", "people"], capsys)
    assert (code, err.strip()) == (2, str(failure))
    assert accounts(folder) == {}


def test_the_command_exits_2_where_the_settings_file_names_no_project(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (folder / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    code, _, err = run(["--workspace", str(folder), "record", "load", "people"], capsys)
    assert code == 2 and "work_tracking" in err
    assert FakeClient.made == []


def test_the_command_exits_2_where_the_folder_has_no_store(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (folder / "record.db").unlink()
    code, _, err = run(["--workspace", str(folder), "record", "load", "people"], capsys)
    assert code == 2 and "No record store" in err


@pytest.mark.parametrize(
    ("extra", "said"),
    [
        (["--reload"], "--reload is for the work-items loader"),
        (["sheet.csv"], "A sheet is for the objectives loader"),
        (["--repository", "History"], "--repository is for the files load"),
    ],
)
def test_the_people_load_refuses_what_belongs_to_another_loader(
    extra: list[str], said: str, folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(["--workspace", str(folder), "record", "load", "people", *extra], capsys)
    assert code == 2 and said in err
