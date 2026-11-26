"""The tables workbook: each layout of table, and the map from its headings to records."""

import difflib
import functools
import re
from dataclasses import dataclass
from pathlib import Path

from cmdbkit.model import Model
from cmdbkit.sources.tables import Layout
from cmdbkit.workbooks import xlsx
from cmdbkit.workbooks.layout import LIST_ROWS
from cmdbkit.workbooks.provenance import GRADES
from cmdbkit.workbooks.xlsx import HEADER, Sheet, Value

FILE = "tables.xlsx"
LAYOUTS, MAP, TYPES = "Layouts", "Map", "_Types"
GRADE, HEADINGS = "Grade", "Headings"
LAYOUT_HEADS: list[Value] = ["Layout", "Kind", "Tables", "Rows", "First table", GRADE, HEADINGS]
MAP_HEADS: list[Value] = ["Layout", "Type", "Attribute", "From", "Samples"]
NAME = "Name"
REFERENCE = re.compile(r"\{([^{}]+)\}")
SAMPLES = 3
LEAST = 2
CLOSE = 0.88
SAME_WORD = {
    "doc": "document",
    "docs": "document",
    "no": "number",
    "num": "number",
    "nbr": "number",
    "desc": "description",
    "rev": "revision",
    "qty": "quantity",
    "ver": "version",
    "dept": "department",
    "org": "organization",
    "id": "identifier",
}
NAMES = ({"name"}, {"title"})
COMMON = frozenset(
    frozenset({w})
    for w in ("description", "status", "version", "notes", "type", "project", "title", "date")
)


@functools.cache
def words(text: str) -> frozenset[str]:
    """Return a heading's or an attribute's words, lower case, the short forms written out."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
    found = re.findall(r"[a-z0-9]+", spaced.lower())
    return frozenset(SAME_WORD.get(w, w) for w in found if w not in ("the", "of", "a"))


@functools.cache
def matches(heading: str, attribute: str) -> bool:
    """Return whether a heading names an attribute: the same words, or nearly the same."""
    said, kept = words(heading), words(attribute)
    if not said:
        return False
    if said == kept:
        return True
    return (
        difflib.SequenceMatcher(None, " ".join(sorted(said)), " ".join(sorted(kept))).ratio()
        >= CLOSE
    )


def name_heading(layout: Layout, type_name: str) -> str | None:
    """Return the heading that likely gives a type's Name, or none."""
    for heading in layout.headings:
        said = words(heading)
        if said in NAMES or said == words(type_name):
            return heading
    return None


@dataclass(frozen=True)
class Row:
    """One row of the map: a layout, a type, an attribute, and where its value comes from."""

    layout: str
    type: str
    attribute: str
    source: str


def matched(model: Model, layout: Layout, type_name: str) -> dict[str, str]:
    """Return each attribute of a type a heading of the layout names, each heading used once.

    A heading with the same words as an attribute takes it before one nearly the same.
    """
    found: dict[str, str] = {}
    used: set[str] = set()
    for exact in (True, False):
        for attribute in model.attributes[type_name]:
            if attribute in found:
                continue
            for heading in layout.headings:
                if heading in used:
                    continue
                if (words(heading) == words(attribute)) if exact else matches(heading, attribute):
                    found[attribute] = heading
                    used.add(heading)
                    break
    return found


def proposed(model: Model, layout: Layout, types: list[str]) -> list[Row]:
    """Return the map rows the kit proposes for a layout: the type matching the most headings.

    A type is proposed where two or more headings name its attributes, one of them more than a
    word many types have, such as status or description.
    """
    best: str | None = None
    best_found: dict[str, str] = {}
    for type_name in types:
        found = matched(model, layout, type_name)
        telling = [a for a in found if words(a) not in COMMON]
        if len(found) >= LEAST and telling and len(found) > len(best_found):
            best, best_found = type_name, found
    if best is None:
        return []
    name = name_heading(layout, best)
    rows = [Row(layout.id, best, NAME, f"{{{name}}}" if name else "")]
    return rows + [
        Row(layout.id, best, a, f"{{{best_found[a]}}}" if a in best_found else "")
        for a in model.attributes[best]
    ]


