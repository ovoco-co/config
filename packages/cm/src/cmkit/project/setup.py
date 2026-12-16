"""Compare the project's process with what the settings file needs, and add what it lacks."""

import json
from dataclasses import dataclass
from typing import Any, Protocol

from cmkit import settings as settings_module
from cmkit import signin, table
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.errors import Failure
from cmkit.project import access

__all__ = ["Client", "command"]

TYPE, STATE, FIELD, RULE = "Work item type", "State", "Field", "Rule"
PRESENT, ABSENT, DIFFERENT, ADDED = "present", "absent", "different", "added"
COPY, MAKE_TYPE, ADD_STATE = "copy type", "make type", "add state"
MAKE_FIELD, ADD_FIELD, ADD_RULE = "make field", "add field", "add rule"
APPROVED_CATEGORY, WITHDRAWN_CATEGORY = "Proposed", "Removed"
FORM_GROUP = "Configuration management"
CUSTOM = "Custom."


@dataclass(frozen=True)
class Item:
    """A type, state, field, or rule the settings file needs, on the work item type it names."""

    kind: str
    type: str
    name: str
    category: str = ""
    group: str = ""


@dataclass(frozen=True)
class Kind:
    """A work item type of the process, with its states, fields, and rules."""

    reference: str
    name: str
    customization: str
    states: tuple[str, ...]
    fields: tuple[str, ...]
    rules: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class Process:
    """The project's process, its types, the collection's fields, and the approver group's id."""

    id: str
    name: str
    customization: str
    projects: tuple[str, ...]
    types: tuple[Kind, ...]
    fields: tuple[str, ...]
    group: str | None
    group_names: dict[str, str]
    project: str
    html_fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class Result:
    """An item with its result, what differs or what to make first, and whether the kit adds it."""

    item: Item
    result: str
    detail: str
    addable: bool


@dataclass(frozen=True)
class Step:
    """One write: its action, the work item type it is on, and the name it adds."""

    action: str
    type: str
    name: str
    category: str = ""


class SystemProcess(Exception):
    """The project is on a system process, which takes no change."""


def _unique(names: list[str]) -> list[str]:
    seen: list[str] = []
    for name in names:
        if name and name.casefold() not in (s.casefold() for s in seen):
            seen.append(name)
    return seen


def needed(found: settings_module.Settings) -> list[Item]:
    """Return the types, then the states, fields, and rules the settings file needs."""
    approving = _unique([*found.change_types, "Bug", found.service_change_type])
    types = _unique(
        [
            *found.change_types,
            "Bug",
            found.feature_type,
            found.service_request_type,
            found.service_change_type,
        ]
    )
    items = [Item(TYPE, name, name) for name in types]
    for name in approving:
        items.append(Item(STATE, name, found.approved_state, APPROVED_CATEGORY))
        items.extend(Item(STATE, name, s, WITHDRAWN_CATEGORY) for s in found.withdrawn_states)
    wanted = [
        (found.feature_type, list(found.field_map.values())),
        (found.feature_type, [found.design_document_field, found.atc_requirement_field]),
        (found.service_request_type, [found.service_field]),
        (found.service_change_type, [found.service_change_field]),
        *(
            (kind, [found.proposed_fix_field, found.workaround_field])
            for kind in _unique(["Bug", *found.change_types])
            if found.svd_sections_folder
        ),
    ]
    for kind, fields in wanted:
        items.extend(Item(FIELD, kind, f) for f in fields if kind and f)
    items.extend(
        Item(RULE, name, found.approved_state, group=found.approver_group) for name in approving
    )
    return items


def _kind(process: Process, name: str) -> Kind | None:
    return next((k for k in process.types if k.name.casefold() == name.casefold()), None)


def _restricting(kind: Kind, state: str) -> list[str]:
    groups: list[str] = []
    for rule in kind.rules:
        if rule.get("isDisabled"):
            continue
        actions = rule.get("actions") or []
        if not any(
            a.get("actionType") == "disallowValue"
            and a.get("targetField") == "System.State"
            and str(a.get("value", "")).casefold() == state.casefold()
            for a in actions
        ):
            continue
        groups.extend(
            str(c.get("value"))
            for c in rule.get("conditions") or []
            if c.get("conditionType") == "whenCurrentUserIsNotMemberOfGroup"
        )
    return groups


