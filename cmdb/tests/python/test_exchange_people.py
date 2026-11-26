"""The accounts cm-kit exports, proposed as person records in a workbook."""

import json
from pathlib import Path

import pytest

from cmdbkit import cli, settings
from cmdbkit.exchange import accounts
from cmdbkit.workbooks import xlsx

ROOT = Path(__file__).resolve().parents[2]
PERSON, ACCESS = "Actual Person", "Account Access"
ACCOUNTS = (
    "unique_name,display_name\r\n"
    "EXAMPLE\\ana.diaz,Ana Diaz\r\n"
    "EXAMPLE\\kim.vale,Kim Vale\r\n"
    "EXAMPLE\\lee.park,Lee Park\r\n"
    "Build\\0a1b2c,Project Build Service\r\n"
)
MEMBERS = (
    "group_name,unique_name\r\n"
    "Contributors,EXAMPLE\\ana.diaz\r\n"
    "Contributors,EXAMPLE\\kim.vale\r\n"
    "Readers,EXAMPLE\\lee.park\r\n"
    "Team Leads,EXAMPLE\\ana.diaz\r\n"
)
RECORDS = {
    PERSON: [{"Name": "Ana Diaz"}, {"Name": "Lee Park"}, {"Name": "Omar Reyes"}],
    ACCESS: [
        {"Name": "Lee Park Development", "accountFor": "Lee Park", "accountName": "Lee.Park"},
        {
            "Name": "EXAMPLE\\omar.reyes",
            "accountFor": "Omar Reyes",
            "domain": "example",
            "accountName": "omar.reyes",
        },
    ],
}


def proposal(records: dict[str, list[dict[str, object]]] = RECORDS) -> accounts.Proposal:
    read = accounts.read_accounts(ACCOUNTS), accounts.read_members(MEMBERS)
    return accounts.proposed(*read, records, "2026-11-13")


def test_an_account_no_record_has_is_proposed_as_a_person_and_an_account_access() -> None:
    found = proposal()
    assert found.persons == [{"Name": "Kim Vale"}]
    assert found.accesses[1] == {
        "Name": "EXAMPLE\\kim.vale",
        "accountFor": "Kim Vale",
        "domain": "EXAMPLE",
        "accountName": "kim.vale",
    }
    assert found.sources[PERSON] == {"Kim Vale": "account.csv, row 3"}
    assert found.sources[ACCESS]["EXAMPLE\\kim.vale"] == "account.csv, row 3"


def test_an_account_of_a_person_recorded_by_display_name_is_proposed_as_an_access_alone() -> None:
    found = proposal()
    assert found.accesses[0]["accountFor"] == "Ana Diaz"
    assert "Ana Diaz" not in [p["Name"] for p in found.persons]
    assert found.for_known == ["EXAMPLE\\ana.diaz"]


def test_an_account_an_account_access_names_is_recorded_and_nothing_is_proposed_for_it() -> None:
    found = proposal()
    assert found.recorded == [("EXAMPLE\\lee.park", "Lee Park Development", "accountName")]
    assert "EXAMPLE\\lee.park" not in [a["Name"] for a in found.accesses]


def test_an_account_access_of_another_domain_is_not_the_account() -> None:
    other = [
        {
            "Name": "Lee Park Lab",
            "accountFor": "Lee Park",
            "domain": "LAB",
            "accountName": "lee.park",
        }
    ]
    found = proposal({**RECORDS, ACCESS: other})
    assert found.recorded == []
    assert "EXAMPLE\\lee.park" in [a["Name"] for a in found.accesses]


def test_a_build_service_s_account_is_left_for_a_person() -> None:
    found = proposal()
    assert found.left == [("Build\\0a1b2c", "a build service's account")]
    assert "Project Build Service" not in [p["Name"] for p in found.persons]


def test_each_account_s_groups_are_reported_and_no_record_has_them() -> None:
    found = proposal()
    assert found.groups["EXAMPLE\\ana.diaz"] == ["Contributors", "Team Leads"]
    assert not any("Contributors" in json.dumps(r) for r in found.persons + found.accesses)


def test_a_person_s_account_of_the_export_s_domain_that_the_export_lacks_is_listed() -> None:
    found = proposal()
    assert found.absent == [("EXAMPLE\\omar.reyes", "example\\omar.reyes", "Omar Reyes")]


