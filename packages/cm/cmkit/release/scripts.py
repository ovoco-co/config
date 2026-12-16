"""The design changes a commit's database script diff asks for."""

import re
from dataclasses import dataclass

NAME = r'((?:\[[^\]]+\]|"[^"]+"|[\w#@$]+)(?:\s*\.\s*(?:\[[^\]]+\]|"[^"]+"|[\w#@$]+))*)'
TYPE = r"(\[?[A-Za-z]\w*\]?(?:\s*\([^)]*\))?)"
KEYWORDS = re.compile(r"^(CONSTRAINT|PRIMARY|FOREIGN|UNIQUE|INDEX|CHECK|KEY|PERIOD\s+FOR)\b", re.I)
HEADER = re.compile(r"^(diff --git|index |--- |\+\+\+ |@@|new file mode|similarity|rename )")
COLUMN = re.compile(rf"^{NAME}\s+{TYPE}", re.I)
INLINE_KEY = re.compile(
    rf"\bCONSTRAINT\s+{NAME}\s+(PRIMARY\s+KEY|UNIQUE|FOREIGN\s+KEY|REFERENCES)\b", re.I
)
KIND = re.compile(r"^\s*(PRIMARY\s+KEY|UNIQUE|FOREIGN\s+KEY)\b", re.I)
CONSTRAINT = re.compile(rf"^\s*CONSTRAINT\s+{NAME}\s*(.*)$", re.I)
CREATE_TABLE = re.compile(rf"^\s*CREATE\s+TABLE\s+{NAME}\s*(.*)$", re.I)
ALTER_TABLE = re.compile(rf"^\s*ALTER\s+TABLE\s+{NAME}\s*(.*)$", re.I)
DROP_TABLE = re.compile(r"^\s*DROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?(.+)$", re.I)
ROUTINE = re.compile(
    rf"^\s*(CREATE(?:\s+OR\s+ALTER)?|DROP)\s+(PROC|PROCEDURE|FUNCTION)\s+(?:IF\s+EXISTS\s+)?{NAME}",
    re.I,
)
LITERAL = r"N?'((?:[^']|'')*)'"
RENAME = re.compile(
    rf"^\s*EXEC(?:UTE)?\s+(?:sys\.)?sp_rename\s+(?:@objname\s*=\s*)?{LITERAL}\s*,"
    rf"\s*(?:@newname\s*=\s*)?{LITERAL}(?:\s*,\s*(?:@objtype\s*=\s*)?{LITERAL})?",
    re.I,
)
DATA = re.compile(r"^\s*(INSERT|UPDATE|DELETE|MERGE)\b", re.I)
ADDED = re.compile(r"^\+\+\+ (.+)$", re.M)


@dataclass(frozen=True)
class Request:
    """One design change a diff asks for: the object, its table, and add, delete, or update."""

    object_type: str
    parent_object: str
    object_name: str
    action: str


@dataclass
class _Block:
    table: str
    opened: bool = False
    depth: int = 0


@dataclass(frozen=True)
class _Read:
    request: Request
    type: str
    sign: str


def object_name(raw: str) -> str:
    """Return a name as a design reading writes it: brackets and quotes off, no dbo schema."""
    parts = [part.strip().strip('[]"`') for part in raw.split(".")]
    if len(parts) > 1 and parts[0].lower() == "dbo":
        parts.pop(0)
    return ".".join(parts)


def _parts(text: str) -> list[str]:
    """Return a list split at the commas outside parentheses."""
    parts, depth, current = [], 0, ""
    for character in text:
        depth += {"(": 1, ")": -1}.get(character, 0)
        if character == "," and depth == 0:
            parts.append(current)
            current = ""
            continue
        current += character
    if current.strip():
        parts.append(current)
    return [part.strip() for part in parts if part.strip()]


def _column(definition: str) -> tuple[str, str] | None:
    found = COLUMN.match(definition.strip())
    if not found or KEYWORDS.match(definition.strip()):
        return None
    return object_name(found[1]), re.sub(r"\s+|[\[\]]", "", found[2])


def _depth(text: str) -> int:
    return text.count("(") - text.count(")")


def _code(text: str) -> str:
    """Return a line with its string literals emptied and its comments taken out."""
    text = re.sub(LITERAL, "''", text)
    text = re.sub(r"/\*.*?\*/", " ", text)
    return re.sub(r"--.*$", "", text)


class _Lines:
    """The lines of one file's diff, with the text inside a block comment emptied."""

    def __init__(self) -> None:
        self.in_comment = False

    def code(self, text: str) -> str:
        if self.in_comment:
            if "*/" not in text:
                return ""
            text = text[text.index("*/") + 2 :]
            self.in_comment = False
        text = _code(text)
        at = text.find("/*")
        if at != -1:
            text, self.in_comment = text[:at], True
        return text


