import json
from pathlib import Path

import pytest

from cmdbkit import cli
from cmdbkit.workbooks import provenance, xlsx

ROOT = Path(__file__).resolve().parents[2]
ORG = "Actual Organization"


def test_an_entry_is_a_string_alone_and_an_object_with_a_grade_or_values(tmp_path: Path) -> None:
    (tmp_path / "provenance").mkdir()
    (tmp_path / "provenance" / "actual-organization.json").write_text(
        json.dumps(
            {
                "North": "list.md, line 2",
                "South": {
                    "source": "plan.md, line 9",
                    "grade": "B",
                    "values": {"scope": {"source": "contract.md, line 4", "grade": "A"}},
                },
            }
        ),
        encoding="utf-8",
    )
    found = provenance.entries(tmp_path, ORG)
    assert found["North"] == provenance.Entry("list.md, line 2")
    assert found["South"].values["scope"] == {"source": "contract.md, line 4", "grade": "A"}
    assert provenance.held(tmp_path, ORG) == {
        "North": "list.md, line 2",
        "South": "plan.md, line 9",
    }
    provenance.write_entries(tmp_path, ORG, found)
    written = json.loads((tmp_path / "provenance" / "actual-organization.json").read_text())
    assert written["North"] == "list.md, line 2" and written["South"]["grade"] == "B"


def test_a_grade_written_raises_a_lower_one_and_never_lowers_a_higher(tmp_path: Path) -> None:
    provenance.write(tmp_path, ORG, {"North": "a.md, line 1"}, {"North": "D"})
    provenance.write(tmp_path, ORG, {"North": "a.md, line 1"}, {"North": "B"})
    assert provenance.entries(tmp_path, ORG)["North"].grade == "B"
    provenance.write(tmp_path, ORG, {"North": "b.md, line 3"}, {"North": "D"})
    kept = provenance.entries(tmp_path, ORG)["North"]
    assert (kept.source, kept.grade) == ("b.md, line 3", "B")


def started(tmp_path: Path) -> Path:
    folder = tmp_path / "workspace"
    arguments = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf")]
    arguments += ["--name", "local", "--network", "unclassified"]
    assert cli.main([*arguments, "--server", "127.0.0.1", "--database", "CM"]) == 0
    return folder


def workbook(tmp_path: Path, folder: Path) -> Path:
    book = tmp_path / "records.xlsx"
    arguments = ["--workspace", str(folder), "workbooks", "write", "--types", ORG]
    assert cli.main([*arguments, "--out", str(book)]) == 0
    return book


def filled(book: Path, sheet_rows: dict[str, list[list[xlsx.Value]]]) -> None:
    sheets = xlsx.read(book)
    for sheet in sheets:
        for row in sheet_rows.get(sheet.name, []):
            sheet.rows.append(row)
    xlsx.write(book, sheets)


def row_of(book: Path, sheet: str, values: dict[str, xlsx.Value]) -> list[xlsx.Value]:
    heads = next(s for s in xlsx.read(book) if s.name == sheet).rows[0]
    return [values.get(str(h)) for h in heads]


def test_a_workbook_s_grades_and_evidence_are_taken_in_and_written_out_again(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = workbook(tmp_path, folder)
    filled(
        book,
        {
            ORG: [
                row_of(
                    book,
                    ORG,
                    {"Name": "Planning Team", "scope": "routes", "Source": "plan.md", "Grade": "b"},
                ),
                row_of(book, ORG, {"Name": "Route Office", "Source": "list.md"}),
            ],
            "Evidence": [
                [
                    ORG,
                    "planning team",
                    "scope",
                    "Contract, section 3",
                    "A",
                    "the CM Lead",
                    "2026-11-03",
                ]
            ],
        },
    )
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    data = folder / "model" / "data"
    held = provenance.entries(data, ORG)
    assert held["Planning Team"].grade == "B"
    assert held["Planning Team"].values == {
        "scope": {
            "source": "Contract, section 3",
            "grade": "A",
            "by": "the CM Lead",
            "date": "2026-11-03",
        }
    }
    assert held["Route Office"] == provenance.Entry("list.md")
    again = tmp_path / "again.xlsx"
    arguments = ["--workspace", str(folder), "workbooks", "write", "--types", ORG]
    assert cli.main([*arguments, "--out", str(again)]) == 0
    sheets = {s.name: s for s in xlsx.read(again)}
    heads = [str(h) for h in sheets[ORG].rows[0]]
    row = next(r for r in sheets[ORG].rows[2:] if r[0] == "Planning Team")
    assert row[heads.index("Grade")] == "B"
    assert sheets["Evidence"].rows[2][:5] == [
        ORG,
        "Planning Team",
        "scope",
        "Contract, section 3",
        "A",
    ]
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(again)]) == 0
    assert "Wrote 0 data files" in capsys.readouterr().out
    assert cli.main(["--workspace", str(folder), "records", "check", "--grades"]) == 0
    assert f"{ORG}: B 1, none 1" in capsys.readouterr().out


