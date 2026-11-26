"""The tables of the trial's text, sorted by layout."""

import re
from dataclasses import dataclass, field
from pathlib import Path

from cmdbkit.sources import text

SEPARATOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
BREAK = re.compile(r"<br\s*/?>", re.IGNORECASE)
ESCAPED = re.compile(r"\\([!-/:-@\[-`{-~])")
WRAPPERS = ("**", "__", "*", "_")
FORM = ("field", "value")
ROWS, FORM_KIND = "rows", "form"
ALIKE = 0.6


@dataclass
class Table:
    """One table: its file, the line of its headings, its headings, and its rows.

    A row is its line and its values by heading. A form, a table of Field and Value, is one row:
    its fields are its headings, and each value's line is the line of its field.
    """

    file: str
    line: int
    kind: str
    headings: list[str]
    rows: list[tuple[list[int], dict[str, str]]] = field(default_factory=list)

    def key(self) -> tuple[str, ...]:
        """Return the layout the table has: its kind and its headings, without capitals."""
        return (self.kind, *(h.casefold() for h in self.headings))


def unwrapped(value: str) -> str:
    """Return a cell without the marks Markdown wraps it in."""
    found = value.strip()
    changed = True
    while changed:
        changed = False
        for mark in WRAPPERS:
            if len(found) > 2 * len(mark) and found.startswith(mark) and found.endswith(mark):
                found = found[len(mark) : -len(mark)].strip()
                changed = True
    return found


def cleaned(value: str, joiner: str = " ") -> str:
    """Return a cell as plain text: its breaks joined, its escapes and marks taken off."""
    parts = [unwrapped(ESCAPED.sub(r"\1", p)) for p in BREAK.split(value)]
    return joiner.join(p for p in parts if p)


def cells_of(line: str) -> list[str]:
    """Return a table row's cells, an escaped bar kept inside its cell."""
    inner = line.strip()
    inner = inner[1:] if inner.startswith("|") else inner
    inner = inner[:-1] if inner.endswith("|") and not inner.endswith("\\|") else inner
    return [c.strip() for c in re.split(r"(?<!\\)\|", inner)]


def named(headings: list[str]) -> list[str]:
    """Return the headings, each blank one named for its column and each repeat numbered."""
    result: list[str] = []
    seen: dict[str, int] = {}
    for index, heading in enumerate(headings, start=1):
        name = heading or f"Column {index}"
        seen[name.casefold()] = seen.get(name.casefold(), 0) + 1
        count = seen[name.casefold()]
        result.append(f"{name} ({count})" if count > 1 else name)
    return result


def table_of(file: str, rows: list[tuple[int, str]]) -> Table:
    """Return a table from its heading row and its body rows, each with its line."""
    heading_line, heading = rows[0]
    headings = [cleaned(c) for c in cells_of(heading)]
    body = [(n, cells_of(line)) for n, line in rows[2:]]
    if [h.casefold() for h in headings] == list(FORM):
        fields = named([cleaned(c[0]) if c else "" for _, c in body])
        values = {
            f: cleaned(c[1], "\n") if len(c) > 1 else ""
            for f, (_, c) in zip(fields, body, strict=True)
        }
        found = Table(file, heading_line, FORM_KIND, fields)
        found.rows.append(([n for n, _ in body], values))
        return found
    while (
        headings
        and not headings[-1]
        and all(len(c) < len(headings) or not cleaned(c[len(headings) - 1]) for _, c in body)
    ):
        headings.pop()
    while (
        headings
        and not headings[-1]
        and all(len(c) < len(headings) or not cleaned(c[len(headings) - 1]) for _, c in body)
    ):
        headings.pop()
    found = Table(file, heading_line, ROWS, named(headings))
    for number, cells in body:
        values = {
            h: cleaned(cells[i], "\n") if i < len(cells) else ""
            for i, h in enumerate(found.headings)
        }
        if any(values.values()):
            found.rows.append(([number], values))
    return found


def tables_in(file: str, lines: list[str]) -> list[Table]:
    """Return each table in a text file's lines."""
    found = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if (
            line.lstrip().startswith("|")
            and index + 1 < len(lines)
            and SEPARATOR.match(lines[index + 1].strip())
        ):
            end = index + 2
            while end < len(lines) and lines[end].lstrip().startswith("|"):
                end += 1
            rows = [(n + 1, lines[n]) for n in range(index, end)]
            found.append(table_of(file, rows))
            index = end
        else:
            index += 1
    return found


def read(folder: Path) -> list[Table]:
    """Return every table in the text folder, file by file in name order."""
    found = []
    for path in sorted(p for p in folder.rglob("*.txt") if p.is_file()):
        name = text.source_of(path.relative_to(folder)).as_posix()
        found += tables_in(name, text.unnumbered(path.read_text(encoding="utf-8")))
    return found


@dataclass
class Layout:
    """Tables with the same headings: an identifier, the kind, the headings, and the tables."""

    id: str
    kind: str
    headings: list[str]
    tables: list[Table]

    def rows(self) -> int:
        """Return the count of rows across the layout's tables."""
        return sum(len(t.rows) for t in self.tables)


def alike(fields: list[str], held: list[str]) -> bool:
    """Return whether a form's fields are mostly a layout's: forms of one kind vary a little."""
    said, kept = {f.casefold() for f in fields}, {h.casefold() for h in held}
    return len(said & kept) >= ALIKE * len(said | kept)


def layouts_of(found: list[Table]) -> list[Layout]:
    """Return the tables sorted by layout, the layout with the most rows first.

    Tables of rows share a layout where their headings are the same. Forms share one where
    their fields are mostly the same, and the layout's headings are every field they have.
    """
    grouped: list[tuple[str, list[str], list[Table]]] = []
    by_key: dict[tuple[str, ...], int] = {}
    for table in found:
        if table.kind == FORM_KIND:
            index = next(
                (
                    i
                    for i, (kind, held, _) in enumerate(grouped)
                    if kind == FORM_KIND and alike(table.headings, held)
                ),
                None,
            )
            if index is None:
                grouped.append((FORM_KIND, list(table.headings), [table]))
                continue
            held = grouped[index][1]
            known = {h.casefold() for h in held}
            held += [f for f in table.headings if f.casefold() not in known]
            grouped[index][2].append(table)
            continue
        if table.key() not in by_key:
            by_key[table.key()] = len(grouped)
            grouped.append((table.kind, list(table.headings), []))
        grouped[by_key[table.key()]][2].append(table)
    ordered = sorted(
        grouped, key=lambda g: (-sum(len(t.rows) for t in g[2]), g[2][0].file, g[2][0].line)
    )
    return [Layout(f"L{i}", k, h, ts) for i, (k, h, ts) in enumerate(ordered, start=1)]