def _constraint(text: str) -> str | None:
    """Return the key a constraint clause names, empty for a default or check, None for none."""
    found = CONSTRAINT.match(text)
    if not found:
        return None
    if KIND.match(found[2]):
        return object_name(found[1])
    return ""


def _unquoted(path: str) -> str:
    """Return a path as Git prints it, with its quoting undone where Git quoted it."""
    if not path.startswith('"'):
        return path
    inner = path.strip('"').encode("latin-1").decode("unicode_escape")
    return inner.encode("latin-1").decode("utf-8")


class _File:
    """The reading of one file's diff, line by line."""

    def __init__(self, new_file: bool) -> None:
        self.new_file = new_file
        self.found: list[_Read] = []
        self.block: _Block | None = None
        self.pending: str | None = None
        self.pending_key: tuple[str, str] | None = None

    def add(
        self, kind: str, name: str, parent: str, action: str, sign: str, typed: str = ""
    ) -> None:
        if name.startswith(("#", "@")) or parent.startswith(("#", "@")):
            return
        self.found.append(_Read(Request(kind, parent, name, action), typed, sign))

    def column_line(self, text: str, sign: str, table: str) -> None:
        action = "add" if sign == "+" else "delete"
        key = _constraint(text)
        if key is not None:
            if key:
                self.add("key", key, table, action, sign)
            return
        column = _column(re.sub(r",\s*$", "", text))
        if column is None:
            return
        self.add("column", column[0], table, action, sign, column[1])
        inline = INLINE_KEY.search(text)
        if inline:
            self.add("key", object_name(inline[1]), table, action, sign)

    def alter(self, parent: str, rest: str) -> None:
        rest = re.sub(r";\s*$", "", rest)
        rest = re.sub(r"^WITH\s+(?:NO)?CHECK\s+", "", rest, flags=re.I)
        if re.match(r"^(?:NO)?CHECK\s+CONSTRAINT\b", rest, re.I):
            return
        if clause := re.match(r"^DROP\s+CONSTRAINT\s+(?:IF\s+EXISTS\s+)?(.+)$", rest, re.I):
            for part in _parts(clause[1]):
                self.add("key", object_name(part), parent, "delete", "+")
        elif clause := re.match(r"^DROP\s+COLUMN\s+(?:IF\s+EXISTS\s+)?(.+)$", rest, re.I):
            for part in _parts(clause[1]):
                self.add("column", object_name(part), parent, "delete", "+")
        elif clause := re.match(rf"^ALTER\s+COLUMN\s+{NAME}\s+", rest, re.I):
            self.add("column", object_name(clause[1]), parent, "update", "+")
        elif clause := re.match(r"^ADD\s+(?:COLUMN\s+)?(.+)$", rest, re.I):
            if alone := re.fullmatch(rf"\s*CONSTRAINT\s+{NAME}\s*", clause[1], re.I):
                self.pending_key = (parent, object_name(alone[1]))
                return
            for part in _parts(clause[1]):
                self.column_line(part, "+", parent)

    def inside(self, text: str, sign: str) -> None:
        """Read a line of the open CREATE TABLE block, closing it where its parenthesis closes."""
        assert self.block is not None
        block = self.block
        if not block.opened:
            at = text.find("(")
            if at == -1:
                return
            block.opened, block.depth, text = True, 1, text[at + 1 :]
        block.depth += _depth(text)
        body = text[: text.rfind(")")] if block.depth <= 0 else text
        if sign in "+-" and body.strip():
            for part in _parts(body):
                self.column_line(part, sign, block.table)
        if block.depth <= 0:
            self.block = None

    def rename(self, raw: str, sign: str) -> bool:
        """Read an sp_rename as the old name deleted and the new name added; return whether one."""
        found = RENAME.match(raw)
        if not found:
            return False
        old, new = object_name(found[1]), object_name(found[2])
        if found[3] and found[3].upper() == "COLUMN":
            table, _, column = old.rpartition(".")
            self.add("column", column, table, "delete", sign)
            self.add("column", new, table, "add", sign)
        elif not found[3] or found[3].upper() == "OBJECT":
            self.add("table", old, "", "delete", sign)
            self.add("table", new, "", "add", sign)
        return True

    def line(self, sign: str, body: str, raw: str) -> None:
        changed = sign in "+-"
        action = "add" if sign == "+" else "delete"
        if self.block is not None:
            self.inside(body, sign)
            return
        if self.pending_key and sign == "+" and body.strip():
            table, name = self.pending_key
            if KIND.match(body):
                self.add("key", name, table, "add", "+")
            self.pending_key = None
            return
        if (
            self.pending
            and sign == "+"
            and body.strip()
            and not re.match(r"^\s*(CREATE|ALTER|DROP|GO)\b", body, re.I)
        ):
            self.alter(self.pending, body.strip())
            if re.search(r";\s*$", body):
                self.pending = None
            return
        if re.match(r"^\s*GO\s*$", body, re.I) or re.search(r";\s*$", body):
            self.pending = None
        if found := CREATE_TABLE.match(body):
            table = object_name(found[1])
            if changed:
                self.add("table", table, "", action, sign)
            self.block = _Block(table)
            if "(" in found[2]:
                self.inside(found[2], sign)
            return
        if changed and sign == "+" and RENAME.match(body) and self.rename(raw, sign):
            return
        if not changed or sign != "+" and not ROUTINE.match(body):
            return
        if found := ALTER_TABLE.match(body):
            rest = found[2].strip()
            if rest:
                self.alter(object_name(found[1]), rest)
            else:
                self.pending = object_name(found[1])
        elif found := DROP_TABLE.match(body):
            for part in _parts(re.sub(r";\s*$", "", found[1])):
                self.add("table", object_name(part), "", "delete", "+")
        elif found := ROUTINE.match(body):
            kind = "function" if found[2].upper() == "FUNCTION" else "stored procedure"
            if found[1].upper() == "DROP":
                if sign == "+":
                    self.add(kind, object_name(found[3]), "", "delete", "+")
            else:
                self.add(kind, object_name(found[3]), "", action, sign)


