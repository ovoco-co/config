import json
from datetime import date
from pathlib import Path

import pytest

from cmdbkit import attest, cli, model
from cmdbkit.workbooks import xlsx

ROOT = Path(__file__).resolve().parents[2]
UAF = model.load(ROOT / "schema" / "uaf")
ORG = "Actual Organization"


def test_a_cycle_is_its_type_s_else_its_team_s_else_the_default(tmp_path: Path) -> None:
    cycles = attest.load(ROOT / "schema" / "uaf")
    assert cycles.of(ORG, "Project Management") == 90
    assert cycles.of("Fielded Capability", "Field Service") == 30
    assert cycles.of("Contract", "Project Management") == 180
    assert attest.load(tmp_path) == attest.Cycles(180, {"Field Service": 30}, cycles.types)


def test_the_cycles_file_s_faults_name_the_part() -> None:
    raw = {"default": 0, "teams": {"Nobody": 30}, "types": {ORG: "soon"}}
    assert [w for w, _ in attest.faults_of(raw, UAF)] == ["default", "teams Nobody", f"types {ORG}"]
    assert attest.faults_of(attest.raw_of(ROOT / "schema" / "uaf"), UAF) == []


def test_a_record_is_due_where_its_last_attestation_is_older_than_its_cycle() -> None:
    edits = [
        attest.edit_of(ORG, "Planning Team", "Attested", "Lee", "2026-10-01T09:00:00Z", "x"),
        attest.edit_of(ORG, "Route Office", "Attested", "Lee", "2026-06-01T09:00:00Z", "x"),
        attest.edit_of(ORG, "Route Office", "Changed", "Lee", "2026-11-01T09:00:00Z", "x"),
    ]
    records = {
        ORG: [{"Name": "Planning Team"}, {"Name": "route office"}, {"Name": "Map Office"}],
        "Record Edit": edits,
    }
    due = attest.due(UAF, records, [ORG], attest.load(ROOT / "schema" / "uaf"), date(2026, 11, 3))
    assert [(d.name, d.last.at[:10] if d.last else None) for d in due] == [
        ("route office", "2026-06-01"),
        ("Map Office", None),
    ]


def started(tmp_path: Path) -> Path:
    folder = tmp_path / "workspace"
    arguments = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf")]
    arguments += ["--name", "local", "--network", "unclassified"]
    assert cli.main([*arguments, "--server", "127.0.0.1", "--database", "CM"]) == 0
    assert (folder / "model" / attest.FILE).is_file()
    data = folder / "model" / "data"
    (data / "actual-organization.json").write_text(
        json.dumps([{"Name": "Planning Team"}, {"Name": "Route Office"}, {"Name": "Map Office"}]),
        encoding="utf-8",
    )
    return folder


def run(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), *words])


def test_a_team_attests_in_its_workbook_and_the_list_names_what_is_left(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    assert run(folder, "attest", "list", "--types", ORG) == 1
    assert "3 records of 3 due for attestation" in capsys.readouterr().out
    book = tmp_path / "book.xlsx"
    words = ["workbooks", "write", "--types", ORG, "--attest", "--out", str(book)]
    assert run(folder, *words) == 0
    sheets = xlsx.read(book)
    sheet = next(s for s in sheets if s.name == ORG)
    heads = [str(h) for h in sheet.rows[0]]
    assert heads[-3:] == ["Attest", "Attested by", "Note to CM"]
    marks = {"Planning Team": ("Attested", "Lee"), "Route Office": ("rejected", "Lee")}
    for row in sheet.rows[2:]:
        row += [None] * (len(heads) - len(row))
        if row[0] in marks:
            row[heads.index("Attest")], row[heads.index("Attested by")] = marks[str(row[0])]
    xlsx.write(book, sheets)
    capsys.readouterr()
    assert run(folder, "workbooks", "read", str(book)) == 0
    out = capsys.readouterr().out
    assert "Attested 1 record, rejected 1" in out
    assert "Rejected: Actual Organization Route Office; retire it through a working set" in out
    data = folder / "model" / "data"
    edits = json.loads((data / "record-edit.json").read_text())
    assert [(e["record"], e["action"], e["editor"]) for e in edits] == [
        ("Planning Team", "Attested", "Lee"),
        ("Route Office", "Rejected", "Lee"),
    ]
    assert run(folder, "records", "check") == 0
    capsys.readouterr()
    assert run(folder, "attest", "list", "--types", ORG) == 1
    out = capsys.readouterr().out
    assert "Map Office: never attested; cycle 90 days" in out
    assert "Planning Team" not in out
    assert "Route Office" not in out


def test_an_attest_mark_other_than_attested_or_rejected_is_a_fault(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = tmp_path / "book.xlsx"
    assert run(folder, "workbooks", "write", "--types", ORG, "--attest", "--out", str(book)) == 0
    sheets = xlsx.read(book)
    sheet = next(s for s in sheets if s.name == ORG)
    heads = [str(h) for h in sheet.rows[0]]
    row = sheet.rows[2]
    row += [None] * (len(heads) - len(row))
    row[heads.index("Attest")] = "yes"
    xlsx.write(book, sheets)
    capsys.readouterr()
    assert run(folder, "workbooks", "read", str(book)) == 2
    assert "Attest: yes is not Attested or Rejected" in capsys.readouterr().out


def test_the_model_check_names_a_fault_in_the_cycles_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    (folder / "model" / attest.FILE).write_text('{"default": -1}', encoding="utf-8")
    capsys.readouterr()
    assert run(folder, "model", "check") == 1
    assert "attestation-cycles.json default: -1 is not a whole number of days above 0" in (
        capsys.readouterr().out
    )


@pytest.mark.parametrize("cycles", ["[30]", '{"types": {"Actual Organization": "soon"}}'])
def test_a_cycles_file_with_a_fault_is_refused_by_the_commands_that_count_by_it(
    cycles: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    (folder / "model" / attest.FILE).write_text(cycles, encoding="utf-8")
    capsys.readouterr()
    assert run(folder, "attest", "list", "--types", ORG) == 2
    assert "attestation-cycles.json has a fault; run cmdb model check" in capsys.readouterr().err
    assert run(folder, "records", "measures") == 2
    assert "attestation-cycles.json has a fault; run cmdb model check" in capsys.readouterr().err
