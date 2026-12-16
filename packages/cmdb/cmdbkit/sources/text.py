"""Each source file as numbered lines of text, its tables as table rows."""

import csv
import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from cmdbkit.sources import exports
from cmdbkit.workbooks import xlsx

FOLDER = "text"
WIDTH = 6
GAP = "  "
AS_IS = (".md", ".txt", ".markdown")
WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{WORD}}}"
HEADING_ROW_LOOK = 10
# A backslash before a punctuation mark, which a Markdown table reads as an escape.
ESCAPE = re.compile(r"\\(?=[!-/:-@\[-`{-~])")


def numbered(lines: list[str]) -> str:
    """Return the lines, each led by its number, as the text file holds them."""
    return "".join(f"{n:>{WIDTH}}{GAP}{line}\n" for n, line in enumerate(lines, start=1))


def unnumbered(text: str) -> list[str]:
    """Return a text file's lines without their numbers, the first line at index 0."""
    return [line[WIDTH + len(GAP) :] for line in text.splitlines()]


def cell(value: object) -> str:
    """Return a value as one table cell: on one line, its bars and its escapes escaped."""
    text = "" if value is None else str(value)
    if isinstance(value, float) and value.is_integer():
        text = str(int(value))
    return ESCAPE.sub(r"\\\\", " ".join(text.split())).replace("|", "\\|")


def table_row(cells: list[object]) -> str:
    """Return the cells as one Markdown table row."""
    return "| " + " | ".join(cell(c) for c in cells) + " |"


def table(rows: list[list[object]]) -> list[str]:
    """Return rows as a Markdown table, the first row its headings."""
    width = max(len(r) for r in rows)
    padded = [[*r, *[None] * (width - len(r))] for r in rows]
    return [table_row(padded[0]), "|" + " --- |" * width, *(table_row(r) for r in padded[1:])]


def filled(row: list[object]) -> int:
    """Return how many cells of a row hold something."""
    return sum(1 for c in row if cell(c))


def sheet_lines(name: str, rows: list[list[object]]) -> list[str]:
    """Return a sheet as a heading line, the lines above its headings, and its table."""
    kept = [r for r in rows if filled(r)]
    if not kept:
        return [f"## Sheet {name}", "", "(empty)", ""]
    look = kept[:HEADING_ROW_LOOK]
    widest = max(filled(r) for r in look)
    first = next(i for i, r in enumerate(look) if filled(r) == widest)
    above = [" ".join(cell(c) for c in r if cell(c)) for r in kept[:first]]
    last = max(max((i for i, c in enumerate(r) if cell(c)), default=0) for r in kept) + 1
    return [f"## Sheet {name}", "", *above, *table([r[:last] for r in kept[first:]]), ""]


def workbook_lines(path: Path) -> list[str]:
    """Return each visible sheet of a workbook as lines."""
    lines: list[str] = []
    for sheet in xlsx.read(path):
        if not sheet.hidden:
            lines += sheet_lines(sheet.name, [list(r) for r in sheet.rows])
    return lines


def csv_lines(path: Path) -> list[str]:
    """Return a CSV file's rows as a table."""
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    rows: list[list[object]] = [list(r) for r in csv.reader(io.StringIO(text)) if any(r)]
    return table(rows) if rows else []


def words_of(element: ElementTree.Element) -> str:
    """Return a Word paragraph's text, a tab or a break as a space."""
    parts = []
    for node in element.iter():
        if node.tag == f"{W}t":
            parts.append(node.text or "")
        elif node.tag in (f"{W}tab", f"{W}br", f"{W}cr"):
            parts.append(" ")
    return "".join(parts)


def paragraph_line(paragraph: ElementTree.Element) -> str:
    """Return a paragraph as a line, a heading led by its marks."""
    style = paragraph.find(f"{W}pPr/{W}pStyle")
    name = (style.get(f"{W}val", "") if style is not None else "").lower()
    text = words_of(paragraph).strip()
    level = name.removeprefix("heading")
    if text and name.startswith("heading") and level.isdigit():
        return "#" * min(int(level), 6) + " " + text
    return text


def word_lines(path: Path) -> list[str]:
    """Return a Word file's paragraphs and tables, in the order the file has them."""
    with zipfile.ZipFile(path) as book:
        body = ElementTree.fromstring(book.read("word/document.xml")).find(f"{W}body")
    lines: list[str] = []
    for element in [] if body is None else list(body):
        if element.tag == f"{W}p":
            lines.append(paragraph_line(element))
        elif element.tag == f"{W}tbl":
            rows: list[list[object]] = [
                [
                    " ".join(words_of(p).strip() for p in c.iter(f"{W}p")).strip()
                    for c in row.iter(f"{W}tc")
                ]
                for row in element.iter(f"{W}tr")
            ]
            if rows and any(r for r in rows):
                lines += ["", *table([r or [""] for r in rows]), ""]
    return lines


def lines_of(path: Path) -> list[str] | None:
    """Return a source file's lines, or none where the kit does not read its kind."""
    kind = path.suffix.lower()
    if kind in AS_IS:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    if kind == ".csv":
        return csv_lines(path)
    if kind in (".xlsx", ".xlsm"):
        return workbook_lines(path)
    if kind == ".docx":
        return word_lines(path)
    if kind == ".json":
        title, rows = exports.table_of(path.read_text(encoding="utf-8-sig"))
        return [f"# {title}", "", *(table(rows) if len(rows) > 1 else [])]
    return None


PICTURES = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff")
SAVE_AS = (".pdf", ".doc", ".pptx", ".ppt", ".xls", ".rtf")


def why_not(path: Path) -> str:
    """Return why the kit leaves a file unread, and what to do with it."""
    kind = path.suffix.lower()
    if kind in PICTURES:
        return "a picture; the kit reads no text from it"
    if kind in SAVE_AS:
        return "save it as a Word file, a workbook, or text, and run the command again"
    return "the kit does not read this kind of file"


def text_name(relative: Path) -> Path:
    """Return the text file's path, under the text folder, for a source file's path."""
    return relative.with_name(relative.name + ".txt")


def source_of(text_path: Path) -> Path:
    """Return the source file's path for a text file's path, both under their folders."""
    return text_path.with_name(text_path.name.removesuffix(".txt"))
