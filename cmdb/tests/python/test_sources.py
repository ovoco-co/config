import dataclasses
import json
import zipfile
from pathlib import Path

import pytest
from toml_text import toml_string

from cmdbkit import cli, model
from cmdbkit.settings import Refused
from cmdbkit.sources import cited, dates, maps, rows, tables, text
from cmdbkit.workbooks import xlsx

ROOT = Path(__file__).resolve().parents[2]
UAF = model.load(ROOT / "schema" / "uaf")
REQUEST = "EXPC Change Request"
FORM = """# A request to the Change Board

| Field | Value |
|---|---|
| Formal Number | CR-0101 |
| Alternate ID | ALT-17 |
| CR Date | 14/May/25 |
| Board Date | 20/May/25 |
| Disposition | Approved |
"""
REGISTER = """# Document numbers

| **Doc Number** | **Description** | Notes | |
|---|---|---|---|
| DOC-0120 | Plan\\_A<br>first | kept | |
| DOC-0122 | Plan B | | |
"""


def test_a_date_in_each_form_the_files_use_is_read_as_its_day() -> None:
    assert dates.day("14/May/25") == "2025-05-14"
    assert dates.day("17 Mar 2025") == "2025-03-17"
    assert dates.day("May 14, 2025") == "2025-05-14"
    assert dates.day("10/31/2016") == "2016-10-31"
    assert dates.day("2026-04-10") == "2026-04-10"
    assert dates.day("2020-08") is None
    assert dates.day("31/31/2016") is None
    assert dates.days_in("visit scheduled (24 Aug 26) and again 9/1/2026") == [
        "2026-08-24",
        "2026-09-01",
    ]


def test_the_text_numbers_each_line_and_reads_back_without_the_numbers() -> None:
    lines = ["# Title", "", "| a | b |"]
    written = text.numbered(lines)
    assert written.splitlines()[0] == "     1  # Title"
    assert text.unnumbered(written) == lines


def test_a_csv_is_written_as_a_table_and_a_bar_in_a_cell_is_escaped(tmp_path: Path) -> None:
    path = tmp_path / "sites.csv"
    path.write_text("Site,System\nNorth Site,T4|T5\n", encoding="utf-8")
    assert text.lines_of(path) == ["| Site | System |", "| --- | --- |", "| North Site | T4\\|T5 |"]


def test_a_cell_s_backslashes_are_read_back_from_the_text_as_the_file_has_them(
    tmp_path: Path,
) -> None:
    path = tmp_path / "installs.csv"
    path.write_text(
        "Name,Folder,Account,Share\n"
        "Tool,C:\\Program Files\\Tool,CORP\\svc_tool,\\\\server\\share\n"
        "Archive,C:\\_old\\[2019],x\\|y,z\n",
        encoding="utf-8",
    )
    [table] = tables.tables_in("installs.csv", text.lines_of(path) or [])
    assert [values for _, values in table.rows] == [
        {
            "Name": "Tool",
            "Folder": "C:\\Program Files\\Tool",
            "Account": "CORP\\svc_tool",
            "Share": "\\\\server\\share",
        },
        {"Name": "Archive", "Folder": "C:\\_old\\[2019]", "Account": "x\\|y", "Share": "z"},
    ]


def test_a_sheet_s_headings_are_its_widest_row_and_the_rows_above_are_lines(
    tmp_path: Path,
) -> None:
    path = tmp_path / "book.xlsx"
    xlsx.write(
        path,
        [
            xlsx.Sheet("Sites", [["Site list, June"], [], ["Site", "System"], ["North", 4.0]]),
            xlsx.Sheet("Hidden", [["x"]], hidden=True),
        ],
    )
    assert text.lines_of(path) == [
        "## Sheet Sites",
        "",
        "Site list, June",
        "| Site | System |",
        "| --- | --- |",
        "| North | 4 |",
        "",
    ]