def _rule(item: Item, kind: Kind | None, process: Process) -> Result:
    groups = _restricting(kind, item.name) if kind else []
    if process.group is not None and process.group in groups:
        return Result(item, PRESENT, "", False)
    if groups:
        names = ", ".join(process.group_names.get(g, g) for g in groups)
        detail = f"restricts {item.name} to {names}; the approver group is {item.group}"
        return Result(item, DIFFERENT, detail, False)
    if process.group is None:
        return Result(
            item, ABSENT, f"make the group [{process.project}]\\{item.group} first", False
        )
    return Result(item, ABSENT, "", True)


def _field(item: Item, kind: Kind | None, process: Process) -> Result:
    if kind and item.name.casefold() in (f.casefold() for f in kind.fields):
        return Result(item, PRESENT, "", False)
    if item.name.casefold() in (f.casefold() for f in process.fields):
        return Result(item, ABSENT, "", True)
    if item.name.startswith(CUSTOM):
        detail = f"the kit makes the text field {item.name[len(CUSTOM) :]}"
        return Result(item, ABSENT, detail, True)
    return Result(item, ABSENT, "a field of the server's own; the kit adds none", False)


def compare(items: list[Item], process: Process) -> list[Result]:
    """Compare each item with the process.

    Outcomes: a type, state, or field the process has is present, and one it lacks is absent and
    added; a field of the server's own that the collection lacks is absent and not added; a rule
    naming the approver group is present, one naming another group is different, and none is
    absent, added only where the server has the group.
    """
    results = []
    for item in items:
        kind = _kind(process, item.type)
        if item.kind == TYPE:
            results.append(Result(item, PRESENT if kind else ABSENT, "", kind is None))
        elif item.kind == STATE:
            has = kind is not None and item.name.casefold() in (s.casefold() for s in kind.states)
            results.append(Result(item, PRESENT if has else ABSENT, "", not has))
        elif item.kind == FIELD:
            results.append(_field(item, kind, process))
        else:
            results.append(_rule(item, kind, process))
    return results


def steps(results: list[Result], process: Process) -> list[Step]:
    """Return the writes for the items to add: types, then states, fields, and rules.

    Outcomes: a type the process takes unchanged is copied before the first change to it; a type
    the process lacks is made; a field the collection lacks is made before it is added.
    """
    adding = [r for r in results if r.result == ABSENT and r.addable]
    changed = {r.item.type.casefold() for r in adding if r.item.kind != TYPE}
    found: list[Step] = []
    for result in (r for r in results if r.item.kind == TYPE):
        kind = _kind(process, result.item.type)
        if result in adding:
            found.append(Step(MAKE_TYPE, result.item.type, result.item.type))
        elif kind and kind.customization == "system" and kind.name.casefold() in changed:
            found.append(Step(COPY, kind.name, kind.reference))
    for result in (r for r in adding if r.item.kind == STATE):
        found.append(Step(ADD_STATE, result.item.type, result.item.name, result.item.category))
    for result in (r for r in adding if r.item.kind == FIELD):
        if result.item.name.casefold() not in (f.casefold() for f in process.fields):
            found.append(Step(MAKE_FIELD, result.item.type, result.item.name))
        found.append(Step(ADD_FIELD, result.item.type, result.item.name))
    found.extend(Step(ADD_RULE, r.item.type, r.item.name) for r in adding if r.item.kind == RULE)
    return found


class Writer(Protocol):
    """The server writes the setup makes."""

    def copy_type(self, process: str, parent: str) -> str: ...

    def make_type(self, process: str, name: str) -> str: ...

    def add_state(self, process: str, kind: str, name: str, category: str) -> None: ...

    def make_field(self, name: str, reference: str) -> None: ...

    def add_field(self, process: str, kind: str, reference: str) -> None: ...

    def add_rule(self, process: str, kind: str, state: str, group: str) -> None: ...

    def layout(self, process: str, kind: str) -> dict[str, Any]: ...

    def add_form_group(
        self, process: str, kind: str, page: str, section: str, label: str
    ) -> str: ...

    def add_control(self, process: str, kind: str, group: str, reference: str) -> None: ...

    def add_html_group(
        self, process: str, kind: str, page: str, section: str, reference: str
    ) -> None: ...


def _place(writer: Writer, process: str, kind: str, groups: dict[str, str]) -> str:
    if kind not in groups:
        page, section, group = form_place(writer.layout(process, kind))
        groups[kind] = group or writer.add_form_group(process, kind, page, section, FORM_GROUP)
    return groups[kind]


