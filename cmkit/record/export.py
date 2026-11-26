"""The record store written as CSV files a reviewer reads, with a manifest of counts and hashes."""

import csv
import io
import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from kitcore import formats as kitformats

from cmkit import __version__, checksum
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.store import store, types

MANIFEST = "manifest.json"


class Refused(Failure):
    """The export cannot be written, and the message names the type or the file."""


@dataclass(frozen=True)
class Written:
    """One file of the export: its record type, its fields, its rows, its size, and its hash."""

    type: str
    file: str
    fields: list[str]
    rows: int
    size: int
    sha256: str


def chosen(names: list[str]) -> list[types.RecordType]:
    """Return the record types named, in the kit's order.

    Outcomes: with a name, the types named, whatever their kind; with none, each type but those
    an export writes only when asked; an unknown name is refused.
    """
    known = {t.name for t in types.RECORD_TYPES}
    unknown = [name for name in names if name not in known]
    if unknown:
        raise Refused(f"Not a record type: {', '.join(unknown)}")
    return [t for t in types.RECORD_TYPES if (t.name in names if names else t.exported)]


def earlier(out: Path) -> set[str]:
    """Return the plain names an earlier export's manifest lists, refusing one not an export's."""
    path = out / MANIFEST
    if not path.exists():
        return set()
    try:
        stated = json.loads(path.read_text(encoding="utf-8"))
        workspace_module.FORMATS.take(stated, str(path), "manifest")
        listed = {str(entry["file"]) for entry in stated["files"]}
    except kitformats.FormatFault as error:
        raise Refused(str(error)) from error
    except (ValueError, KeyError, TypeError) as error:
        raise Refused(
            f"{out} has {MANIFEST}, which no export wrote; move it out of the folder"
        ) from error
    return {
        name
        for name in listed
        if name.endswith(".csv")
        and Path(name).name == name
        and "\\" not in name
        and not name.startswith(".")
    }


def checked(out: Path) -> set[str]:
    """Return an earlier export's files, refusing a folder that holds any other file or folder."""
    if not out.is_dir():
        return set()
    ours = earlier(out)
    other = sorted(
        p.name
        for p in out.iterdir()
        if p.is_symlink() or (p.name != MANIFEST and (p.name not in ours or not p.is_file()))
    )
    if other:
        raise Refused(f"{out} has {other[0]}, which no export wrote; move it out of the folder")
    return ours


def text_of(db: sqlite3.Connection, record_type: types.RecordType) -> tuple[str, int]:
    """Return a record type's rows as CSV text, its header first, and the count of rows."""
    columns = [field.name for field in record_type.fields]
    selected = ", ".join(f'"{c}"' for c in columns)
    order = ", ".join(f'"{c}"' for c in record_type.key)
    rows = db.execute(f'SELECT {selected} FROM "{record_type.name}" ORDER BY {order}').fetchall()
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(columns)
    writer.writerows(["" if value is None else value for value in row] for row in rows)
    return out.getvalue(), len(rows)


def write(folder: Path, out: Path, names: list[str], workspace: str, network: str) -> list[Written]:
    """Write each type's file and the manifest, refusing an unknown type or a folder not ours."""
    record_types = chosen(names)
    before = checked(out)
    written = []
    with store.connect(folder) as db:
        out.mkdir(parents=True, exist_ok=True)
        for record_type in record_types:
            text, rows = text_of(db, record_type)
            path = out / f"{record_type.name}.csv"
            path.write_bytes(text.encode("utf-8"))
            written.append(
                Written(
                    record_type.name,
                    path.name,
                    [field.name for field in record_type.fields],
                    rows,
                    path.stat().st_size,
                    checksum.of(path),
                )
            )
    for name in before - {w.file for w in written}:
        (out / name).unlink(missing_ok=True)
    exported_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = {
        "format": workspace_module.FORMATS.latest("manifest"),
        "kit": __version__,
        "workspace": workspace,
        "network": network,
        "exported_at": exported_at,
        "files": [asdict(w) for w in written],
    }
    (out / MANIFEST).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return written
