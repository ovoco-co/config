"""Records made from the tables by the map, with the lines each came from."""

import difflib
from dataclasses import dataclass, field
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records.files import Record
from cmdbkit.settings import Refused
from cmdbkit.sources import cited, dates
from cmdbkit.sources.maps import NAME, REFERENCE, Row, filled
from cmdbkit.sources.tables import FORM_KIND, Layout
from cmdbkit.tables.plan import kind_of
from cmdbkit.workbooks.intake import natural, value_of
from cmdbkit.workbooks.provenance import GRADES


@dataclass
class Made:
    """A type's records from the tables, each Name's lines, and what the rows left out."""

    records: list[Record] = field(default_factory=list)
    lines: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    differ: list[str] = field(default_factory=list)
    unnamed: int = 0
    read: set[str] = field(default_factory=set)
    grades: dict[str, str] = field(default_factory=dict)


def closest(word: str, among: list[str]) -> str:
    """Return a hint naming the closest of the words, or nothing."""
    near = difflib.get_close_matches(word, among, n=3)
    return f"; the closest are {', '.join(near)}" if near else ""


def checked(model: Model, layouts: dict[str, tuple[str, ...]], rows: list[Row]) -> None:
    """Refuse a map row naming a layout, a type, an attribute, or a heading there is not."""
    types = model.types()
    for row in rows:
        where = f"Map, {row.layout} {row.type} {row.attribute}"
        if row.layout not in layouts:
            raise Refused(f"{where}: no layout {row.layout} on the Layouts sheet")
        if row.type not in types:
            raise Refused(f"{where}: no type {row.type}{closest(row.type, types)}")
        attributes = [NAME, *model.attributes[row.type]]
        if row.attribute not in attributes:
            raise Refused(
                f"{where}: {row.type} has no attribute {row.attribute}"
                f"{closest(row.attribute, attributes)}"
            )
        headings = list(layouts[row.layout][1:])
        for heading in REFERENCE.findall(row.source):
            if heading not in headings:
                raise Refused(
                    f"{where}: {row.layout} has no heading {heading}{closest(heading, headings)}"
                )


def unnamed_groups(rows: list[Row]) -> list[Row]:
    """Return the map rows of each layout and type with no Name row: the kit makes none of them."""
    named = {(r.layout, r.type) for r in rows if r.attribute == NAME}
    return [r for r in rows if (r.layout, r.type) not in named]


def value(kind: str | None, text: str) -> Any:
    """Return a value as its attribute keeps it: a day for a date, a list for references."""
    if kind == "date":
        return dates.day(text) or text
    if kind == "references":
        return [p.strip() for p in text.replace("\n", ";").split(";") if p.strip()]
    return value_of(kind, " ".join(text.split()))


def made(
    model: Model,
    found_layouts: list[Layout],
    listed: dict[str, tuple[str, ...]],
    rows: list[Row],
    texts: cited.Texts | None = None,
    grades: dict[str, str] | None = None,
) -> dict[str, Made]:
    """Return each mapped type's records from the rows of its layouts' tables.

    A record takes the highest grade of the layouts that give it.

    A layout on the Layouts sheet is found again in the text by its kind and headings, so the
    map holds while the text is the same.
    """
    by_key = {(s.kind, *(h.casefold() for h in s.headings)): s for s in found_layouts}
    grouped: dict[tuple[str, str], list[Row]] = {}
    for row in rows:
        grouped.setdefault((row.layout, row.type), []).append(row)
    result: dict[str, Made] = {}
    for (layout_id, type_name), group in grouped.items():
        kind, *headings = listed[layout_id]
        layout = by_key.get((kind, *(h.casefold() for h in headings)))
        found = result.setdefault(type_name, Made())
        if layout is None:
            found.differ.append(f"{layout_id}: no table in cmdb\\trial\\text has its headings now")
            continue
        touched = taken(model, layout, type_name, group, found, texts)
        grade = (grades or {}).get(layout_id, "")
        for key in touched if grade else ():
            held = found.grades.get(key)
            if not held or GRADES.index(grade) < GRADES.index(held):
                found.grades[key] = grade
    return result


