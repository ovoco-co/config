"""The work item loader: reads a project from the server and writes the store."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from kitcore import credentials

from cmkit import output
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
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


VALUES = slice(9, 19)
STATE_INSERT = (
    "INSERT OR IGNORE INTO work_item_state"
    " (work_item_id, rev, state, changed_by, changed_at, changed_account) VALUES (?,?,?,?,?,?)"
)


def account_fills(rows: list[tuple[Any, ...]]) -> list[tuple[Any, ...]]:
    """Return the update that gives each held state row with no account the account it has.

    Outcomes: a row with an account gives its update, which changes a held row whose account is
    blank and no other; a row without one gives none.
    """
    return [(row[5], row[0], row[1]) for row in rows if row[5]]


def fills(
    rows: list[tuple[Any, ...]], held: dict[tuple[int, int], tuple[Any, ...]]
) -> list[tuple[Any, ...]]:
    """Return the update of each held revision whose values differ from those it holds.

    The values are the area, points, severity, state category, increment, change type, cause,
    board priority, found in release, and duplicate of.
    Outcomes: a revision the store lacks gives none, being inserted instead; a held revision whose
    values are those it holds gives none.
    """
    return [
        (*row[VALUES], row[0], row[1])
        for row in rows
        if (row[0], row[1]) in held and tuple(row[VALUES]) != held[(row[0], row[1])]
    ]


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
    """Read the project's work items and revisions and write the store once per revision.

    With reload, read every item's revisions and fill the values of the revisions the store has,
    and the account of each state change the store has without one.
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
    iterations = iteration_rows(reader.iterations(project))
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        held = {
            (str(row[0]), str(row[1])): str(row[2])
            for row in db.execute("SELECT type, state, category FROM work_item_state_category")
        }
        category, unlisted = categories(listed, held)
        had_paths = {str(row[0]) for row in db.execute("SELECT path FROM iteration")}
        db.execute(
            "DELETE FROM iteration WHERE path = ? OR substr(path, 1, length(?) + 1) = ? || ?",
            (project, project, project, "\\"),
        )
        db.executemany("INSERT INTO iteration (path, start, finish) VALUES (?,?,?)", iterations)
        db.executemany(
            "INSERT OR REPLACE INTO work_item_state_category (type, state, category)"
            " VALUES (?,?,?)",
            [(kind, state, value) for (kind, state), value in sorted(category.items())],
        )
        stored = {
            int(row[0]): int(row[1])
            for row in db.execute("SELECT id, MAX(rev) FROM work_item GROUP BY id")
        }
        item_rows: list[tuple[Any, ...]] = []
        state_rows: list[tuple[Any, ...]] = []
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
            item_rows += new_items
            state_rows += new_states
        items = [i for i in items if int(i["id"]) not in gone]
        updates: list[tuple[Any, ...]] = []
        if reload:
            stored_values = {
                (int(r[0]), int(r[1])): tuple(r[2:])
                for r in db.execute(
                    "SELECT id, rev, area_path, story_points, severity, state_category,"
                    " planned_increment, change_type, cause, board_priority, found_in_release,"
                    " duplicate_of FROM work_item"
                )
            }
            updates = fills(item_rows, stored_values)
            before_accounts = db.total_changes
            db.executemany(
                "UPDATE work_item_state SET changed_account = ? WHERE work_item_id = ?"
                " AND rev = ? AND COALESCE(changed_account, '') = ''",
                account_fills(state_rows),
            )
            accounts_filled = db.total_changes - before_accounts
            db.executemany(
                "UPDATE work_item SET area_path = ?, story_points = ?, severity = ?,"
                " state_category = ?, planned_increment = ?, change_type = ?, cause = ?,"
                " board_priority = ?, found_in_release = ?, duplicate_of = ?"
                " WHERE id = ? AND rev = ?",
                updates,
            )
        before_items = db.execute("SELECT COUNT(*) FROM work_item").fetchone()[0]
        before_states = db.execute("SELECT COUNT(*) FROM work_item_state").fetchone()[0]
        db.executemany(
            "INSERT OR IGNORE INTO work_item"
            " (id, rev, type, title, state, parent_id, created, changed, iteration_path,"
            " area_path, story_points, severity, state_category, planned_increment, change_type,"
            " cause, board_priority, found_in_release, duplicate_of)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            item_rows,
        )
        db.executemany(
            "UPDATE work_item SET iteration_path = ?"
            " WHERE id = ? AND rev = ? AND iteration_path IS NULL",
            [
                (i["fields"]["System.IterationPath"], int(i["id"]), int(i["rev"]))
                for i in items
                if i["fields"].get("System.IterationPath") not in (None, "")
            ],
        )
        db.executemany(STATE_INSERT, state_rows)
        field_rows = [
            (int(i["id"]), name, str(i["fields"][name]), int(i["rev"]))
            for name in extra
            for i in items
            if i["fields"].get(name) not in (None, "")
        ]
        had = set(db.execute("SELECT work_item_id, field, value FROM work_item_field"))
        project_ids = json.dumps(sorted({int(i["id"]) for i in items} | set(ids)))
        for name in extra:
            db.execute(
                "DELETE FROM work_item_field WHERE field = ?"
                " AND work_item_id IN (SELECT value FROM json_each(?))",
                (name, project_ids),
            )
        db.executemany("INSERT INTO work_item_field VALUES (?,?,?,?)", field_rows)
        new = {
            "work_item": db.execute("SELECT COUNT(*) FROM work_item").fetchone()[0] - before_items,
            "work_item_state": db.execute("SELECT COUNT(*) FROM work_item_state").fetchone()[0]
            - before_states,
        }
        if reload:
            new["filled"] = len(updates)
            new["accounts_filled"] = accounts_filled
        read["iteration"] = len(iterations)
        new["iteration"] = sum(1 for row in iterations if row[0] not in had_paths)
        if extra:
            read[FIELD_ROWS] = len(field_rows)
            new[FIELD_ROWS] = sum(1 for row in field_rows if row[:3] not in had)
        known = set(stored) | {int(i["id"]) for i in items}
        parents_absent = sorted(
            int(i["id"])
            for i in items
            if i["fields"].get("System.Parent") is not None
            and int(i["fields"]["System.Parent"]) not in known
        )
        elsewhere = {
            int(row[0])
            for row in db.execute(
                "SELECT id FROM work_item WHERE COALESCE(area_path, '') <> ''"
                " AND area_path <> ? AND substr(area_path, 1, length(?) + 1) <> ? || ?",
                (project, project, project, "\\"),
            )
        }
        listed_ids = {int(i["id"]) for i in items}
        absent_from_server = sorted((set(stored) - listed_ids - elsewhere) | set(gone))
        duplicates_absent = sorted(
            {int(row[18]) for row in item_rows if row[18] is not None} - known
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
            db.rollback()
            return result
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (
                LOADER,
                started,
                result.finished,
                json.dumps({"read": read, "new": new, "fields": extra}),
            ),
        )
        db.commit()
    return result


