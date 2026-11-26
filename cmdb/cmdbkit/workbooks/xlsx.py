"""A workbook's sheets to and from the zip of XML parts an .xlsx file is."""

import datetime
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree
from xml.sax.saxutils import escape, quoteattr

Value = str | int | float | bool | None
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RELATIONS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"m": MAIN}
NOT_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")
HEADER, NOTE, TEXT = 1, 2, 3

SPREADSHEET = "application/vnd.openxmlformats-officedocument.spreadsheetml"
CONTENT_TYPES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="{SPREADSHEET}.sheet.main+xml"/>
<Override PartName="/xl/styles.xml" ContentType="{SPREADSHEET}.styles+xml"/>
{{sheets}}
</Types>"""
SHEET_TYPE = (
    '<Override PartName="/xl/worksheets/sheet{n}.xml" '
    f'ContentType="{SPREADSHEET}.worksheet+xml"/>'
)
ROOT_RELATIONS = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="{PACKAGE}">
<Relationship Id="rId1" Type="{RELATIONS}/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""
STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="{MAIN}">
<fonts count="3"><font><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="11"/><name val="Calibri"/></font>
<font><i/><sz val="10"/><color rgb="FF595959"/><name val="Calibri"/></font></fonts>
<fills count="2"><fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill></fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1" applyAlignment="1">
<alignment wrapText="1" vertical="top"/></xf>
<xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""


@dataclass(frozen=True)
class Sheet:
    """One sheet: its name, its rows of values, and how it is shown.

    `styles` gives a row's style by its index from 0: `HEADER` bold, `NOTE` small and wrapped.
    `lists` gives a column from 1, its first and last row, and the range its values come from.
    `texts` gives the columns from 1 formatted as text, so what a person types stays as typed.
    """

    name: str
    rows: list[list[Value]]
    hidden: bool = False
    frozen_rows: int = 0
    frozen_columns: int = 0
    lists: tuple[tuple[int, int, int, str], ...] = ()
    widths: tuple[float, ...] = ()
    styles: tuple[int, ...] = ()
    texts: tuple[int, ...] = ()


def column_letter(index: int) -> str:
    """Return a column's letters, `A` for 1."""
    letters = ""
    while index:
        index, rest = divmod(index - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def column_index(letters: str) -> int:
    """Return a column's index from 1, from its letters."""
    index = 0
    for letter in letters:
        index = index * 26 + ord(letter) - 64
    return index


def cell(reference: str, value: Value, style: int) -> str:
    """Return one cell's XML."""
    styled = f' s="{style}"' if style else ""
    if isinstance(value, bool):
        return f'<c r="{reference}"{styled} t="b"><v>{int(value)}</v></c>'
    if isinstance(value, int | float):
        return f'<c r="{reference}"{styled}><v>{value}</v></c>'
    text = escape(NOT_XML.sub("", str(value)))
    return (
        f'<c r="{reference}"{styled} t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'
    )


def view_of(sheet: Sheet) -> str:
    """Return the sheet's view, with its frozen rows and columns."""
    if not (sheet.frozen_rows or sheet.frozen_columns):
        return '<sheetViews><sheetView workbookViewId="0"/></sheetViews>'
    split = (f' xSplit="{sheet.frozen_columns}"' if sheet.frozen_columns else "") + (
        f' ySplit="{sheet.frozen_rows}"' if sheet.frozen_rows else ""
    )
    corner = f"{column_letter(sheet.frozen_columns + 1)}{sheet.frozen_rows + 1}"
    pane = (
        "bottomRight"
        if sheet.frozen_rows and sheet.frozen_columns
        else "bottomLeft"
        if sheet.frozen_rows
        else "topRight"
    )
    return (
        f'<sheetViews><sheetView workbookViewId="0"><pane{split} topLeftCell="{corner}" '
        f'activePane="{pane}" state="frozen"/><selection pane="{pane}"/></sheetView>'
        "</sheetViews>"
    )


def sheet_xml(sheet: Sheet) -> str:
    """Return a sheet's XML part."""
    rows = []
    for number, values in enumerate(sheet.rows, start=1):
        style = sheet.styles[number - 1] if number - 1 < len(sheet.styles) else 0
        cells = "".join(
            cell(
                f"{column_letter(i)}{number}",
                v,
                style or (TEXT if i in sheet.texts else 0),
            )
            for i, v in enumerate(values, start=1)
            if v is not None
        )
        rows.append(f'<row r="{number}">{cells}</row>')
    columns = "".join(
        f'<col min="{i}" max="{i}" width="{w}" customWidth="1"'
        + (f' style="{TEXT}"/>' if i in sheet.texts else "/>")
        for i, w in enumerate(sheet.widths, start=1)
    )
    lists = "".join(
        f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" '
        f'sqref="{column_letter(c)}{first}:{column_letter(c)}{last}">'
        f"<formula1>{escape(source)}</formula1></dataValidation>"
        for c, first, last, source in sheet.lists
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<worksheet xmlns="{MAIN}">{view_of(sheet)}'
        + (f"<cols>{columns}</cols>" if columns else "")
        + f"<sheetData>{''.join(rows)}</sheetData>"
        + (
            f'<dataValidations count="{len(sheet.lists)}">{lists}</dataValidations>'
            if sheet.lists
            else ""
        )
        + '<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" '
        'footer="0.3"/></worksheet>'
    )


def write(path: Path, sheets: list[Sheet]) -> None:
    """Write sheets as an `.xlsx` file."""
    listed = "".join(
        f'<sheet name={quoteattr(s.name)} sheetId="{n}"'
        + (' state="veryHidden"' if s.hidden else "")
        + f' r:id="rId{n}"/>'
        for n, s in enumerate(sheets, start=1)
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<workbook xmlns="{MAIN}" xmlns:r="{RELATIONS}">'
        f"<sheets>{listed}</sheets></workbook>"
    )
    relations = "".join(
        f'<Relationship Id="rId{n}" Type="{RELATIONS}/worksheet" Target="worksheets/sheet{n}.xml"/>'
        for n in range(1, len(sheets) + 1)
    )
    styles_id = len(sheets) + 1
    relations += (
        f'<Relationship Id="rId{styles_id}" Type="{RELATIONS}/styles" Target="styles.xml"/>'
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as book:
        book.writestr(
            "[Content_Types].xml",
            CONTENT_TYPES.format(
                sheets="\n".join(SHEET_TYPE.format(n=n) for n in range(1, len(sheets) + 1))
            ),
        )
        book.writestr("_rels/.rels", ROOT_RELATIONS)
        book.writestr("xl/workbook.xml", workbook)
        book.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{PACKAGE}">{relations}</Relationships>',
        )
        book.writestr("xl/styles.xml", STYLES)
        for n, sheet in enumerate(sheets, start=1):
            book.writestr(f"xl/worksheets/sheet{n}.xml", sheet_xml(sheet))


def text_of(element: ElementTree.Element) -> str:
    """Return the text of a string item, its runs joined."""
    return "".join(t.text or "" for t in element.iter(f"{{{MAIN}}}t"))


def number(text: str) -> int | float:
    """Return a cell's number, whole where it has no fraction."""
    found = float(text)
    return (
        int(found) if found.is_integer() and "." not in text and "E" not in text.upper() else found
    )


DATE_FORMATS = frozenset({14, 15, 16, 17, 22, 27, 30, 36, 45, 46, 47, 50, 57})
DAY_ONE = datetime.datetime(1899, 12, 30)
DAY_ONE_1904 = datetime.datetime(1904, 1, 1)


def is_date_format(code: str) -> bool:
    """Return whether a number format's code shows a day, its quoted text and brackets left out."""
    bare = re.sub(r'"[^"]*"|\\.|\[[^\]]*\]', "", code).lower()
    return bool(re.search(r"[dy]", bare)) or bool(re.search(r"m.*[dy]|[dy].*m", bare))


def date_styles(book: zipfile.ZipFile) -> frozenset[int]:
    """Return the indexes of the cell styles whose number format shows a day."""
    if "xl/styles.xml" not in book.namelist():
        return frozenset()
    root = ElementTree.fromstring(book.read("xl/styles.xml"))
    custom = {
        int(f.get("numFmtId", "0")): f.get("formatCode", "")
        for f in root.iterfind("m:numFmts/m:numFmt", NS)
    }
    found = set()
    for index, xf in enumerate(root.iterfind("m:cellXfs/m:xf", NS)):
        code = int(xf.get("numFmtId", "0"))
        if code in DATE_FORMATS or (code in custom and is_date_format(custom[code])):
            found.add(index)
    return frozenset(found)


def day_of(serial: float, from_1904: bool) -> str:
    """Return a date cell's serial as its day, and its minute where it has a time."""
    moment = (DAY_ONE_1904 if from_1904 else DAY_ONE) + datetime.timedelta(days=serial)
    minute = round((serial % 1) * 1440)
    if minute == 0:
        return moment.strftime("%Y-%m-%d")
    moment = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    return (moment + datetime.timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def value_of(
    found: ElementTree.Element,
    shared: list[str],
    dates: frozenset[int] = frozenset(),
    from_1904: bool = False,
) -> Value:
    """Return one cell's value by its type, a number in a date format as its day."""
    kind = found.get("t", "n")
    if kind == "inlineStr":
        inline = found.find("m:is", NS)
        return text_of(inline) if inline is not None else ""
    raw = found.findtext("m:v", default=None, namespaces=NS)
    if raw is None:
        return None
    if kind == "s":
        return shared[int(raw)]
    if kind == "b":
        return raw == "1"
    if kind == "e":
        return None
    if kind in ("str", "d"):
        return raw
    if int(found.get("s", "0")) in dates:
        return day_of(float(raw), from_1904)
    return number(raw)


def rows_of(
    part: bytes,
    shared: list[str],
    dates: frozenset[int] = frozenset(),
    from_1904: bool = False,
) -> list[list[Value]]:
    """Return a sheet part's rows, each as wide as its last cell."""
    found: list[list[Value]] = []
    for row in ElementTree.fromstring(part).iterfind("m:sheetData/m:row", NS):
        number_of_row = int(row.get("r", len(found) + 1))
        while len(found) < number_of_row:
            found.append([])
        values: list[Value] = []
        for found_cell in row.iterfind("m:c", NS):
            reference = found_cell.get("r")
            index = column_index(re.sub(r"\d", "", reference)) if reference else len(values) + 1
            values += [None] * (index - 1 - len(values))
            values.append(value_of(found_cell, shared, dates, from_1904))
        found[number_of_row - 1] = values
    return found


def read(path: Path) -> list[Sheet]:
    """Return each sheet's name, whether it is hidden, and its rows of values."""
    with zipfile.ZipFile(path) as book:
        names = set(book.namelist())
        shared = (
            [
                text_of(item)
                for item in ElementTree.fromstring(book.read("xl/sharedStrings.xml")).iterfind(
                    "m:si", NS
                )
            ]
            if "xl/sharedStrings.xml" in names
            else []
        )
        dates = date_styles(book)
        settings = ElementTree.fromstring(book.read("xl/workbook.xml")).find("m:workbookPr", NS)
        from_1904 = settings is not None and settings.get("date1904", "0") in ("1", "true")
        targets = {
            r.get("Id"): r.get("Target", "")
            for r in ElementTree.fromstring(book.read("xl/_rels/workbook.xml.rels")).iterfind(
                f"{{{PACKAGE}}}Relationship"
            )
        }
        found = []
        for listed in ElementTree.fromstring(book.read("xl/workbook.xml")).iterfind(
            "m:sheets/m:sheet", NS
        ):
            target = targets[listed.get(f"{{{RELATIONS}}}id")]
            part = (
                target.lstrip("/") if target.startswith("/") else str(PurePosixPath("xl", target))
            )
            found.append(
                Sheet(
                    listed.get("name", ""),
                    rows_of(book.read(part), shared, dates, from_1904),
                    hidden=listed.get("state", "visible") != "visible",
                )
            )
    return found
