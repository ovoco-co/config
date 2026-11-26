"""Restart a workspace folder: empty the store's rows and the output folder in place."""

import json
import shutil
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.store import store, types

DECISIONS = frozenset(
    {
        "control_change",
        "control_commit",
        "commit_acceptance",
        "acceptance",
        "finding",
        "release_decision",
        "transfer",
        "transfer_item",
        "receipt",
        "receipt_item",
        "excerpt_mark",
        "document_revision",
        "closed_release",
        "problem_declaration",
        "declared_problem",
        "release_media",
        "delivery_bundle",
    }
)
RUNS = frozenset({"gate_run", "commit_flag", "release_audit", "excerpt", "design_finding"})
DECISION_NOTE = "a person's decision; no load brings it back"
RUN_NOTE = "the kit's own record of a run; no load brings it back"
NOTES = {
    "cm-decisions.json": "the gate reads it into the store",
    workspace_module.WORKSPACE_FILE: "the kit version the workspace runs",
}
STORE_FILES = {store.STORE_FILE + end for end in ("", "-journal", "-wal", "-shm")}
QUESTION = "Empty these? Type yes to go on: "


class Refused(Failure):
    """Restart cannot go on; the message names the store or the folder."""


@dataclass
class Listing:
    """The record types with rows, the output folder's entries, and the entries restart keeps."""

    output_folder: Path
    rows: list[tuple[str, int, bool]] = field(default_factory=list)
    output: list[tuple[str, int | None]] = field(default_factory=list)
    kept: list[tuple[str, str]] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        """Return whether there is no row and no output entry to empty."""
        return not self.rows and not self.output


def kept_by_no_load(name: str) -> bool:
    """Return whether no load brings the record type's rows back once restart empties them."""
    return name in DECISIONS or name in RUNS


def _files(path: Path) -> int:
    return sum(1 for one in path.rglob("*") if one.is_file())


def _emptied(output: Path) -> list[Path]:
    """Return the output folder's entries restart removes, in name order, the filled manual kept."""
    if not output.is_dir():
        return []
    return sorted(entry for entry in output.iterdir() if entry.name != "manual")


def listing(settings: settings_module.Settings) -> Listing:
    """Return what restart empties and keeps, reading the store and the folder alone.

    Outcomes: the list; an empty list where the store has no row and the output folder has no
    entry; Refused for a store that is a folder or no store.
    """
    folder = settings.folder
    listed = Listing(settings.output_folder)
    if workspace_module.store(folder).exists():
        try:
            with closing(store.connect(folder)) as db:
                present = {
                    r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
                }
                for record_type in types.RECORD_TYPES:
                    if record_type.name not in present:
                        continue
                    count = db.execute(f'SELECT COUNT(*) FROM "{record_type.name}"').fetchone()[0]
                    if count:
                        kept = kept_by_no_load(record_type.name)
                        listed.rows.append((record_type.name, count, kept))
        except (store.NotAStore, store.StoreBusy) as error:
            raise Refused(str(error)) from error
    for entry in _emptied(settings.output_folder):
        listed.output.append((entry.name, _files(entry) if entry.is_dir() else None))
    top = settings.output_folder.relative_to(folder).parts[0]
    left_out = {*STORE_FILES, top, workspace_module.LOCK_FILE}
    names = [p.name for p in folder.iterdir() if p.name not in left_out]
    listed.kept = [(name, NOTES.get(name, "")) for name in sorted(names)]
    return listed


def empty(settings: settings_module.Settings) -> list[Path]:
    """Delete each record type's rows in one transaction, then the output folder's entries.

    Outcomes: the entries that could not be removed, none where each went; Refused, with no row
    deleted, for a store in use, a folder, or no store.
    """
    folder = settings.folder
    if workspace_module.store(folder).exists():
        try:
            with closing(store.connect(folder, timeout=0.2)) as db:
                db.execute("BEGIN IMMEDIATE")
                present = {
                    r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
                }
                for record_type in types.RECORD_TYPES:
                    if record_type.name in present:
                        db.execute(f'DELETE FROM "{record_type.name}"')
                db.commit()
        except (store.NotAStore, store.StoreBusy) as error:
            raise Refused(str(error)) from error
    left = []
    for entry in _emptied(settings.output_folder):
        try:
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()
        except OSError:
            left.append(entry)
    return left


def text(listed: Listing) -> str:
    """Return the list as restart prints it before the question."""
    lines = ["Rows to empty:"] if listed.rows else []
    for name, count, decision in listed.rows:
        note = DECISION_NOTE if name in DECISIONS else RUN_NOTE
        lines.append(f"  {name}: {count}" + (f" ({note})" if decision else ""))
    if listed.output:
        lines.append(f"Output to empty: {listed.output_folder}")
    for name, files in listed.output:
        lines.append(f"  {name}" if files is None else f"  {name}: {files} files")
    lines.append("Kept:")
    lines += [f"  {name} ({note})" if note else f"  {name}" for name, note in listed.kept]
    if any(decision for _, _, decision in listed.rows):
        lines.append("Copy the store first to keep these records. See Backups.")
    return "\n".join(lines)


def as_json(listed: Listing, emptied: bool, after: dict[str, str] | None) -> str:
    """Return the list, whether it was emptied, and the next step, as JSON for a script."""
    body = {
        "rows": [{"type": n, "rows": c, "decision": d} for n, c, d in listed.rows],
        "output": [{"entry": n, "files": f} for n, f in listed.output],
        "kept": [{"entry": n, "note": note} for n, note in listed.kept],
        "emptied": emptied,
        "next": after,
    }
    return json.dumps(body, indent=2)
