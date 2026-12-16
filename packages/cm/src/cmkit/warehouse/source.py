"""The records the warehouse's facts load reads, straight from the CM database.

The load used to read them from the files of a record export; it reads the same rows from the
records session now, each value as the export wrote it (text, with an empty value as None),
so the facts are made exactly as before. The CM database is the whole source: each type is
read, empty or not, and none is absent.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from cmkit import settings as settings_module
from cmkit.errors import Failure
from cmkit.install import expected
from cmkit.record import export as record_export

Fact = dict[str, str | None]
# The types the load reads, each with the fields it reads.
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
class Source:
    """The records the load reads, with the workspace, network, and time they were read."""

    workspace: str
    read_at: str
    network: str = ""
    records: dict[str, list[Fact]] = field(default_factory=dict)

    @property
    def run(self) -> str:
        """Return the read as a fact names it: its workspace and its time."""
        return f"{self.workspace} {self.read_at}"


def _text(value: Any) -> str | None:
    """Return a value as the export's file held it: text, and an empty value as None."""
    return None if value is None or value == "" else str(value)


def _rows(type_name: str) -> list[Fact]:
    """Return a type's records from the records session, as the load reads them."""
    if type_name == "site_expected":
        names = ("site", "system", "release", "updates")
        return [
            {n: _text(v) for n, v in zip(names, held, strict=True)}
            for held in expected.held().values()
        ]
    fields = [f.name for f in record_export.chosen([type_name])[0].fields]
    found = record_export.rows_of(type_name)
    if found is None:
        raise Failure(f"{type_name} is not kept in the CM database")
    return [{n: _text(v) for n, v in zip(fields, row, strict=True)} for row in found]


def read(found: settings_module.Settings) -> Source:
    """Return the records the load reads, from the CM database through the records session."""
    source = Source(found.name, datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), found.network)
    for type_name in (*WANTED, *OPTIONAL):
        source.records[type_name] = _rows(type_name)
    return source