def test_an_account_access_that_ended_is_not_listed_again() -> None:
    ended = [{**RECORDS[ACCESS][1], "expirationDate": "2026-11-01"}]
    assert proposal({**RECORDS, ACCESS: ended}).absent == []
    later = [{**RECORDS[ACCESS][1], "expirationDate": "2027-01-01"}]
    assert len(proposal({**RECORDS, ACCESS: later}).absent) == 1


def test_two_accounts_with_one_display_name_propose_one_person() -> None:
    read = accounts.read_accounts(
        "unique_name,display_name\r\n"
        "EXAMPLE\\kim.vale,Kim Vale\r\nEXAMPLE\\kim.vale.adm,Kim Vale\r\n"
    )
    found = accounts.proposed(read, {}, {}, "2026-11-13")
    assert found.persons == [{"Name": "Kim Vale"}]
    assert [a["accountFor"] for a in found.accesses] == ["Kim Vale", "Kim Vale"]


def test_an_account_with_no_domain_and_no_display_name_is_proposed_by_its_sign_in_name() -> None:
    read = accounts.read_accounts("unique_name,display_name\r\nkim.vale,\r\n")
    found = accounts.proposed(read, {}, {}, "2026-11-13")
    assert found.persons == [{"Name": "kim.vale"}]
    assert found.accesses == [
        {"Name": "kim.vale", "accountFor": "kim.vale", "accountName": "kim.vale"}
    ]


def test_a_file_with_other_columns_is_refused_with_the_columns_it_needs() -> None:
    with pytest.raises(settings.Refused, match="account.csv: its first line is not unique_name"):
        accounts.read_accounts("name,email\r\na,b\r\n")
    with pytest.raises(
        settings.Refused, match="group_member.csv: its first line is not group_name"
    ):
        accounts.read_members("unique_name,display_name\r\n")


def started(tmp_path: Path) -> tuple[Path, Path]:
    folder = tmp_path / "workspace"
    words = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf"), "--name", "local"]
    assert cli.main([*words, "--network", "n", "--server", "127.0.0.1", "--database", "CM"]) == 0
    data = folder / "model" / "data"
    for type_name, records in RECORDS.items():
        file = type_name.lower().replace(" ", "-") + ".json"
        (data / file).write_text(json.dumps(records), encoding="utf-8")
    export = tmp_path / "records"
    export.mkdir()
    (export / "account.csv").write_bytes(ACCOUNTS.encode())
    (export / "group_member.csv").write_bytes(MEMBERS.encode())
    return folder, export


def run(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), *words])


def test_the_command_writes_a_workbook_the_read_takes_in_and_changes_no_data_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, export = started(tmp_path)
    book = tmp_path / "people.xlsx"
    data = folder / "model" / "data"
    before = {f.name: f.read_bytes() for f in data.iterdir() if f.is_file()}
    capsys.readouterr()
    assert run(folder, "exchange", "people", str(export), "--out", str(book)) == 0
    out = capsys.readouterr().out
    assert "Read account.csv: 4 accounts. Read group_member.csv: 4 memberships" in out
    assert "Actual Person proposed: 1\n  Kim Vale\n" in out
    assert "Account Access proposed: 2\n" in out
    assert (
        "  EXAMPLE\\ana.diaz for Ana Diaz, an Actual Person by Name, in Contributors, Team Leads"
        in out
    )
    assert "  EXAMPLE\\kim.vale for Kim Vale, proposed, in Contributors" in out
    assert (
        "Already recorded: 1\n"
        "  EXAMPLE\\lee.park: Account Access Lee Park Development, by accountName" in out
    )
    assert "Not proposed: 1\n  Build\\0a1b2c: a build service's account" in out
    assert "Groups not recorded: Account Access has no attribute for a group" in out
    assert (
        "In the records and not in the export: 1\n"
        "  Account Access EXAMPLE\\omar.reyes, example\\omar.reyes, for Omar Reyes" in out
    )
    assert f"Wrote {book}" in out
    assert before == {f.name: f.read_bytes() for f in data.iterdir() if f.is_file()}
    sheets = {s.name: s for s in xlsx.read(book)}
    people = [r[0] for r in sheets[PERSON].rows[2:]]
    assert people == ["Ana Diaz", "Lee Park", "Omar Reyes", "Kim Vale"]
    row = dict(zip(sheets[ACCESS].rows[0], sheets[ACCESS].rows[-1], strict=False))
    assert (row["Name"], row["accountFor"], row["domain"], row["accountName"], row["Source"]) == (
        "EXAMPLE\\kim.vale",
        "Kim Vale",
        "EXAMPLE",
        "kim.vale",
        "account.csv, row 3",
    )
    assert run(folder, "workbooks", "read", str(book)) in (0, 1)
    taken = json.loads((data / "account-access.json").read_text())
    assert [a["Name"] for a in taken][-2:] == ["EXAMPLE\\ana.diaz", "EXAMPLE\\kim.vale"]
    assert RECORDS[ACCESS][0] in taken and RECORDS[ACCESS][1] in taken