def word_file(path: Path) -> Path:
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = (
        f'<w:document xmlns:w="{w}"><w:body>'
        '<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>Scope</w:t></w:r></w:p>'
        "<w:p><w:r><w:t>The plan</w:t></w:r><w:r><w:tab/><w:t>covers it.</w:t></w:r></w:p>"
        "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Site</w:t></w:r></w:p></w:tc></w:tr>"
        "<w:tr><w:tc><w:p><w:r><w:t>North</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
        "</w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w") as book:
        book.writestr("word/document.xml", body)
    return path


def test_a_word_file_gives_its_headings_paragraphs_and_tables_in_order(tmp_path: Path) -> None:
    assert text.lines_of(word_file(tmp_path / "plan.docx")) == [
        "## Scope",
        "The plan covers it.",
        "",
        "| Site |",
        "| --- |",
        "| North |",
        "",
    ]


def test_a_file_the_kit_does_not_read_says_why(tmp_path: Path) -> None:
    assert text.lines_of(tmp_path / "screen.jpeg") is None
    assert "picture" in text.why_not(Path("screen.jpeg"))
    assert "save it as" in text.why_not(Path("help.pdf"))


def test_a_table_s_cells_lose_their_marks_and_a_blank_last_column_is_dropped() -> None:
    [table] = tables.tables_in("register.md", REGISTER.splitlines())
    assert table.kind == tables.ROWS
    assert table.line == 3
    assert table.headings == ["Doc Number", "Description", "Notes"]
    assert table.rows[0] == (
        [5],
        {"Doc Number": "DOC-0120", "Description": "Plan_A\nfirst", "Notes": "kept"},
    )


def test_a_blank_heading_is_named_for_its_column_and_a_repeat_is_numbered() -> None:
    assert tables.named(["", "Notes", "notes", "Notes"]) == [
        "Column 1",
        "Notes",
        "notes (2)",
        "Notes (3)",
    ]


def test_a_field_and_value_table_is_one_form_each_field_on_its_line() -> None:
    [form] = tables.tables_in("CR-0101.md", FORM.splitlines())
    assert form.kind == tables.FORM_KIND
    assert form.headings[:2] == ["Formal Number", "Alternate ID"]
    lines, values = form.rows[0]
    assert lines == [5, 6, 7, 8, 9]
    assert values["CR Date"] == "14/May/25"


def test_tables_of_one_heading_share_a_layout_and_forms_of_mostly_one_field_set_share_one() -> None:
    other = FORM.replace("| Alternate ID | ALT-17 |\n", "| Board Priority | 4 |\n")
    found = [
        *tables.tables_in("a.md", REGISTER.splitlines()),
        *tables.tables_in("b.md", REGISTER.splitlines()),
        *tables.tables_in("c.md", FORM.splitlines()),
        *tables.tables_in("d.md", other.splitlines()),
    ]
    layouts = tables.layouts_of(found)
    assert [(s.id, s.kind, len(s.tables)) for s in layouts] == [
        ("L1", "rows", 2),
        ("L2", "form", 2),
    ]
    assert "Board Priority" in layouts[1].headings and "Alternate ID" in layouts[1].headings


def test_a_heading_matches_an_attribute_of_the_same_words_short_forms_written_out() -> None:
    assert maps.matches("Doc Number", "documentNumber")
    assert maps.matches("Release Date", "releaseDate")
    assert not maps.matches("Status Date", "status")


def test_the_kit_proposes_the_type_whose_attributes_the_most_headings_name() -> None:
    form = FORM.replace("| Formal Number |", "| TCR Number |").replace(
        "| CR Date |", "| Raised Date |"
    )
    [layout] = tables.layouts_of(tables.tables_in("a.md", form.splitlines()))
    proposed = maps.proposed(UAF, layout, ["Actual Organization", REQUEST])
    assert {r.type for r in proposed} == {REQUEST}
    assert proposed[0] == maps.Row("L1", REQUEST, "Name", "")
    taken = {r.attribute: r.source for r in proposed if r.source}
    assert taken == {
        "tcrNumber": "{TCR Number}",
        "raisedDate": "{Raised Date}",
        "disposition": "{Disposition}",
    }