def _paired(found: list[_Read]) -> list[Request]:
    """Return the requests, a line deleted and added for one object read as one or none.

    Outcomes: a column whose type differs between the two lines is an update; any other pair,
    such as a comma moved or a procedure's parameter added, is no request; an object dropped and
    created again on added lines is the create alone, a column dropped and added again there is an
    update, and an object created and dropped is nothing; a request read twice is one.
    """

    def keyed(r: _Read) -> tuple[str, str, str]:
        return r.request.object_type, r.request.parent_object, r.request.object_name

    added = {keyed(r): r for r in found if r.request.action == "add" and r.sign == "+"}
    deleted = {keyed(r): r for r in found if r.request.action == "delete" and r.sign == "-"}
    out: list[Request] = []
    for at, read in enumerate(found):
        key, request = keyed(read), read.request
        later = [r.request.action for r in found[at + 1 :] if keyed(r) == key and r.sign == "+"]
        earlier = [r.request.action for r in found[:at] if keyed(r) == key and r.sign == "+"]
        if read.sign == "+" and request.action == "delete" and "add" in later:
            continue
        if read.sign == "+" and request.action == "add" and "delete" in later:
            continue
        if read.sign == "+" and request.action == "add" and "delete" in earlier:
            if request.object_type == "column":
                request = Request(*key, "update")
        if key in added and key in deleted:
            if read.sign == "-":
                continue
            before = deleted[key]
            if request.object_type != "column" or before.type.lower() == read.type.lower():
                continue
            request = Request(*key, "update")
        if request not in out:
            out.append(request)
    return out


def _files(diff: str) -> list[str]:
    return [
        part
        for part in re.split(r"^(?=diff --git )", diff, flags=re.M)
        if part.startswith("diff --git ")
    ]


def _body(diff: str) -> list[tuple[str, str, str]]:
    """Return each line of a file's diff as its sign, its code, and its raw text."""
    lines, out = _Lines(), []
    for line in diff.split("\n"):
        if HEADER.match(line) or not line or line[0] not in " +-":
            continue
        out.append((line[0], lines.code(line[1:]), line[1:]))
    return out


def _file_requests(diff: str) -> list[Request]:
    if re.search(r"^deleted file mode", diff, re.M):
        return []
    reading = _File(bool(re.search(r"^new file mode", diff, re.M)))
    for sign, body, raw in _body(diff):
        reading.line(sign, body, raw)
    return _paired(reading.found)


def requests(diff: str) -> list[Request]:
    """Return the design changes a commit's diff asks for, across its files.

    Outcomes: the table, columns, and keys of a table a migration script creates; the column, key,
    or table an ALTER or DROP names; a procedure or function created or dropped; the columns and
    keys changed inside a definition script's CREATE TABLE block, a retyped column as an update;
    the old name deleted and the new one added for an sp_rename; nothing for a procedure's body, a
    temporary table, a default or check constraint, a comment, a line edited without changing its
    object, or a deleted file.
    """
    return [request for part in _files(diff) for request in _file_requests(part)]


def data_files(diff: str) -> list[str]:
    """Return the files of a diff that ask for no design change and add a data statement.

    Outcomes: a file whose added lines hold a data statement and whose lines hold no routine; not a
    deleted file, a file that asks for a design change, or a routine whose body gains one.
    """
    found = []
    for part in _files(diff):
        if _file_requests(part) or re.search(r"^deleted file mode", part, re.M):
            continue
        lines = _body(part)
        if any(ROUTINE.match(body) for _, body, _ in lines):
            continue
        if any(sign == "+" and DATA.match(body) for sign, body, _ in lines):
            header = ADDED.search(part)
            if header:
                found.append(_unquoted(header[1]).removeprefix("b/"))
    return found
