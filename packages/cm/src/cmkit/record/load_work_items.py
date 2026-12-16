"""The work item loader: reads a project from the server and writes the store."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from kitcore import credentials

from cmkit import layout, output
from cmkit import settings as settings_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.database import records
from cmkit.database.work_items import FieldValue, Iteration, Revision, StateChange, under
from cmkit.errors import Failure
from cmkit.record import report
from cmkit.store import store

__all__ = ["Client", "Reader", "command", "load"]

LOADER = "work-items"
FIELD_ROWS = "work_item_field"
FIELDS = [
    "System.Id",
    "System.WorkItemType",
    "System.Title",
    "System.State",
    "System.Parent",
    "System.Rev",
    "System.CreatedDate",
    "System.ChangedDate",
    "System.IterationPath",
    "System.AreaPath",
]


class Reader(Protocol):
    """What the loader needs from the server: the three calls."""

    def query_ids(self, project: str) -> list[int]:
        """Return every work item id in the project."""
        ...

    def work_items(self, ids: list[int], fields: list[str]) -> list[dict[str, Any]]:
        """Return the items with the fields."""
        ...

    def revisions(self, project: str, work_item_id: int) -> list[dict[str, Any]]:
        """Return every revision of the item."""
        ...

    def work_item_type_states(self, project: str, kind: str) -> list[dict[str, Any]]:
        """Return the type's states, each with its category."""
        ...

    def iterations(self, project: str) -> dict[str, Any]:
        """Return the project's iteration list as a tree."""
        ...


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _name(value: Any) -> str | None:
    if isinstance(value, dict):
        name = value.get("displayName")
        return str(name) if name is not None else None
    return str(value) if value is not None else None


def _account(value: Any) -> str | None:
    """Return the account the identity names, its uniqueName, else None.

    Outcomes: the uniqueName of an identity the server gives as an object; None for a value
    given as a name alone, or an identity without one.
    """
    if isinstance(value, dict):
        account = value.get("uniqueName")
        return str(account) if account else None
    return None


PARENT_LINK = "System.LinkTypes.Hierarchy-Reverse"
DUPLICATE_OF = "System.LinkTypes.Duplicate-Reverse"


def _parent(revision: dict[str, Any]) -> Any:
    """Return the parent the revision's relations name, else its parent field, else None."""
    for relation in revision.get("relations") or []:
        if relation.get("rel") == PARENT_LINK:
            return int(str(relation["url"]).rstrip("/").rsplit("/", 1)[-1])
    return revision["fields"].get("System.Parent")


def _duplicate_of(revision: dict[str, Any]) -> int | None:
    """Return the work item the revision's Duplicate Of link names, else None."""
    for relation in revision.get("relations") or []:
        if relation.get("rel") == DUPLICATE_OF:
            return int(str(relation["url"]).rstrip("/").rsplit("/", 1)[-1])
    return None


def iteration_rows(node: dict[str, Any]) -> list[tuple[str, str | None, str | None]]:
    r"""Return each iteration of the tree with its path as a work item names it, and its days.

    The server writes `\<project>\Iteration\<name>`; a work item names `<project>\<name>`.
    """
    parts = str(node["path"]).strip("\\").split("\\")
    path = "\\".join([parts[0], *parts[2:]])
    days = node.get("attributes") or {}
    start, finish = days.get("startDate"), days.get("finishDate")
    row = (path, str(start)[:10] if start else None, str(finish)[:10] if finish else None)
    return [row, *(r for child in node.get("children") or [] for r in iteration_rows(child))]


Categories = dict[tuple[str, str], str]


def categories(
    listed: dict[str, list[dict[str, Any]]], held: Categories
) -> tuple[Categories, list[tuple[str, str]]]:
    """Return each type's state with its category, and the held states the server no longer lists.

    Outcomes: a state the server lists takes the category it gives; a held state of a type the
    server lists that it no longer lists keeps its category and is returned apart.
    """
    found = {
        (kind, str(state["name"])): str(state["category"])
        for kind, states in listed.items()
        for state in states
    }
    unlisted = sorted(key for key in held if key[0] in listed and key not in found)
    return {**{key: held[key] for key in unlisted}, **found}, unlisted