def test_a_from_with_a_blank_heading_gives_nothing() -> None:
    assert maps.filled("{Site} {System}", {"Site": "North", "System": "T4"}) == "North T4"
    assert maps.filled("{Site} {System}", {"Site": "North", "System": ""}) == ""
    assert maps.filled("Change Board", {}) == "Change Board"


def layouts_of(*texts: tuple[str, str]) -> list[tables.Layout]:
    return tables.layouts_of(
        [t for name, body in texts for t in tables.tables_in(name, body.splitlines())]
    )


def listed(layouts: list[tables.Layout]) -> dict[str, tuple[str, ...]]:
    return {s.id: (s.kind, *s.headings) for s in layouts}


def test_a_map_row_naming_what_is_not_there_is_refused_with_the_closest() -> None:
    layouts = layouts_of(("a.md", FORM))
    for row, said in [
        (maps.Row("L9", REQUEST, "Name", "x"), "no layout L9"),
        (
            maps.Row("L1", "EXPC Change Requests", "Name", "x"),
            "the closest are EXPC Change Request",
        ),
        (maps.Row("L1", REQUEST, "raisedOn", "x"), "raisedDate"),
        (maps.Row("L1", REQUEST, "Name", "{Formal Numbr}"), "the closest are Formal Number"),
    ]:
        with pytest.raises(Refused, match=said):
            rows.checked(UAF, listed(layouts), [row])


def test_rows_make_one_record_a_name_with_its_days_and_cite_only_the_fields_used() -> None:
    other = FORM.replace("Approved", "Future Candidate").replace("ALT-17", "ALT-18")
    layouts = layouts_of(("a.md", FORM), ("b.md", other))
    group = [
        maps.Row("L1", REQUEST, "Name", "{Formal Number}"),
        maps.Row("L1", REQUEST, "raisedDate", "{CR Date}"),
        maps.Row("L1", REQUEST, "disposition", "{Disposition}"),
        maps.Row("L1", REQUEST, "reviewMeeting", "Change Board"),
    ]
    made = rows.made(UAF, layouts, listed(layouts), group)[REQUEST]
    assert made.records == [
        {
            "Name": "CR-0101",
            "raisedDate": "2025-05-14",
            "disposition": "Approved",
            "reviewMeeting": "Change Board",
        }
    ]
    assert made.differ == [
        "EXPC Change Request CR-0101: disposition: kept 'Approved'; "
        "b.md, line 5 gives 'Future Candidate'"
    ]
    assert rows.cite(made.lines["cr-0101"]) == "a.md, lines 5, 7, 9; b.md, lines 5, 7, 9"


def test_a_cite_finds_its_lines_and_a_csv_row_counts_its_heading_as_row_1(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "text"
    (folder / "sub").mkdir(parents=True)
    (folder / "sub" / "list.csv.txt").write_text(
        text.numbered(["| Site |", "| --- |", "| North |", "| South |"]), encoding="utf-8"
    )
    texts = cited.Texts.of(folder)
    found = cited.cited(texts, "list.csv, row 2; gone.md, line 1")
    assert found.lines == 1 and "north" in found.words and "south" not in found.words
    assert found.missing == ["gone.md"]
    assert cited.cited(texts, "sub/list.csv, lines 3-4").words >= {"north", "south"}


def test_a_value_is_on_its_lines_when_each_word_is_or_its_day_is() -> None:
    found = cited.Cited(words={"north", "site", "t4"}, days={"2025-05-14"}, lines=1)
    assert cited.on_lines("North Site T4", found)
    assert cited.on_lines("2025-05-14", found)
    assert not cited.on_lines("South Site", found)
    assert cited.on_lines(True, found)
    assert cited.values_of({"Name": "A", "description": "x", "parts": ["B", "C"]}) == [
        ("Name", "A"),
        ("parts", "B"),
        ("parts", "C"),
    ]


def workspace(folder: Path) -> Path:
    (folder / "trial" / "files" / "crs").mkdir(parents=True)
    (folder / "trial" / "files" / "crs" / "CR-0101.md").write_text(FORM, encoding="utf-8")
    (folder / "trial" / "files" / "register.md").write_text(REGISTER, encoding="utf-8")
    (folder / "trial" / "files" / "screen.jpeg").write_bytes(b"\xff\xd8")
    (folder / "settings.toml").write_text(f"""
[workspace]
name = "local"
network = "unclassified"

[database]
server = "127.0.0.1"
port = 1
name = "CM"
user = "cmdbkit"

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
""")
    return folder


def run(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), "trial", *words])


