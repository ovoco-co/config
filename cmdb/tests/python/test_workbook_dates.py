"""A workbook's date cells read as days, not as the serial numbers the file stores."""

import zipfile
from pathlib import Path

from cmdbkit.sources import text
from cmdbkit.workbooks import xlsx

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RELS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"


def book(path: Path, cells: str, formats: str = "", date1904: bool = False) -> Path:
    """Write a workbook of one sheet whose styles give 0 general, 1 m/d/yyyy, 2 a custom day."""
    pr = '<workbookPr date1904="1"/>' if date1904 else ""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="{MAIN}" xmlns:r="{RELS}">{pr}'
            '<sheets><sheet name="Log" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        z.writestr(
            "xl/_rels/workbook.xml.rels",
            f'<Relationships xmlns="{PACKAGE}"><Relationship Id="rId1"'
            ' Type="x" Target="worksheets/sheet1.xml"/></Relationships>',
        )
        z.writestr(
            "xl/styles.xml",
            f'<styleSheet xmlns="{MAIN}"><numFmts count="2">'
            '<numFmt numFmtId="164" formatCode="[$-409]d\\-mmm\\-yy;@"/>'
            '<numFmt numFmtId="165" formatCode="0.00"/>'
            f'{formats}</numFmts><cellXfs><xf numFmtId="0"/><xf numFmtId="14"/>'
            '<xf numFmtId="164"/><xf numFmtId="165"/><xf numFmtId="22"/></cellXfs></styleSheet>',
        )
        z.writestr(
            "xl/worksheets/sheet1.xml",
            f'<worksheet xmlns="{MAIN}"><sheetData><row r="1">{cells}</row>'
            "</sheetData></worksheet>",
        )
    return path


def test_a_cell_in_a_date_format_reads_as_its_day(tmp_path: Path) -> None:
    path = book(
        tmp_path / "log.xlsx", '<c r="A1" s="1"><v>45670</v></c><c r="B1" s="2"><v>44562</v></c>'
    )
    assert xlsx.read(path)[0].rows[0] == ["2025-01-13", "2022-01-01"]


def test_a_number_in_a_number_format_stays_a_number(tmp_path: Path) -> None:
    path = book(
        tmp_path / "log.xlsx", '<c r="A1" s="0"><v>136458</v></c><c r="B1" s="3"><v>2.5</v></c>'
    )
    assert xlsx.read(path)[0].rows[0] == [136458, 2.5]


def test_a_date_with_a_time_reads_as_its_day_and_minute(tmp_path: Path) -> None:
    path = book(tmp_path / "log.xlsx", '<c r="A1" s="4"><v>45670.5</v></c>')
    assert xlsx.read(path)[0].rows[0] == ["2025-01-13 12:00"]


def test_a_workbook_counting_from_1904_reads_its_days(tmp_path: Path) -> None:
    path = book(tmp_path / "log.xlsx", '<c r="A1" s="1"><v>44208</v></c>', date1904=True)
    assert xlsx.read(path)[0].rows[0] == ["2025-01-13"]


def test_the_text_of_a_workbook_shows_its_days(tmp_path: Path) -> None:
    path = book(tmp_path / "log.xlsx", '<c r="A1" s="1"><v>45670</v></c>')
    assert "2025-01-13" in "\n".join(text.workbook_lines(path))