def _rows(
    revisions: list[dict[str, Any]],
    settings: settings_module.Settings,
    category: Categories,
) -> tuple[list[tuple[Any, ...]], list[tuple[Any, ...]]]:
    """Return the item's work_item rows and its state rows.

    Each state row has who moved the item, by the name the server gave then and by account.

    Each work_item row has its revision's parent, iteration path, area path, points, severity,
    its state's category, its increment, its change request type, its cause, board priority, and
    found in release, and the work item its Duplicate Of link names.
    """
    items: list[tuple[Any, ...]] = []
    states: list[tuple[Any, ...]] = []
    previous_state: str | None = None
    for revision in sorted(revisions, key=lambda r: int(r["rev"])):
        fields = revision["fields"]
        state = fields.get("System.State")
        items.append(
            (
                revision["id"],
                revision["rev"],
                fields.get("System.WorkItemType"),
                fields.get("System.Title"),
                state,
                _parent(revision),
                fields.get("System.CreatedDate"),
                fields.get("System.ChangedDate"),
                fields.get("System.IterationPath"),
                fields.get("System.AreaPath"),
                fields.get(settings.story_points_field),
                fields.get(settings.severity_field),
                category.get((str(fields.get("System.WorkItemType")), str(state))),
                fields.get(settings.planned_increment_field)
                if settings.planned_increment_field
                else None,
                fields.get(settings.change_type_field) if settings.change_type_field else None,
                fields.get(settings.cause_field),
                fields.get(settings.board_priority_field),
                fields.get(settings.found_in_release_field),
                _duplicate_of(revision),
            )
        )
        if state != previous_state:
            states.append(
                (
                    revision["id"],
                    revision["rev"],
                    state,
                    _name(fields.get("System.ChangedBy")),
                    fields.get("System.ChangedDate"),
                    _account(fields.get("System.ChangedBy")),
                )
            )
        previous_state = state
    return items, states


def _revisions(reader: Reader, project: str, item_id: int) -> list[dict[str, Any]] | None:
    """Return a work item's revisions, or None where the server answers that it has no such item.

    Outcomes: the revisions; None for a 404, as for an item deleted after the listing; another
    fault of the server raised.
    """
    try:
        return reader.revisions(project, item_id)
    except ServerError as error:
        if " 404 " in str(error):
            return None
        raise


def load(
    settings: settings_module.Settings,
    reader: Reader,
    folder: Path,
    dry_run: bool,
    reload: bool = False,
) -> report.Report:
    """Read the project's work items and revisions, and keep each revision once.

    The facts go through the records session: the CM database's facts schema in a workspace,
    memory in a build. With reload, read every item's revisions and fill the values of the
    revisions kept, and the account of each state change kept without one. A dry run writes
    nothing.
    """
    _, project = settings.require_work_tracking()
    started = _now()
    ids = reader.query_ids(project)
    named = (
        settings.service_field,
        settings.service_change_field,
        settings.atc_requirement_field,
        settings.design_document_field,
        *(
            (settings.proposed_fix_field, settings.workaround_field)
            if settings.svd_sections_folder
            else ()
        ),
    )
    extra = list(dict.fromkeys(f for f in named if f))
    items = reader.work_items(ids, [*FIELDS, *extra])
    read: dict[str, int] = {}
    for item in items:
        kind = str(item["fields"].get("System.WorkItemType"))
        read[kind] = read.get(kind, 0) + 1
    listed = {kind: reader.work_item_type_states(project, kind) for kind in sorted(read)}
    iterations = [Iteration(*row) for row in iteration_rows(reader.iterations(project))]
    session = records.current()
    facts = session.work_items
    category, unlisted = categories(listed, facts.categories())
    had_paths = {i.path for i in facts.iterations()}
    kept = facts.revisions()
    stored: dict[int, int] = {}
    for revision in kept:
        stored[revision.id] = max(stored.get(revision.id, 0), revision.rev)
    held_keys = {(r.id, r.rev) for r in kept}
    held_states = {(s.work_item_id, s.rev) for s in facts.states()}
    item_rows: list[Revision] = []
    state_rows: list[StateChange] = []
    gone: list[int] = []
    for item in items:
        item_id = int(item["id"])
        if stored.get(item_id, 0) >= int(item["rev"]) and not reload:
            continue
        revisions = _revisions(reader, project, item_id)
        if revisions is None:
            gone.append(item_id)
            continue
        new_items, new_states = _rows(revisions, settings, category)
        item_rows += [Revision(*row) for row in new_items]
        state_rows += [StateChange(*row) for row in new_states]
    items = [i for i in items if int(i["id"]) not in gone]
    field_rows = [
        FieldValue(int(i["id"]), name, str(i["fields"][name]), int(i["rev"]))
        for name in extra
        for i in items
        if i["fields"].get(name) not in (None, "")
    ]
    had_fields = {(f.work_item_id, f.field, f.value) for f in facts.fields()}
    new = {
        "work_item": sum(1 for r in {(r.id, r.rev) for r in item_rows} if r not in held_keys),
        "work_item_state": sum(
            1 for s in {(s.work_item_id, s.rev) for s in state_rows} if s not in held_states
        ),
    }
    filled = accounts_filled = 0
    if not dry_run:
        facts.replace_iterations(project, iterations)
        facts.put_categories(category)
        if reload:
            filled, accounts_filled = facts.fill(item_rows, state_rows)
        facts.add(item_rows, state_rows)
        facts.fill_iteration_paths(
            {
                (int(i["id"]), int(i["rev"])): i["fields"]["System.IterationPath"]
                for i in items
                if i["fields"].get("System.IterationPath") not in (None, "")
            }
        )
        facts.replace_fields(extra, {int(i["id"]) for i in items} | set(ids), field_rows)
    if reload:
        new["filled"] = filled
        new["accounts_filled"] = accounts_filled
    read["iteration"] = len(iterations)
    new["iteration"] = sum(1 for i in iterations if i.path not in had_paths)
    if extra:
        read[FIELD_ROWS] = len(field_rows)
        new[FIELD_ROWS] = sum(
            1 for f in field_rows if (f.work_item_id, f.field, f.value) not in had_fields
        )
    known = set(stored) | {int(i["id"]) for i in items}
    parents_absent = sorted(
        int(i["id"])
        for i in items
        if i["fields"].get("System.Parent") is not None
        and int(i["fields"]["System.Parent"]) not in known
    )
    elsewhere = {r.id for r in kept if r.area_path and not under(r.area_path, project)}
    listed_ids = {int(i["id"]) for i in items}
    absent_from_server = sorted((set(stored) - listed_ids - elsewhere) | set(gone))
    duplicates_absent = sorted(
        {r.duplicate_of for r in item_rows if r.duplicate_of is not None} - known
    )
    result = report.Report(
        loader=LOADER,
        started=started,
        finished=_now(),
        dry_run=dry_run,
        read=read,
        new=new,
        parents_absent=parents_absent,
        absent_from_server=absent_from_server,
        states_unlisted=[f"{kind}: {state}" for kind, state in unlisted],
        duplicates_absent=duplicates_absent,
    )
    if dry_run:
        return result
    session.load_runs.record(
        LOADER, started, result.finished, {"read": read, "new": new, "fields": extra}
    )
    session.commit()
    return result


