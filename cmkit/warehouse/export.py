"""The kit's record export, its files read and each checked against its manifest."""

import csv
import hashlib
import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kitcore import formats as kitformats

from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.record.export import MANIFEST as MANIFEST

Fact = dict[str, str | None]
# Read where the manifest lists it. An export that lists none is absent, not empty, so the
# dimension read from it is left as it was.
OPTIONAL = {
    "iteration": ("path", "start", "finish"),
    "work_item_release": ("work_item_id", "tag", "repository", "tagged_at"),
    "atc_run": (
        "folder",
        "repository",
        "project",
        "build_id",
        "job_attempt",
        "branch",
        "commit_hash",
        "job_status",
        "stored_at",
    ),
    "atc_measure": ("folder", "kind", "part", "measure", "value"),
    "pull_request": (
        "id",
        "repository",
        "status",
        "target_branch",
        "created_by",
        "created_at",
        "closed_at",
        "bypass_policy",
    ),
    "pull_request_vote": ("pull_request_id", "reviewer", "vote"),
    "tag": ("name", "repository", "commit_id", "tagged_at"),
    "submission": (
        "contract",
        "delivery_order",
        "deliverable",
        "document",
        "revision",
        "due",
        "submitted",
        "decision",
        "decided",
    ),
    "release_scan": ("tag", "tool", "category", "findings", "scanned_on", "source"),
    "design_finding": ("tag", "database", "source", "finding", "change", "found_at"),
    "design_object": ("database", "side", "release", "read_at"),
    "site_expected": ("site", "system", "release", "updates"),
    "pi_objective": (
        "increment",
        "area_path",
        "objective",
        "committed",
        "planned",
        "achieved",
        "loaded_at",
    ),
}
WANTED = {
    "work_item": ("id", "rev", "type", "parent_id"),
    "work_item_state": ("work_item_id", "rev", "state", "changed_by", "changed_at"),
    "install": (
        "id",
        "site",
        "system",
        "release",
        "updates",
        "media",
        "date",
        "installed_by",
        "case_name",
    ),
}


@dataclass
class Export:
    """The records of the types the load reads, the export's workspace, time, network, and rest."""

    workspace: str
    exported_at: str
    network: str = ""
    records: dict[str, list[Fact]] = field(default_factory=dict)
    not_loaded: list[str] = field(default_factory=list)
    absent: list[str] = field(default_factory=list)

    @property
    def run(self) -> str:
        """Return the export as a fact names it: its workspace and its time."""
        return f"{self.workspace} {self.exported_at}"


def read(folder: Path) -> Export:
    """Return the records the load reads, refusing an export that differs from its manifest."""
    manifest = manifest_of(folder)
    entries = {str(e.get("type")): e for e in manifest["files"] if isinstance(e, dict)}
    for type_name in WANTED:
        if type_name not in entries:
            raise Failure(
                f"{MANIFEST} lists no {type_name}; "
                f"export it with cm record export --type {type_name}"
            )
    found = Export(
        str(manifest.get("workspace", "")),
        str(manifest.get("exported_at", "")),
        str(manifest.get("network", "")),
    )
    for type_name, fields in WANTED.items():
        found.records[type_name] = checked(folder, entries[type_name], fields)
    for type_name, fields in OPTIONAL.items():
        if type_name in entries:
            found.records[type_name] = checked(folder, entries[type_name], fields)
        else:
            found.records[type_name] = []
            found.absent.append(type_name)
    found.not_loaded = sorted(t for t in entries if t not in WANTED and t not in OPTIONAL)
    return found


def checked(folder: Path, entry: dict[str, Any], fields: tuple[str, ...]) -> list[Fact]:
    """Return a file's records, refusing one that differs from its entry in the manifest."""
    name = str(entry.get("file"))
    path = folder / name
    if not path.is_file():
        raise Failure(f"{name}: the manifest lists it and the folder lacks it")
    data = path.read_bytes()
    if len(data) != entry.get("size"):
        raise Failure(f"{name}: its size differs from the manifest")
    if hashlib.sha256(data).hexdigest() != entry.get("sha256"):
        raise Failure(f"{name}: its hash differs from the manifest")
    rows = list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))
    header, body = (rows[0], rows[1:]) if rows else ([], [])
    lacking = [f for f in fields if f not in header]
    if lacking:
        raise Failure(f"{name}: lacks the field {lacking[0]}")
    if len(body) != entry.get("rows"):
        raise Failure(f"{name}: has {len(body)} rows and the manifest states {entry.get('rows')}")
    return [
        {column: value or None for column, value in zip(header, row, strict=False)} for row in body
    ]


def manifest_of(folder: Path) -> dict[str, Any]:
    """Return the export's manifest, refusing a folder with none or a file that is not one."""
    path = folder / MANIFEST
    if not path.is_file():
        raise Failure(f"No manifest: {path}")
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise Failure(f"{MANIFEST}: not JSON: {error}") from error
    try:
        workspace_module.FORMATS.take(found, str(path), "manifest")
    except kitformats.FormatFault as error:
        raise Failure(str(error)) from error
    if not isinstance(found, dict) or not isinstance(found.get("files"), list):
        raise Failure(f"{MANIFEST}: not the manifest of a record export")
    return found