def test_a_grade_or_an_evidence_row_amiss_is_a_fault_and_nothing_is_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = workbook(tmp_path, folder)
    filled(
        book,
        {
            ORG: [row_of(book, ORG, {"Name": "Planning Team", "Grade": "E"})],
            "Evidence": [
                [ORG, "Ghost", "scope", "x", "A"],
                [ORG, "Planning Team", "colour", "x", "A"],
                [ORG, "Planning Team", "scope", "x", "Z"],
            ],
        },
    )
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 2
    out = capsys.readouterr().out
    assert "Grade: E is not A, B, C, or D" in out
    assert "Evidence sheet, row 3: no Actual Organization Ghost" in out
    assert "Evidence sheet, row 4: Actual Organization has no attribute colour" in out
    assert "Evidence sheet, row 5, Grade: Z is not A, B, C, or D" in out
    written = folder / "model" / "data" / "actual-organization.json"
    assert not written.exists() or "Planning" not in written.read_text()


def settle(held: str, given: str, now: object = "South") -> object:
    from cmdbkit import model
    from cmdbkit.workbooks import intake

    uaf = model.load(ROOT / "schema" / "uaf")
    returned = intake.Returned(records=[{"Name": "Planning Team", "location": now}])
    return intake.merged(
        uaf,
        ORG,
        [{"Name": "Planning Team", "location": "North"}],
        returned,
        held_grade=lambda *_: held,
        given_grade=lambda *_: given,
    )


def test_a_higher_grade_replaces_a_lower_is_left_out_and_the_same_or_none_is_a_mark() -> None:
    higher = settle("B", "A")
    assert higher.records[0]["location"] == "South"  # type: ignore[attr-defined]
    assert [s.returned_grade for s in higher.replaced] == ["A"]  # type: ignore[attr-defined]
    lower = settle("B", "D")
    assert lower.records[0]["location"] == "North"  # type: ignore[attr-defined]
    assert [s.returned for s in lower.left] == ["South"]  # type: ignore[attr-defined]
    for held, given in (("B", "B"), ("", "A"), ("B", "")):
        same = settle(held, given)
        assert len(same.marks) == 1 and not same.replaced  # type: ignore[attr-defined]
    cleared = settle("D", "A", None)
    assert len(cleared.marks) == 1  # type: ignore[attr-defined]


def test_a_team_s_higher_graded_row_replaces_a_draft_s_value_with_its_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    data = folder / "model" / "data"
    (data / "actual-organization.json").write_text(
        json.dumps([{"Name": "Planning Team", "scope": "maps"}]), encoding="utf-8"
    )
    provenance.write(data, ORG, {"Planning Team": "plan.md, line 3"}, {"Planning Team": "D"})
    book = workbook(tmp_path, folder)
    sheets = xlsx.read(book)
    sheet = next(s for s in sheets if s.name == ORG)
    heads = [str(h) for h in sheet.rows[0]]
    row = sheet.rows[2]
    row += [None] * (len(heads) - len(row))
    row[heads.index("scope")] = "routes"
    row[heads.index("Source")] = "Contract, section 3"
    row[heads.index("Grade")] = "A"
    xlsx.write(book, sheets)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    out = capsys.readouterr().out
    assert (
        "Actual Organization Planning Team: scope: replaced 'maps' (grade D) with 'routes' "
        "(grade A) from the workbook" in out
    )
    assert json.loads((data / "actual-organization.json").read_text())[0]["scope"] == "routes"
    entry = provenance.entries(data, ORG)["Planning Team"]
    assert entry.grade == "A"
    assert entry.values["scope"] == {"source": "Contract, section 3", "grade": "A"}
    row[heads.index("scope")] = "maps again"
    row[heads.index("Grade")] = "D"
    xlsx.write(book, sheets)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    out = capsys.readouterr().out
    assert "scope: kept 'routes' (grade A); left out 'maps again' (grade D)" in out
    assert json.loads((data / "actual-organization.json").read_text())[0]["scope"] == "routes"


def test_a_row_s_source_and_grade_are_kept_under_the_name_the_record_has(tmp_path: Path) -> None:
    folder = started(tmp_path)
    data = folder / "model" / "data"
    (data / "actual-organization.json").write_text(
        json.dumps([{"Name": "North Site"}]), encoding="utf-8"
    )
    book = workbook(tmp_path, folder)
    sheets = xlsx.read(book)
    sheet = next(s for s in sheets if s.name == ORG)
    sheet.rows[2] = row_of(book, ORG, {"Name": "north site", "Source": "list.md", "Grade": "B"})
    xlsx.write(book, sheets)
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    assert json.loads((data / "provenance" / "actual-organization.json").read_text()) == {
        "North Site": {"source": "list.md", "grade": "B"}
    }