def test_a_reviewer_s_changes_are_taken_in_and_a_later_run_writes_no_workbook(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, export = started(tmp_path)
    book = tmp_path / "people.xlsx"
    assert run(folder, "exchange", "people", str(export), "--out", str(book)) == 0
    sheets = xlsx.read(book)
    by_name = {s.name: s for s in sheets}
    by_name[PERSON].rows[:] = [r for r in by_name[PERSON].rows if r[0] != "Kim Vale"]
    heads = by_name[ACCESS].rows[0]
    for row in by_name[ACCESS].rows[2:]:
        row += [None] * (len(heads) - len(row))
        if row[0] == "EXAMPLE\\kim.vale":
            row[heads.index("accountFor")] = "Omar Reyes"
            row[heads.index("grantedDate")] = "2026-11-13"
        if row[0] == "EXAMPLE\\omar.reyes":
            row[heads.index("expirationDate")] = "2026-11-01"
    xlsx.write(book, sheets)
    assert run(folder, "workbooks", "read", str(book)) == 0
    data = folder / "model" / "data"
    assert "Kim Vale" not in (data / "actual-person.json").read_text()
    taken = {a["Name"]: a for a in json.loads((data / "account-access.json").read_text())}
    assert taken["EXAMPLE\\kim.vale"]["accountFor"] == "Omar Reyes"
    assert run(folder, "records", "check") == 0
    capsys.readouterr()
    assert run(folder, "exchange", "people", str(export), "--out", str(tmp_path / "b.xlsx")) == 0
    out = capsys.readouterr().out
    assert "Actual Person proposed: 0" in out and "Account Access proposed: 0" in out
    assert "Already recorded: 3" in out
    assert "In the records and not in the export: 0" in out
    assert "No record to propose and none to end, so no workbook is written" in out
    assert not (tmp_path / "b.xlsx").exists()


def test_a_workbook_is_written_where_the_one_finding_is_an_account_to_end(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, export = started(tmp_path)
    (export / "account.csv").write_bytes(b"unique_name,display_name\r\nEXAMPLE\\x.y,Lee Park\r\n")
    data = folder / "model" / "data"
    held = [{**RECORDS[ACCESS][1]}, {"Name": "x", "accountFor": "Lee Park", "accountName": "x.y"}]
    (data / "account-access.json").write_text(json.dumps(held), encoding="utf-8")
    book = tmp_path / "people.xlsx"
    capsys.readouterr()
    assert run(folder, "exchange", "people", str(export), "--out", str(book)) == 0
    assert "Account Access proposed: 0" in capsys.readouterr().out
    assert book.is_file()


def test_the_command_gives_the_same_result_as_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, export = started(tmp_path)
    book = tmp_path / "people.xlsx"
    capsys.readouterr()
    assert run(folder, "--json", "exchange", "people", str(export), "--out", str(book)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["file"] == str(book)
    assert [p["Name"] for p in result["persons"]] == ["Kim Vale"]
    assert result["groups"]["EXAMPLE\\kim.vale"] == ["Contributors"]
    assert result["absent"] == [
        {"record": "EXAMPLE\\omar.reyes", "account": "example\\omar.reyes", "person": "Omar Reyes"}
    ]


def test_the_command_refuses_a_folder_without_the_two_files_and_a_workbook_that_exists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, export = started(tmp_path)
    book = tmp_path / "people.xlsx"
    (export / "group_member.csv").unlink()
    capsys.readouterr()
    assert run(folder, "exchange", "people", str(export), "--out", str(book)) == 2
    assert f"No file {export / 'group_member.csv'}" in capsys.readouterr().err
    (export / "group_member.csv").write_bytes(MEMBERS.encode())
    book.write_text("x")
    assert run(folder, "exchange", "people", str(export), "--out", str(book)) == 2
    assert f"{book} exists; name a new file" in capsys.readouterr().err
    (export / "account.csv").write_bytes(b"\xff\xfe")
    assert run(folder, "exchange", "people", str(export), "--out", str(tmp_path / "c.xlsx")) == 2
    assert "account.csv: not a file cm record export wrote" in capsys.readouterr().err