def mapped(folder: Path, map_rows: list[list[xlsx.Value]]) -> None:
    path = folder / "trial" / maps.FILE
    sheets = [
        dataclasses.replace(s, rows=[s.rows[0], *map_rows]) if s.name == maps.MAP else s
        for s in xlsx.read(path)
    ]
    xlsx.write(path, sheets)


def test_text_tables_rows_and_check_take_a_form_into_the_trial_s_data(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    out = capsys.readouterr().out
    assert "screen.jpeg: not read; a picture" in out
    assert "Wrote 2 files in trial" in out
    assert (folder / "trial" / "text" / "crs" / "CR-0101.md.txt").is_file()
    assert run(folder, "tables", "--types", REQUEST, "Information") == 0
    assert "Found 2 tables of 2 layouts" in capsys.readouterr().out
    assert run(folder, "tables", "--types", REQUEST) == 2
    assert "your map is in it" in capsys.readouterr().err
    form = next(r[0] for r in xlsx.read(folder / "trial" / maps.FILE)[1].rows if r[1] == "form")
    mapped(
        folder,
        [
            [form, REQUEST, "Name", "{Formal Number}"],
            [form, REQUEST, "raisedDate", "{CR Date}"],
            [form, REQUEST, "originatingIdentifier", "{Alternate ID}"],
            [form, REQUEST, "reviewMeeting", "Change Board"],
        ],
    )
    assert run(folder, "rows") == 0
    assert "EXPC Change Request: added 1, filled 0 blanks" in capsys.readouterr().out
    data = folder / "trial" / "data"
    assert json.loads((data / "expc-change-request.json").read_text())[0]["raisedDate"] == (
        "2025-05-14"
    )
    assert json.loads((data / "provenance" / "expc-change-request.json").read_text()) == {
        "CR-0101": "crs/CR-0101.md, lines 1, 5, 6, 7"
    }
    assert run(folder, "check") == 0
    assert "Checked 4 values: 0 not on their lines" in capsys.readouterr().out
    assert run(folder, "rows") == 0
    assert "added 0, filled 0 blanks" in capsys.readouterr().out
    drafted = json.loads((data / "expc-change-request.json").read_text())
    drafted[0]["disposition"] = "Closed"
    (data / "expc-change-request.json").write_text(json.dumps(drafted), encoding="utf-8")
    assert run(folder, "check") == 1
    assert "CR-0101: disposition 'Closed' is not on crs/CR-0101.md, lines 1, 5, 6, 7" in (
        capsys.readouterr().out
    )


def test_the_commands_refuse_without_the_folder_or_file_they_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "tables", "--types", REQUEST) == 2
    assert run(folder, "rows") == 2
    assert run(folder, "check") == 2
    err = capsys.readouterr().err
    assert "run cmdb trial text" in err and "run cmdb trial tables" in err


