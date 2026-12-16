"""The records the warehouse's facts load reads, straight from the CM database.

The load used to read them from the files of a record export; it reads the same rows from the
records session now, each value as the export wrote it (text, with an empty value as None),
so the facts are made exactly as before. The CM database is the whole source: each type is
read, empty or not, and none is absent.
"""

from collections.abc import Callable
from dataclasses import astuple, dataclass, field
from datetime import UTC, datetime
from typing import Any

from cmkit import scope as scope_module
from cmkit import settings as settings_module
from cmkit.database import fact_rows, records
from cmkit.database.work_items import under
from cmkit.errors import Failure
from cmkit.install import expected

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


def rows_of(name: str) -> list[tuple[Any, ...]] | None:
    """Return a record type's rows from the CM database, in its fields' order, or None.

    The rows are the project's where a command's --project chose one, as the reports read them.
    """
    code = records.current().code
    from_code: dict[str, Callable[[], list[Any]]] = {
        "commit": lambda: [astuple(c) for c in code.commits()],
        "managed_repository": lambda: [astuple(r) for r in code.repositories()],
        "pull_request": lambda: [astuple(p) for p in code.pull_requests()],
        "pull_request_work_item": lambda: list(code.pull_request_work_items()),
        "pull_request_vote": lambda: [astuple(v) for v in code.votes()],
        "pull_request_commit": lambda: list(code.pull_request_commits()),
        "commit_file": lambda: [astuple(f) for f in code.files()],
        "commit_scan": lambda: [astuple(s) for s in code.scans()],
        "closed_commit": lambda: list(code.all_closed()),
        "tag": lambda: [astuple(tag) for tag in records.current().tags.tags()],
        "tag_commit": lambda: list(records.current().tags.reach()),
        "work_item_release": lambda: [astuple(r) for r in records.current().tags.releases()],
    }
    if name in from_code:
        return list(from_code[name]())
    if name in fact_rows.MOVED:
        fields = [f.name for f in fact_rows.kind_of(name).fields]
        return [tuple(r.get(f) for f in fields) for r in records.current().facts.rows(name)]
    held = records.current().work_items
    scope = scope_module.chosen_scope()
    project = scope.project if scope else None
    latest = held.latest()
    kept = {
        r.id for r in latest if project is None or not r.area_path or under(r.area_path, project)
    }
    if name == "work_item":
        return [astuple(r) for r in held.revisions() if r.id in kept]
    if name == "work_item_state":
        return [astuple(s) for s in held.states() if s.work_item_id in kept]
    if name == "work_item_field":
        return [astuple(f) for f in held.fields() if f.work_item_id in kept]
    if name == "work_item_state_category":
        return [(k, s, c) for (k, s), c in sorted(held.categories().items())]
    if name == "iteration":
        return [astuple(i) for i in held.iterations() if project is None or under(i.path, project)]
    return None


def _rows(type_name: str) -> list[Fact]:
    """Return a type's records from the records session, as the load reads them."""
    if type_name == "site_expected":
        names = ("site", "system", "release", "updates")
        return [
            {n: _text(v) for n, v in zip(names, held, strict=True)}
            for held in expected.held().values()
        ]
    fields = [f.name for f in fact_rows.kind_of(type_name).fields]
    found = rows_of(type_name)
    if found is None:
        raise Failure(f"{type_name} is not kept in the CM database")
    return [{n: _text(v) for n, v in zip(fields, row, strict=True)} for row in found]


def read(found: settings_module.Settings) -> Source:
    """Return the records the load reads, from the CM database through the records session."""
    source = Source(found.name, datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), found.network)
    for type_name in (*WANTED, *OPTIONAL):
        source.records[type_name] = _rows(type_name)
    return source