def apply(planned: list[Step], process: Process, writer: Writer) -> list[Step]:
    """Send each write to the type's reference name, the one a copy or a new type was given.

    Outcomes: the steps in order, each sent once; a field added is put on the type's form, in
    the kit's group, made once for the type where the form lacks it; an HTML field, which the
    server takes only in a group of its own, gets one; the steps done, returned.
    """
    references = {k.name.casefold(): k.reference for k in process.types}
    groups: dict[str, str] = {}
    made: list[str] = []
    done: list[Step] = []
    for step in planned:
        key = step.type.casefold()
        if step.action == COPY:
            references[key] = writer.copy_type(process.id, step.name)
        elif step.action == MAKE_TYPE:
            references[key] = writer.make_type(process.id, step.name)
        elif step.action == ADD_STATE:
            writer.add_state(process.id, references[key], step.name, step.category)
        elif step.action == MAKE_FIELD:
            if step.name.casefold() not in made:
                writer.make_field(step.name[len(CUSTOM) :], step.name)
                made.append(step.name.casefold())
        elif step.action == ADD_FIELD:
            writer.add_field(process.id, references[key], step.name)
            if step.name.casefold() in process.html_fields:
                page, section, _ = form_place(writer.layout(process.id, references[key]))
                writer.add_html_group(process.id, references[key], page, section, step.name)
                done.append(step)
                continue
            group = _place(writer, process.id, references[key], groups)
            writer.add_control(process.id, references[key], group, step.name)
        else:
            writer.add_rule(process.id, references[key], step.name, str(process.group))
        done.append(step)
    return done


ADDS = {TYPE: MAKE_TYPE, STATE: ADD_STATE, FIELD: ADD_FIELD, RULE: ADD_RULE}


def mark(results: list[Result], done: list[Step]) -> list[Result]:
    """Return the results with each item a step added read as added."""
    written = {(s.action, s.type.casefold(), s.name.casefold()) for s in done}
    return [
        Result(r.item, ADDED, "", False)
        if (ADDS[r.item.kind], r.item.type.casefold(), r.item.name.casefold()) in written
        else r
        for r in results
    ]


def exit_code(results: list[Result]) -> int:
    """Return 1 where an item is absent or different, and 0 otherwise."""
    return 1 if any(r.result in (ABSENT, DIFFERENT) for r in results) else 0


def refuse_system(process: Process) -> None:
    """Raise SystemProcess where the project's process is a system process."""
    if process.customization == "system":
        raise SystemProcess(
            f"Project {process.project} uses the system process {process.name}, which takes no"
            " change; make an inherited process from it and move the project to it"
        )


def form_place(layout: dict[str, Any]) -> tuple[str, str, str | None]:
    """Return the first page, its first section, and the group the kit's fields go in, if any."""
    page = layout["pages"][0]
    section = page["sections"][0]
    group = next(
        (
            g["id"]
            for s in page["sections"]
            for g in s.get("groups") or []
            if g.get("label") == FORM_GROUP
        ),
        None,
    )
    return str(page["id"]), str(section["id"]), group


class Reader(Protocol):
    """The server reads the setup makes."""

    def project_process(self, project: str) -> str: ...

    def process(self, process: str) -> dict[str, Any]: ...

    def process_types(self, process: str) -> list[dict[str, Any]]: ...

    def process_states(self, process: str, kind: str) -> list[dict[str, Any]]: ...

    def process_fields(self, process: str, kind: str) -> list[dict[str, Any]]: ...

    def process_rules(self, process: str, kind: str) -> list[dict[str, Any]]: ...

    def fields(self) -> list[dict[str, Any]]: ...

    def group_id(self, project: str, group: str) -> str | None: ...

    def identity_names(self, ids: list[str]) -> dict[str, str]: ...


