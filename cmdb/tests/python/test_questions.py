import json
from pathlib import Path

import pytest

from cmdbkit import cli, model
from cmdbkit.workbooks import provenance, questions, xlsx

ROOT = Path(__file__).resolve().parents[2]
UAF = model.load(ROOT / "schema" / "uaf")
ORG = "Actual Organization"


def test_a_required_empty_value_and_a_codex_question_are_asked_and_a_closed_one_is_not() -> None:
    records = {
        "Version": [{"Name": "Product X 8.0.0"}, {"Name": "Product X 8.0.1"}],
        ORG: [{"Name": "Planning Team"}, {"Name": "Route Office", "location": "North Site"}],
    }
    entries = {
        "Version": {
            "Product X 8.0.1": provenance.Entry(
                "notes.md", values={"versionNumber": {"source": "not known"}}
            )
        }
    }
    given = [
        questions.Question(ORG, "planning team", "location", "Where is it?", "plan.md, line 3"),
        questions.Question(ORG, "Route Office", "location", "Where is it?"),
        questions.Question(ORG, "Ghost", "location", "Where is it?"),
    ]
    found = questions.asked(UAF, records, entries, given)
    assert [(q.type, q.name, q.attribute) for q in found] == [
        ("Version", "Product X 8.0.0", "versionNumber"),
        (ORG, "planning team", "location"),
    ]
    assert found[0].question.startswith("versionNumber is required and empty: ")
    assert found[1].looked == "plan.md, line 3"


def test_the_answers_are_the_rows_with_an_answer_and_none_closes_one() -> None:
    sheet = questions.sheet_of([])
    rows = [
        *sheet.rows,
        ["Version", "A", "versionNumber", "q", "", "8.0.0", "notes", "Lee", "2026-11-03"],
        ["Version", "B", "versionNumber", "q", "", "Not known"],
        ["Version", "C", "versionNumber", "q"],
    ]
    answered, left_open = questions.answers_of(rows)
    assert [a.answer for a in answered] == ["8.0.0", "Not known"]
    assert [a.closes() for a in answered] == [False, True]
    assert left_open == 1


def started(tmp_path: Path) -> Path:
    folder = tmp_path / "workspace"
    arguments = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf")]
    arguments += ["--name", "local", "--network", "unclassified"]
    assert cli.main([*arguments, "--server", "127.0.0.1", "--database", "CM"]) == 0
    return folder


def workbook(tmp_path: Path, folder: Path, name: str, *extra: str) -> Path:
    book = tmp_path / name
    arguments = ["--workspace", str(folder), "workbooks", "write", "--types", "Version", ORG]
    assert cli.main([*arguments, *extra, "--out", str(book)]) == 0
    return book


def answered(book: Path, answers: dict[str, list[str]]) -> None:
    sheets = xlsx.read(book)
    sheet = next(s for s in sheets if s.name == questions.SHEET)
    for row in sheet.rows[2:]:
        if str(row[1]) in answers:
            row += [None] * (len(questions.HEADS) - len(row))
            row[5 : 5 + len(answers[str(row[1])])] = answers[str(row[1])]
    xlsx.write(book, sheets)


def test_an_answer_fills_the_value_at_grade_c_and_none_closes_the_question(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    trial_data = folder / "trial" / "data"
    trial_data.mkdir(parents=True)
    (trial_data / "actual-organization.json").write_text(
        json.dumps([{"Name": "Planning Team"}, {"Name": "Route Office"}]), encoding="utf-8"
    )
    questions.keep(
        folder / "trial",
        [
            questions.Question(ORG, "Planning Team", "scope", "What does it do?"),
            questions.Question(ORG, "Route Office", "scope", "What does it do?"),
        ],
    )
    book = workbook(tmp_path, folder, "first.xlsx", "--from", str(trial_data))
    asked = next(s for s in xlsx.read(book) if s.name == questions.SHEET).rows[2:]
    assert [r[1] for r in asked] == ["Planning Team", "Route Office"]
    answered(
        book,
        {
            "Planning Team": ["Route planning", "the team lead", "Lee", "2026-11-03"],
            "Route Office": ["none", "", "Lee"],
        },
    )
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    assert "Questions: 1 answered, 1 closed, 0 left open" in capsys.readouterr().out
    data = folder / "model" / "data"
    held_records = {
        r["Name"]: r for r in json.loads((data / "actual-organization.json").read_text())
    }
    assert held_records["Planning Team"]["scope"] == "Route planning"
    assert "scope" not in held_records["Route Office"]
    held = provenance.entries(data, ORG)
    assert held["Planning Team"].values["scope"] == {
        "source": "the team lead",
        "grade": "C",
        "by": "Lee",
        "date": "2026-11-03",
    }
    assert held["Route Office"].values["scope"] == {"source": "not known", "by": "Lee"}
    again = workbook(tmp_path, folder, "again.xlsx", "--from", str(trial_data))
    assert next(s for s in xlsx.read(again) if s.name == questions.SHEET).rows[2:] == []


def test_a_question_row_naming_what_is_not_there_is_a_fault(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = workbook(tmp_path, folder, "first.xlsx")
    sheets = xlsx.read(book)
    sheet = next(s for s in sheets if s.name == questions.SHEET)
    sheet.rows.append(["Version", "Ghost", "versionNumber", "q", "", "1.0"])
    xlsx.write(book, sheets)
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 2
    assert "Questions sheet, row 3: no Version Ghost" in capsys.readouterr().out


def test_codex_s_questions_are_kept_from_its_answer_and_asked_in_the_workbook(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    (folder / "trial" / "files").mkdir(parents=True, exist_ok=True)
    (folder / "trial" / "files" / "plan.md").write_text(
        "# Plan\n\nThe Planning Team plans routes.\n", encoding="utf-8"
    )
    assert cli.main(["--workspace", str(folder), "trial", "text"]) == 0
    answers = folder / "trial" / "answers"
    answers.mkdir(parents=True)
    (answers / "plan.md.json").write_text(
        json.dumps(
            {
                ORG: [{"Name": "Planning Team", "lines": [3]}],
                "questions": [
                    {
                        "type": ORG,
                        "name": "Planning Team",
                        "attribute": "location",
                        "question": "Where is the Planning Team based?",
                        "lines": [3],
                    },
                    {"type": ORG, "name": "Planning Team", "attribute": "colour"},
                ],
            }
        ),
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "trial", "take", "plan.md"]) == 1
    out = capsys.readouterr().out
    assert "Kept 1 question for the workbook in trial\\questions.json" in out
    assert "Refused: question Actual Organization Planning Team colour" in out
    trial_data = folder / "trial" / "data"
    book = workbook(tmp_path, folder, "trial.xlsx", "--from", str(trial_data))
    asked = next(s for s in xlsx.read(book) if s.name == questions.SHEET).rows[2:]
    assert [r[:5] for r in asked] == [
        [ORG, "Planning Team", "location", "Where is the Planning Team based?", "plan.md, lines 3"]
    ]