def stated_at(texts: cited.Texts | None, file: str, words: str) -> int | None:
    """Return the first line of a file with every word of a From's own text, or none."""
    wanted = set(cited.TOKEN.findall(words.casefold()))
    lines = texts.lines(file) if texts and wanted else None
    for number, line in enumerate(lines or [], start=1):
        if wanted <= set(cited.TOKEN.findall(line.casefold())):
            return number
    return None


def taken(
    model: Model,
    layout: Layout,
    type_name: str,
    group: list[Row],
    found: Made,
    texts: cited.Texts | None = None,
) -> set[str]:
    """Add a layout's records of one type to what is found, merging each Name's rows, and
    return the Names, as matched, of the records the layout gives.

    A From's own text, such as a contract number the document gives once, cites the first
    line of the file that has it.
    """
    touched: set[str] = set()
    by_name = {natural(r["Name"]): r for r in found.records}
    attributes = model.attributes[type_name]
    used = {h for r in group for h in REFERENCE.findall(r.source)}
    found.read |= {table.file for table in layout.tables}
    for table in layout.tables:
        for numbers, values in table.rows:
            record: Record = {}
            for row in group:
                text = filled(row.source, values)
                if text:
                    kind = "text" if row.attribute == NAME else kind_of(attributes[row.attribute])
                    record[row.attribute] = value(kind, text)
            name = record.get(NAME)
            if not name:
                found.unnamed += 1
                continue
            lines = (
                [n for n, h in zip(numbers, table.headings, strict=False) if h in used]
                if layout.kind == FORM_KIND
                else numbers
            )
            key = natural(name)
            given = [
                stated_at(texts, table.file, REFERENCE.sub(" ", r.source))
                for r in group
                if r.attribute in record
            ]
            touched.add(key)
            found.lines.setdefault(key, []).extend(
                (table.file, n) for n in [*(lines or numbers[:1]), *(g for g in given if g)]
            )
            if key not in by_name:
                found.records.append(record)
                by_name[key] = record
                continue
            kept = by_name[key]
            for attribute, now in record.items():
                if attribute not in kept:
                    kept[attribute] = now
                elif natural(kept[attribute]) != natural(now):
                    found.differ.append(
                        f"{type_name} {name}: {attribute}: kept {kept[attribute]!r}; "
                        f"{table.file}, line {numbers[0]} gives {now!r}"
                    )
    return touched


def cite(lines: list[tuple[str, int]]) -> str:
    """Return the lines as a Source: each file, then its lines in order."""
    by_file: dict[str, list[int]] = {}
    for file, number in lines:
        if number not in by_file.setdefault(file, []):
            by_file[file].append(number)
    parts = []
    for file, numbers in by_file.items():
        numbers.sort()
        word = "line" if len(numbers) == 1 else "lines"
        parts.append(f"{file}, {word} {', '.join(str(n) for n in numbers)}")
    return "; ".join(parts)


def files_of(source: str) -> list[str]:
    """Return the files a Source names, in order, or none where a part names no file."""
    found = []
    for part in source.split(";"):
        match = cited.PART.match(part.strip())
        if match is None:
            return []
        found.append(match.group(1).strip().replace("\\", "/"))
    return found


def refreshed(held: str | None, new: str, read: set[str]) -> str:
    """Return a Source with the files read again given their lines now, the other files kept."""
    kept = [
        p.strip()
        for p in (held or "").split(";")
        if p.strip() and (files_of(p) or [""])[0] not in read
    ]
    return "; ".join([*kept, *(p for p in new.split("; ") if p not in kept)])


def dropped(held: dict[str, str], found: Made) -> list[str]:
    """Return the Names whose Source names only files read again, and that no row gives now."""
    return sorted(
        (
            name
            for name, source in held.items()
            if natural(name) not in found.lines
            and (named := files_of(source))
            and all(f in found.read for f in named)
        ),
        key=str.casefold,
    )