def read(found: settings_module.Settings, reader: Reader) -> Process:
    """Read the project's process, the types the settings file names, and the approver group."""
    _, project = found.require_work_tracking()
    named = {i.type.casefold() for i in needed(found)}
    process_id = reader.project_process(project)
    info = reader.process(process_id)
    kinds = []
    for entry in reader.process_types(process_id):
        if str(entry["name"]).casefold() not in named:
            continue
        reference = str(entry["referenceName"])
        kinds.append(
            Kind(
                reference,
                str(entry["name"]),
                str(entry.get("customization", "")),
                tuple(str(s["name"]) for s in reader.process_states(process_id, reference)),
                tuple(
                    str(f["referenceName"]) for f in reader.process_fields(process_id, reference)
                ),
                tuple(reader.process_rules(process_id, reference)),
            )
        )
    ids = sorted({g for k in kinds for g in _restricting(k, found.approved_state)})
    collection_fields = reader.fields()
    return Process(
        process_id,
        str(info.get("name", "")),
        str(info.get("customizationType", "")),
        tuple(str(p["name"]) for p in info.get("projects") or []),
        tuple(kinds),
        tuple(str(f["referenceName"]) for f in collection_fields),
        reader.group_id(project, found.approver_group),
        reader.identity_names(ids),
        project,
        tuple(
            str(f["referenceName"]).casefold()
            for f in collection_fields
            if str(f.get("type", "")).casefold() == "html"
        ),
    )


def _label(item: Item) -> str:
    if item.kind == TYPE:
        return item.kind
    if item.kind == RULE:
        return f"Rule on {item.name}"
    return f"{item.kind} {item.name}"


def _rows(results: list[Result]) -> list[dict[str, str]]:
    return [
        {"Type": r.item.type, "Item": _label(r.item), "Result": r.result, "Detail": r.detail}
        for r in results
    ]


def check_access(
    found: settings_module.Settings, client: Client, write: bool
) -> tuple[list[access.Row], list[access.Row]]:
    """Read the groups and permissions, add the absent ones with write, and return the rows."""
    _, project = found.require_work_tracking()
    wanted = access.wanted_groups(found)
    groups = access.read_groups(client, project)
    group_rows = access.compare_groups(wanted, groups)
    if write:
        done = access.apply_groups(group_rows, wanted, groups, client)
        group_rows = access.mark(group_rows, done)
        if done:
            groups = access.read_groups(client, project)
    needs, kept = access.permission_needs(found, groups, access.build_service(found, client))
    repositories = access.read_repositories(found, needs, client)
    rows = access.compare_permissions(needs, kept, repositories)
    if write:
        rows = access.mark(rows, access.apply_permissions(rows, client))
    return group_rows, rows


def _group_rows(rows: list[access.Row]) -> list[dict[str, str]]:
    return [
        {"Group": r.subject, "Item": r.item, "Result": r.result, "Detail": r.detail} for r in rows
    ]


def _permission_rows(rows: list[access.Row]) -> list[dict[str, str]]:
    return [
        {
            "Repository": r.subject,
            "Holder": r.holder,
            "Permission": r.item,
            "Result": r.result,
            "Detail": r.detail,
        }
        for r in rows
    ]


def command(found: settings_module.Settings, write: bool, as_json: bool) -> tuple[int, str]:
    """Run the setup from the command: print the items, groups, and permissions; exit 0, 1, or 2."""
    try:
        collection, _ = found.require_work_tracking()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = signin.token(found.auth, found.token_variable)
    if not token:
        raise Failure(signin.missing(found.auth, found.token_variable))
    client = Client(collection, token, bearer=signin.bearer(found.auth))
    try:
        group_rows, permission_rows = check_access(found, client, write)
        process = read(found, client)
        refuse_system(process)
        results = compare(needed(found), process)
        done = apply(steps(results, process), process, client) if write else []
    except (CredentialRefused, Unreachable, ServerError, SystemProcess) as error:
        raise Failure(str(error)) from error
    marked = mark(results, done)
    unsettled = any(r.result in (ABSENT, DIFFERENT) for r in [*group_rows, *permission_rows])
    code = 1 if unsettled else exit_code(marked)
    rows, groups, permissions = (
        _rows(marked),
        _group_rows(group_rows),
        _permission_rows(permission_rows),
    )
    if as_json:
        body = {
            "process": process.name,
            "projects": list(process.projects),
            "rows": rows,
            "groups": groups,
            "permissions": permissions,
        }
        return code, json.dumps({**body, "exit": code}, indent=2)
    head = f"Process {process.name}, on the projects {', '.join(process.projects)}"
    parts = [head, table.render(rows), "", "Groups", table.render(groups)]
    if permissions:
        parts += ["", "Repository permissions", table.render(permissions)]
    return code, "\n".join(parts)
