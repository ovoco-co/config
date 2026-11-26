import zipfile
from pathlib import Path
from xml.etree import ElementTree

from cmdbkit.workbooks import xlsx

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def test_sheets_written_read_back_with_their_text_numbers_flags_and_hidden_sheet(
    tmp_path: Path,
) -> None:
    path = tmp_path / "book.xlsx"
    xlsx.write(
        path,
        [
            xlsx.Sheet(
                "Part",
                [
                    ["Name", "count", "shared"],
                    ["P1 <&>", 3, True],
                    ["  spaced ", 2.5, False],
                    [None, None, "x"],
                ],
                frozen_rows=2,
            ),
            xlsx.Sheet("_Lookups", [["Status"], ["Active"]], hidden=True),
        ],
    )
    found = xlsx.read(path)
    assert [(s.name, s.hidden) for s in found] == [("Part", False), ("_Lookups", True)]
    assert found[0].rows == [
        ["Name", "count", "shared"],
        ["P1 <&>", 3, True],
        ["  spaced ", 2.5, False],
        [None, None, "x"],
    ]


def test_shared_text_as_excel_saves_it_reads_as_the_text(tmp_path: Path) -> None:
    path = tmp_path / "saved.xlsx"
    xlsx.write(path, [xlsx.Sheet("Part", [["placeholder"]])])
    with zipfile.ZipFile(path) as book:
        parts = {name: book.read(name) for name in book.namelist()}
    parts["xl/sharedStrings.xml"] = (
        f'<sst xmlns="{MAIN}"><si><t>Name</t></si><si><r><t>Rich </t></r><r><t>text</t></r></si>'
        "</sst>"
    ).encode()
    parts["xl/worksheets/sheet1.xml"] = (
        f'<worksheet xmlns="{MAIN}"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c>'
        '<c r="C1" t="s"><v>1</v></c></row><row r="3"><c r="B3"><v>45944</v></c></row>'
        "</sheetData></worksheet>"
    ).encode()
    with zipfile.ZipFile(path, "w") as book:
        for name, content in parts.items():
            book.writestr(name, content)
    assert xlsx.read(path)[0].rows == [["Name", None, "Rich text"], [], [None, 45944]]


def test_a_column_s_letters_run_a_to_z_then_aa() -> None:
    assert [xlsx.column_letter(i) for i in (1, 26, 27, 52, 703)] == ["A", "Z", "AA", "AZ", "AAA"]


def test_the_parts_are_the_ones_excel_needs_each_well_formed_with_the_list_s_range(
    tmp_path: Path,
) -> None:
    path = tmp_path / "book.xlsx"
    xlsx.write(
        path,
        [
            xlsx.Sheet(
                "Part",
                [["Name", "status"], ["P1", "Active"]],
                frozen_rows=2,
                frozen_columns=1,
                lists=((2, 3, 500, "'_Lookups'!$A$2:$A$3"),),
            ),
            xlsx.Sheet("_Lookups", [["Status"], ["Active"], ["Retired"]], hidden=True),
        ],
    )
    with zipfile.ZipFile(path) as book:
        names = set(book.namelist())
        for name in names:
            ElementTree.fromstring(book.read(name))
        sheet = book.read("xl/worksheets/sheet1.xml").decode()
        workbook = book.read("xl/workbook.xml").decode()
    assert {
        "[Content_Types].xml",
        "_rels/.rels",
        "xl/workbook.xml",
        "xl/_rels/workbook.xml.rels",
        "xl/styles.xml",
        "xl/worksheets/sheet1.xml",
        "xl/worksheets/sheet2.xml",
    } <= names
    assert 'sqref="B3:B500"' in sheet and "<formula1>'_Lookups'!$A$2:$A$3</formula1>" in sheet
    assert 'state="frozen"' in sheet and 'topLeftCell="B3"' in sheet
    assert 'state="veryHidden"' in workbook


def test_a_text_column_is_formatted_as_text_so_a_typed_version_stays_as_typed(
    tmp_path: Path,
) -> None:
    path = tmp_path / "book.xlsx"
    xlsx.write(path, [xlsx.Sheet("Part", [["Name", "count"]], widths=(20.0, 20.0), texts=(1,))])
    with zipfile.ZipFile(path) as book:
        sheet = book.read("xl/worksheets/sheet1.xml").decode()
        styles = ElementTree.fromstring(book.read("xl/styles.xml"))
    formats = styles.findall(f"{{{MAIN}}}cellXfs/{{{MAIN}}}xf")
    assert formats[xlsx.TEXT].get("numFmtId") == "49"
    assert f'<col min="1" max="1" width="20.0" customWidth="1" style="{xlsx.TEXT}"/>' in sheet
    assert '<col min="2" max="2" width="20.0" customWidth="1"/>' in sheet


def test_a_written_value_in_a_text_column_carries_the_text_style_itself(tmp_path: Path) -> None:
    path = tmp_path / "book.xlsx"
    sheet = xlsx.Sheet(
        "Version",
        [["Name", "count"], ["notes", "notes"], ["8.10", 3]],
        styles=(xlsx.HEADER, xlsx.NOTE),
        texts=(1,),
    )
    xlsx.write(path, [sheet])
    with zipfile.ZipFile(path) as book:
        part = book.read("xl/worksheets/sheet1.xml").decode()
    assert f'<c r="A3" s="{xlsx.TEXT}" t="inlineStr">' in part
    assert '<c r="B3"><v>3</v></c>' in part
    assert f'<c r="A1" s="{xlsx.HEADER}"' in part
