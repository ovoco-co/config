"""Write the migration that makes a facts table for each fact type still in record.db's catalog.

Run once, when the migration is made: `python tools/fact_tables.py <file>`. The file it writes
is a migration, so it is committed and never written again; a later change to a type is a
migration of its own. Each table has the type's fields, the workspace whose fact it is, and a
unique key of the workspace and the type's key. A type keyed by an integer id the store
numbered keeps the id, which the adapter numbers within the workspace.
"""

import sys
from pathlib import Path

from cmkit.database.types import RECORD_TYPES, RecordType

MOVED = {"work-items", "code", "files", "tags"}
TYPES = {"integer": "bigint", "real": "float", "text": "nvarchar(max)"}
# A unique index takes at most 1700 bytes; the workspace takes 400 of them.
KEY_CHARACTERS = 640


def _numbered(kind: RecordType) -> bool:
    return kind.key == ("id",) and next(f for f in kind.fields if f.name == "id").type == "integer"


def table(kind: RecordType) -> list[str]:
    """Return the statements that make the type's table and its key."""
    texts = [f.name for f in kind.fields if f.name in kind.key and f.type == "text"]
    width = min(400, KEY_CHARACTERS // len(texts)) if texts else 0
    columns = [
        f"    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_{kind.name}] PRIMARY KEY",
        "    [workspace] nvarchar(200) NOT NULL",
    ]
    numbered = _numbered(kind)
    for field in kind.fields:
        if numbered and field.name == "id":
            columns.append("    [id] bigint NOT NULL")
            continue
        sql = f"nvarchar({width})" if field.name in texts else TYPES[field.type]
        required = (
            " NOT NULL" if field.name in kind.key and field.name != "parent_object" else " NULL"
        )
        columns.append(f"    [{field.name}] {sql}{required}")
    keyed = ", ".join(["[workspace]", *(f"[{k}]" for k in kind.key)])
    return [
        f"CREATE TABLE [facts].[{kind.name}] (\n" + ",\n".join(columns) + "\n);",
        f"CREATE UNIQUE INDEX [ux_{kind.name}__key] ON [facts].[{kind.name}] ({keyed});",
    ]


def write(out: Path) -> None:
    """Write the migration's statements, each followed by a GO line."""
    lines = [
        "-- Migration 10: a facts table for each fact type left in record.db after the work item,",
        "-- code and tag facts moved (Phase 9, step 4d onward). Written once by",
        "-- tools/fact_tables.py from the record types. Each table has the type's fields, the",
        "-- workspace whose fact it is, and a unique key of the workspace and the type's key.",
        "-- Values are kept as the kit writes them, text for text: the warehouse types them.",
        "",
    ]
    for kind in RECORD_TYPES:
        if kind.kind == "fact" and kind.loader not in MOVED:
            for statement in table(kind):
                lines += [statement, "GO", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