def test_a_record_s_evidence_is_its_numbered_lines_and_the_attributes_not_on_them(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "text"
    folder.mkdir()
    (folder / "a.md.txt").write_text(
        text.numbered(["North Site T4", "", "Planner b412"]), encoding="utf-8"
    )
    texts = cited.Texts.of(folder)
    records = [
        {"Name": "North Site T4", "enclave": "Test Network", "description": "x"},
        {"Name": "Unsourced"},
    ]
    assert cited.evidence_of(texts, records, {"North Site T4": "a.md, lines 1-3"}) == {
        "North Site T4": ("1: North Site T4\n3: Planner b412", "enclave")
    }
    assert cited.line_texts(texts, "a.md, line 1; gone.md, line 2") == "1: North Site T4"


def test_a_workbook_from_the_trial_shows_each_row_s_lines_and_reads_back_unchanged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    data = folder / "trial" / "data"
    (data / "provenance").mkdir(parents=True)
    (data / "expc-change-request.json").write_text(
        json.dumps(
            [
                {"Name": "CR-0101", "tcrNumber": "CR-0101"},
                {"Name": "CR-0102", "disposition": "Closed"},
            ]
        ),
        encoding="utf-8",
    )
    (data / "provenance" / "expc-change-request.json").write_text(
        json.dumps({"CR-0101": "crs/CR-0101.md, line 5", "CR-0102": "crs/CR-0101.md, line 9"}),
        encoding="utf-8",
    )
    book = tmp_path / "book.xlsx"
    words = ["--workspace", str(folder), "workbooks", "write", "--types", REQUEST]
    assert cli.main([*words, "--from", str(data), "--out", str(book)]) == 0
    sheet = next(s for s in xlsx.read(book) if s.name == REQUEST)
    heads = [str(h) for h in sheet.rows[0]]
    assert heads[-5:] == ["Source", "Grade", "Lines", "Check", "Note to CM"]
    lines, check = heads.index("Lines"), heads.index("Check")
    assert [r[0] for r in sheet.rows[2:]] == ["CR-0102", "CR-0101"]
    assert sheet.rows[2][check] == "Name; disposition"
    assert sheet.rows[3][lines] == "5: | Formal Number | CR-0101 |"
    capsys.readouterr()
    read = ["--workspace", str(folder), "workbooks", "read", str(book), "--into", str(data)]
    assert cli.main([*read, "--dry-run"]) == 0
    assert "Would write 0 data files" in capsys.readouterr().out


def test_a_source_keeps_other_files_and_takes_the_lines_of_files_read_again() -> None:
    assert rows.files_of("a.md, line 3; b\\c.md, lines 1, 2") == ["a.md", "b/c.md"]
    assert rows.files_of("from the answers") == []
    assert (
        rows.refreshed("a.md, line 3; plan.md, line 9", "a.md, line 5", {"a.md"})
        == "plan.md, line 9; a.md, line 5"
    )
    assert rows.refreshed(None, "a.md, line 5", {"a.md"}) == "a.md, line 5"


def test_a_record_its_files_no_longer_give_is_dropped_and_one_from_elsewhere_is_not() -> None:
    found = rows.Made(lines={"north": [("hosts.csv", 2)]}, read={"hosts.csv"})
    held = {
        "North": "hosts.csv, line 2",
        "South": "hosts.csv, line 3",
        "East": "hosts.csv, line 4; plan.md, line 9",
        "West": "typed by the CM Lead",
    }
    assert rows.dropped(held, found) == ["South"]


def test_rows_on_an_export_saved_again_adds_the_new_and_lists_the_one_gone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    files_folder = folder / "trial" / "files"
    (files_folder / "hosts.csv").write_text(
        "Host,Notes\nplanner-01,a\nplanner-02,b\n", encoding="utf-8"
    )
    assert run(folder, "text") == 0
    assert run(folder, "tables", "--types", "Actual Organization") == 0
    layout = next(
        r[0] for r in xlsx.read(folder / "trial" / maps.FILE)[1].rows if r[6:7] == ["Host"]
    )
    mapped(folder, [[layout, "Actual Organization", "Name", "{Host}"]])
    assert run(folder, "rows") == 0
    (files_folder / "hosts.csv").write_text(
        "Host,Notes\nplanner-01,a\nplanner-03,c\n", encoding="utf-8"
    )
    assert run(folder, "text") == 0
    capsys.readouterr()
    assert run(folder, "rows") == 0
    out = capsys.readouterr().out
    assert "Actual Organization: added 1, filled 0 blanks, 1 no longer in their files" in out
    assert "Actual Organization planner-02: no longer in hosts.csv; left in trial\\data" in out
    data = folder / "trial" / "data"
    names = [r["Name"] for r in json.loads((data / "actual-organization.json").read_text())]
    assert names == ["planner-01", "planner-02", "planner-03"]
    sources = json.loads((data / "provenance" / "actual-organization.json").read_text())
    assert sources["planner-03"] == "hosts.csv, line 4"


def test_a_layout_s_grade_goes_to_each_record_made_from_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    assert run(folder, "tables", "--types", REQUEST) == 0
    path = folder / "trial" / maps.FILE
    form = next(r[0] for r in xlsx.read(path)[1].rows if r[1] == "form")
    mapped(folder, [[form, REQUEST, "Name", "{Formal Number}"]])

    def graded(grade: str) -> None:
        sheets = xlsx.read(path)
        layouts = sheets[1]
        column = layouts.rows[0].index("Grade")
        for row in layouts.rows[1:]:
            if row[0] == form:
                row[column] = grade
        xlsx.write(path, sheets)

    graded("Q")
    assert run(folder, "rows") == 2
    assert "grades not A, B, C, or D" in capsys.readouterr().err
    graded("a")
    assert run(folder, "rows") == 0
    sources = folder / "trial" / "data" / "provenance" / "expc-change-request.json"
    assert json.loads(sources.read_text())["CR-0101"]["grade"] == "A"


def test_rows_of_a_higher_graded_layout_replace_a_draft_s_value(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    data = folder / "trial" / "data"
    (data / "provenance").mkdir(parents=True)
    (data / "expc-change-request.json").write_text(
        json.dumps([{"Name": "CR-0101", "disposition": "Closed"}]), encoding="utf-8"
    )
    from cmdbkit.workbooks import provenance

    provenance.write(data, REQUEST, {"CR-0101": "crs/CR-0101.md, line 9"}, {"CR-0101": "D"})
    assert run(folder, "tables", "--types", REQUEST) == 0
    path = folder / "trial" / maps.FILE
    form = next(r[0] for r in xlsx.read(path)[1].rows if r[1] == "form")
    mapped(
        folder,
        [
            [form, REQUEST, "Name", "{Formal Number}"],
            [form, REQUEST, "disposition", "{Disposition}"],
        ],
    )
    sheets = xlsx.read(path)
    column = sheets[1].rows[0].index("Grade")
    for row in sheets[1].rows[1:]:
        if row[0] == form:
            row[column] = "A"
    xlsx.write(path, sheets)
    capsys.readouterr()
    assert run(folder, "rows") == 0
    out = capsys.readouterr().out
    assert (
        "disposition: replaced 'Closed' (grade D) with 'Approved' (grade A) from the tables" in out
    )
    assert json.loads((data / "expc-change-request.json").read_text())[0]["disposition"] == (
        "Approved"
    )
    entry = provenance.entries(data, REQUEST)["CR-0101"]
    assert entry.grade == "A" and entry.values["disposition"]["grade"] == "A"


def test_rows_keep_a_table_row_s_lines_under_the_name_the_record_has(tmp_path: Path) -> None:
    folder = workspace(tmp_path)
    (folder / "trial" / "files" / "hosts.csv").write_text(
        "Host,Notes\nPLANNER-01,a\n", encoding="utf-8"
    )
    data = folder / "trial" / "data"
    (data / "provenance").mkdir(parents=True)
    (data / "actual-organization.json").write_text(
        json.dumps([{"Name": "planner-01"}]), encoding="utf-8"
    )
    held = data / "provenance" / "actual-organization.json"
    held.write_text(json.dumps({"planner-01": "typed by the CM Lead"}), encoding="utf-8")
    assert run(folder, "text") == 0
    assert run(folder, "tables", "--types", "Actual Organization") == 0
    layout = next(
        r[0] for r in xlsx.read(folder / "trial" / maps.FILE)[1].rows if r[6:7] == ["Host"]
    )
    mapped(folder, [[layout, "Actual Organization", "Name", "{Host}"]])
    assert run(folder, "rows") == 0
    assert json.loads(held.read_text()) == {"planner-01": "typed by the CM Lead; hosts.csv, line 3"}


def test_a_layouts_row_with_an_identifier_alone_is_a_layout_with_no_heading(
    tmp_path: Path,
) -> None:
    path = tmp_path / maps.FILE
    xlsx.write(
        path,
        [
            xlsx.Sheet(maps.MAP, [[*maps.MAP_HEADS]]),
            xlsx.Sheet(maps.LAYOUTS, [[*maps.LAYOUT_HEADS], ["L1", "rows"], ["L2"]]),
        ],
    )
    assert maps.read(path) == ({"L1": ("rows",), "L2": ("",)}, [])


def test_identity_values_the_name_runs_together_are_on_the_lines_the_name_is_on(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    trial = folder / "trial"
    (trial / "text").mkdir(parents=True, exist_ok=True)
    (trial / "text" / "did.md.txt").write_text(
        text.numbered(["DATA ITEM DESCRIPTION", "Number: DI-IPSC-81433A"]), encoding="utf-8"
    )
    data = trial / "data"
    (data / "provenance").mkdir(parents=True)
    record = {"Name": "DI-IPSC-81433A", "didNumber": "DI-IPSC-81433", "revision": "A"}
    (data / "data-item-description.json").write_text(json.dumps([record]), encoding="utf-8")
    (data / "provenance" / "data-item-description.json").write_text(
        json.dumps({"DI-IPSC-81433A": "did.md, lines 1, 2"}), encoding="utf-8"
    )
    assert run(folder, "check") == 0
    assert "Checked 3 values: 0 not on their lines" in capsys.readouterr().out
    record["revision"] = "B"
    (data / "data-item-description.json").write_text(json.dumps([record]), encoding="utf-8")
    assert run(folder, "check") == 1
    out = capsys.readouterr().out
    assert "revision 'B' is not on did.md" in out
    assert "didNumber" in out


def test_a_reference_that_names_its_type_first_is_on_the_lines_its_name_is_on(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    trial = folder / "trial"
    (trial / "text").mkdir(parents=True, exist_ok=True)
    (trial / "text" / "list.md.txt").write_text(
        text.numbered(["| Software | Version |", "| MDS | 6.0.0.0 |"]), encoding="utf-8"
    )
    data = trial / "data"
    (data / "provenance").mkdir(parents=True)
    record = {"Name": "MDS 6.0.0.0", "of": "Software: MDS", "versionNumber": "6.0.0.0"}
    (data / "version.json").write_text(json.dumps([record]), encoding="utf-8")
    (data / "provenance" / "version.json").write_text(
        json.dumps({"MDS 6.0.0.0": "list.md, line 2"}), encoding="utf-8"
    )
    assert run(folder, "check") == 0
    assert "Checked 3 values: 0 not on their lines" in capsys.readouterr().out
    record["of"] = "Software: GIS"
    (data / "version.json").write_text(json.dumps([record]), encoding="utf-8")
    assert run(folder, "check") == 1
    assert "of 'Software: GIS' is not on list.md" in capsys.readouterr().out