def filled(template: str, values: dict[str, str]) -> str:
    """Return a From with each heading's value in place, or nothing where one is blank."""
    found = {}
    for heading in REFERENCE.findall(template):
        value = values.get(heading, "").strip()
        if not value:
            return ""
        found[heading] = value
    return REFERENCE.sub(lambda m: found[m.group(1)], template).strip()


def samples(layout: Layout, template: str) -> str:
    """Return the first values a From gives on the layout's rows."""
    found: list[str] = []
    for table in layout.tables:
        for _, values in table.rows:
            value = filled(template, values).replace("\n", "; ")
            if value and value not in found:
                found.append(value)
            if len(found) == SAMPLES:
                return " / ".join(found)
    return " / ".join(found)


def first_of(layout: Layout) -> str:
    """Return the first table of a layout as its file and line."""
    return f"{layout.tables[0].file}, line {layout.tables[0].line}"


def write(path: Path, model: Model, layouts: list[Layout], types: list[str]) -> list[Row]:
    """Write the tables workbook with the kit's proposed map, and return the map rows."""
    layout_rows: list[list[Value]] = [[*LAYOUT_HEADS]] + [
        [s.id, s.kind, len(s.tables), s.rows(), first_of(s), None, *s.headings] for s in layouts
    ]
    rows = [r for s in layouts for r in proposed(model, s, types)]
    by_id = {s.id: s for s in layouts}
    map_rows: list[list[Value]] = [[*MAP_HEADS]] + [
        [
            r.layout,
            r.type,
            r.attribute,
            r.source,
            samples(by_id[r.layout], r.source) if r.source else None,
        ]
        for r in rows
    ]
    names = sorted(model.types())
    listed: list[list[Value]] = [
        [t, GRADES[i] if i < len(GRADES) else None] for i, t in enumerate(names)
    ]
    xlsx.write(
        path,
        [
            Sheet(
                MAP,
                map_rows,
                frozen_rows=1,
                lists=((2, 2, LIST_ROWS, f"'{TYPES}'!$A$1:$A${len(listed)}"),),
                widths=(8, 28, 24, 32, 60),
                styles=(HEADER,),
            ),
            Sheet(
                LAYOUTS,
                layout_rows,
                frozen_rows=1,
                lists=((6, 2, LIST_ROWS, f"'{TYPES}'!$B$1:$B${len(GRADES)}"),),
                widths=(8, 8, 8, 8, 48, 8),
                styles=(HEADER,),
            ),
            Sheet(TYPES, listed, hidden=True),
        ],
    )
    return rows


def text_of(value: Value) -> str:
    """Return a cell as text."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def heading_column(sheet: Sheet) -> int:
    """Return the column where a Layouts sheet's headings start, from its first row."""
    heads = [text_of(c) for c in (sheet.rows[0] if sheet.rows else [])]
    return heads.index(HEADINGS) if HEADINGS in heads else 5


def grades_of(path: Path) -> dict[str, str]:
    """Return the grade the Layouts sheet gives each layout, where it gives one."""
    sheet = next((s for s in xlsx.read(path) if s.name == LAYOUTS), None)
    if sheet is None or not sheet.rows:
        return {}
    heads = [text_of(c) for c in sheet.rows[0]]
    if GRADE not in heads:
        return {}
    column = heads.index(GRADE)
    return {
        text_of(r[0]): text_of(r[column]).upper()
        for r in sheet.rows[1:]
        if r and text_of(r[0]) and column < len(r) and text_of(r[column])
    }


def read(path: Path) -> tuple[dict[str, tuple[str, ...]], list[Row]]:
    """Return the workbook's layouts, each as its kind and headings, and its filled map rows."""
    sheets = {s.name: s for s in xlsx.read(path)}
    if LAYOUTS not in sheets or MAP not in sheets:
        raise ValueError(f"{path}: no {LAYOUTS} and {MAP} sheets")
    start = heading_column(sheets[LAYOUTS])
    layouts = {
        text_of(r[0]): (
            text_of(r[1] if len(r) > 1 else None),
            *(text_of(c) for c in r[start:] if text_of(c)),
        )
        for r in sheets[LAYOUTS].rows[1:]
        if r and text_of(r[0])
    }
    rows = []
    for r in sheets[MAP].rows[1:]:
        cells = [text_of(r[i]) if i < len(r) else "" for i in range(4)]
        if cells[0] and cells[1] and cells[2] and cells[3]:
            rows.append(Row(*cells))
    return layouts, rows