ROUNDS = 5


def load_linked(settings: settings_module.Settings, reader: Reader, folder: Path) -> list[int]:
    """Load each linked work item or parent not kept, from its own project.

    The items are those a pull request links, or a kept item names as its parent, and are not
    kept; the ids loaded are returned. A pull request can link a work item of another project
    than the one the load reads, as a User Story under a Feature of the settings repository's
    project. Outcomes: each such item is loaded with its revisions, and then its parent, up to
    five levels; an item the server no longer has is left out.
    """
    session = records.current()
    facts = session.work_items
    loaded: list[int] = []
    for _ in range(ROUNDS):
        kept = facts.revisions()
        held = {r.id for r in kept}
        with store.connect(folder) as db:
            linked = {
                int(row[0]) for row in db.execute("SELECT work_item_id FROM pull_request_work_item")
            }
        wanted = linked | {r.parent_id for r in kept if r.parent_id is not None}
        absent = sorted(wanted - held - set(loaded))
        if not absent:
            break
        items = reader.work_items(absent, [*FIELDS, "System.TeamProject"])
        if not items:
            break
        known = facts.categories()
        for item in items:
            project = str(item["fields"].get("System.TeamProject", ""))
            kind = str(item["fields"].get("System.WorkItemType"))
            listed = {kind: reader.work_item_type_states(project, kind)}
            category, _ = categories(listed, known)
            facts.put_categories({k: v for k, v in category.items() if k not in known})
            known |= category
            revisions = _revisions(reader, project, int(item["id"]))
            if revisions is None:
                continue
            item_rows, state_rows = _rows(revisions, settings, category)
            facts.add([Revision(*r) for r in item_rows], [StateChange(*s) for s in state_rows])
        session.commit()
        loaded += [int(i["id"]) for i in items]
    return loaded


def command(
    settings: settings_module.Settings, dry_run: bool, as_json: bool, reload: bool = False
) -> tuple[int, str]:
    """Run the load from the command: the credential, the client, the store, the report file."""
    try:
        collection, _ = settings.require_work_tracking()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = credentials.secret(settings.token_variable)
    if not token:
        raise Failure(credentials.missing(settings.token_variable))
    client = Client(collection, token)
    try:
        if layout.store(settings.folder).is_file():
            store.create(settings.folder)
        result = load(settings, client, settings.folder, dry_run, reload)
    except (CredentialRefused, Unreachable, ServerError, store.NoStore, store.NotAStore) as error:
        raise Failure(str(error)) from error
    except store.StoreBusy as error:
        raise Failure(str(error)) from error
    note = ""
    if not dry_run:
        note = output.keep(
            settings.output_folder, result.loader, result.started, report.as_json(result)
        )
    code = 1 if result.flagged() else 0
    return code, report.as_json(result) if as_json else output.with_note(report.text(result), note)