ROUNDS = 5


def load_linked(settings: settings_module.Settings, reader: Reader, folder: Path) -> list[int]:
    """Load each linked work item or parent the store lacks, from its own project.

    The items are those a pull request links, or a stored item names as its parent, and the
    store lacks; the ids loaded are returned. A pull request can link a work item of another
    project than the one the load reads, as a User Story under a Feature of the settings
    repository's project. Outcomes: each such item is
    loaded with its revisions, and then its parent, up to five levels; an item the server no
    longer has is left out.
    """
    loaded: list[int] = []
    for _ in range(ROUNDS):
        with store.connect(folder) as db:
            held = {int(row[0]) for row in db.execute("SELECT DISTINCT id FROM work_item")}
            wanted = {
                int(row[0])
                for row in db.execute(
                    "SELECT work_item_id FROM pull_request_work_item"
                    " UNION SELECT parent_id FROM work_item WHERE parent_id IS NOT NULL"
                )
            }
        absent = sorted(wanted - held - set(loaded))
        if not absent:
            break
        items = reader.work_items(absent, [*FIELDS, "System.TeamProject"])
        if not items:
            break
        with store.connect(folder) as db:
            db.execute("BEGIN IMMEDIATE")
            known = {
                (str(row[0]), str(row[1])): str(row[2])
                for row in db.execute("SELECT type, state, category FROM work_item_state_category")
            }
            for item in items:
                project = str(item["fields"].get("System.TeamProject", ""))
                kind = str(item["fields"].get("System.WorkItemType"))
                listed = {kind: reader.work_item_type_states(project, kind)}
                category, _ = categories(listed, known)
                db.executemany(
                    "INSERT OR IGNORE INTO work_item_state_category (type, state, category)"
                    " VALUES (?,?,?)",
                    [(k, s, v) for (k, s), v in sorted(category.items())],
                )
                known |= category
                revisions = _revisions(reader, project, int(item["id"]))
                if revisions is None:
                    continue
                item_rows, state_rows = _rows(revisions, settings, category)
                db.executemany(
                    "INSERT OR IGNORE INTO work_item"
                    " (id, rev, type, title, state, parent_id, created, changed, iteration_path,"
                    " area_path, story_points, severity, state_category, planned_increment,"
                    " change_type, cause, board_priority, found_in_release, duplicate_of)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    item_rows,
                )
                db.executemany(STATE_INSERT, state_rows)
            db.commit()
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
        if workspace_module.store(settings.folder).is_file():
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
