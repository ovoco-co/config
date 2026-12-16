"""The requirements trace and the traceability matrix of a release."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.atc import atc
from cmkit.change import listing, rule
from cmkit.database import records
from cmkit.release import contents, history
from cmkit.status.traces import Table, Trace
from cmkit.store import store

LOADS = (*contents.LOADS, atc.LOADER)
LOADED = "tags, work-items, code, and collect loads"
TRACE_COLUMNS = [
    "Change",
    "Work items",
    "Requirement",
    "Design elements",
    "Pull requests",
    "Commits",
]
MATRIX_COLUMNS = [
    "Change request",
    "Category",
    "Change",
    "Title",
    "Specification trace",
    "Requirement trace",
    "Requirements paper",
    "Design paper",
    "Code and unit test",
    "Test plan traces",
    "Verification method",
]
Latest = dict[str, list[tuple[Any, ...]]]


@dataclass
class Change:
    """One change a release installs, with what the kit's record ties to it."""

    id: int
    title: str = ""
    number: str = ""
    category: str = ""
    work_items: list[int] = field(default_factory=list)
    requirements: list[str] = field(default_factory=list)
    pull_requests: list[int] = field(default_factory=list)
    commits: list[str] = field(default_factory=list)


def named(value: str) -> list[str]:
    """Return the requirements a work item's field names, divided by commas or semicolons."""
    return [part.strip() for part in re.split(r"[,;]+", value) if part.strip()]


def category(mapped: str, name: str) -> str:
    """Return a change request's category: the mapped export field the settings file names."""
    try:
        values = json.loads(mapped or "{}")
    except ValueError:
        return ""
    return str(values.get(name, "")) if name and isinstance(values, dict) else ""


def _join(values: list[Any], by: str = ", ") -> str:
    return by.join(str(value) for value in dict.fromkeys(values) if value not in ("", None))


def _requirement_rows(table: str, traced: bool = False) -> list[tuple[str, tuple[str, str], Any]]:
    """Return one evidence table's rows that name a requirement, with their run, as kept.

    A row's run is when it was stored and its folder; a row of a run not loaded is left out,
    and with traced, a design link that is not a trace.
    """
    facts = records.current().facts
    stored = {r["folder"]: str(r["stored_at"] or "") for r in facts.rows("atc_run")}
    return [
        (str(r["requirement"]), (stored[r["folder"]], str(r["folder"])), r)
        for r in facts.rows(table)
        if r["requirement"]
        and r["folder"] in stored
        and (not traced or r.get("relation") == "traced")
    ]


def spellings() -> dict[str, str]:
    """Return each requirement ATC has, as the latest run that has it spells it.

    ATC has a requirement that a loaded run names in its requirements, its implementation
    rows, its verification links, or its traced design links. The latest run is the one
    stored last.
    """
    newest: dict[str, tuple[tuple[str, str], str]] = {}
    for table, traced in (
        ("atc_requirement_parent", False),
        ("atc_implementation", False),
        ("atc_verification", False),
        ("atc_design", True),
    ):
        for name, run, _ in _requirement_rows(table, traced):
            key = sheet.key(name)
            if key not in newest or run > newest[key][0]:
                newest[key] = (run, str(name))
    return {key: name for key, (_, name) in newest.items()}


def changes(
    db: Any, settings: settings_module.Settings, tag: str
) -> tuple[str | None, list[Change]]:
    """Return the earlier tag and the changes a release installs, in id order.

    A change has the work items the release's completed pull requests link that lead to it,
    the requirements those work items name, the pull requests, and the commits they tie. A
    requirement reads as ATC spells it, and as the work item spells it where ATC has none
    of that name.
    """
    earlier, added = contents.span(db, tag, None)
    items, titles, _ = listing.facts()
    prs, brought = listing.pull_requests(settings=settings)
    ties = rule.tie(prs, brought)
    requested = {
        int(feature): (
            str(number),
            str(recorded or "") or category(str(mapped or ""), settings.category_field),
        )
        for number, mapped, feature, recorded in (
            (r["number"], r["fields"], r["feature_id"], r["category"])
            for r in records.current().facts.rows("change_request")
            if r["feature_id"] is not None
        )
    }
    stated = {
        held.work_item_id: held.value
        for held in records.current().work_items.fields(settings.atc_requirement_field)
    }
    spelled = spellings()
    found: dict[int, Change] = {}
    for commit in sorted(added):
        for pr in (prs[i] for i in ties.get(commit, []) if prs[i].status == "completed"):
            for link in pr.links:
                lead = rule.walk(link, items, settings.change_types)
                if lead is None:
                    continue
                number, kind = requested.get(lead, ("", ""))
                change = found.setdefault(
                    lead, Change(lead, titles.get(lead, ""), number, kind, [lead])
                )
                change.work_items.append(link)
                change.pull_requests.append(pr.id)
                change.commits.append(commit)
    for change in found.values():
        change.work_items = sorted(set(change.work_items))
        change.pull_requests = sorted(set(change.pull_requests))
        change.commits = sorted(set(change.commits))
        names = [name for item in change.work_items for name in named(stated.get(item, ""))]
        first: dict[str, str] = {}
        for name in names:
            first.setdefault(sheet.key(name), spelled.get(sheet.key(name), name))
        change.requirements = list(first.values())
    return earlier, [found[key] for key in sorted(found)]


def latest(table: str, columns: tuple[str, ...], traced: bool = False) -> Latest:
    """Return each requirement's rows of one evidence table, from the latest run with any.

    The latest run is the one stored last among the loaded runs that have a row for the
    requirement.
    """
    newest: dict[str, tuple[str, str]] = {}
    kept: Latest = {}
    for name, run, row in _requirement_rows(table, traced):
        key = sheet.key(name)
        if key not in newest or run > newest[key]:
            newest[key], kept[key] = run, []
        if run == newest[key]:
            kept[key].append(tuple(row[c] for c in columns))
    return kept


def _span(tag: str, earlier: str | None) -> str:
    return f"{tag} since {earlier or 'the start'}"


def requirements_trace(settings: settings_module.Settings, folder: Path, tag: str) -> Trace:
    """Return each change a release installs with its requirements and what delivered it.

    Outcomes: a row for each change and each requirement its work items name, with the design
    elements of the latest run that traces the requirement; one row with blank cells for a
    change that names no requirement; a statement that names each part of the trace with no
    rows; flagged when the release installs no change; NoLoad; NoTag.
    """
    with store.connect(folder) as db:
        as_of = history.as_of(db, LOADS)
        earlier, found = changes(db, settings, tag)
        designs = latest("atc_design", ("design_element",), traced=True)
    rows = []
    for change in found:
        for name in change.requirements or [""]:
            elements = sorted(str(row[0]) for row in designs.get(sheet.key(name), []))
            values = (
                change.id,
                _join(change.work_items),
                name,
                _join(elements),
                _join(change.pull_requests),
                _join([commit[:8] for commit in change.commits]),
            )
            rows.append(dict(zip(TRACE_COLUMNS, values, strict=True)))
    naming = sum(1 for change in found if change.requirements)
    reaching = len({row["Change"] for row in rows if row["Design elements"]})
    empty = [
        *([] if found else ["changes"]),
        *([] if naming else ["requirements named on a work item"]),
        *([] if reaching else ["design traces"]),
    ]
    if found:
        statement = (
            f"{_span(tag, earlier)}: {len(found)} changes, {naming} naming a requirement,"
            f" {reaching} reaching a design element."
        )
    else:
        statement = f"{tag} installs no change, so no change can be traced."
    if empty:
        statement += f" Parts of the trace with no rows for the release: {', '.join(empty)}."
    if not settings.atc_requirement_field:
        statement += " The settings file names no atc.requirement_field."
    table = Table("trace", "Requirements Trace", TRACE_COLUMNS, rows)
    return Trace(as_of, LOADED, statement, [table], not found)


def rows(
    found: list[Change], parents: Latest, links: Latest, designs: Latest
) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """Return the matrix's row for each change, and the three lists under it.

    Outcomes per change: its eleven cells; a row in `unverified` for each of its requirements
    with no test case; a row in `untraced` when it names no requirement; a row in
    `unassigned` when it has no completed pull request.
    """
    matrix_rows = []
    lists: dict[str, list[dict[str, Any]]] = {"unverified": [], "untraced": [], "unassigned": []}
    for change in found:
        traced, methods, tests, elements = [], [], [], []
        for name in change.requirements:
            key = sheet.key(name)
            for parent, method, belongs in parents.get(key, []):
                traced += [f"{belongs} {parent}"] if parent and belongs else []
                methods.append(method)
            verifying = [row for row in links.get(key, []) if row[0]]
            tests += [" ".join(str(part) for part in row if part) for row in verifying]
            elements += sorted(str(row[0]) for row in designs.get(key, []))
            if not verifying:
                lists["unverified"].append({"Requirement": name, "Change": change.id})
        if not change.requirements:
            lists["untraced"].append({"Change": change.id})
        if not change.pull_requests:
            lists["unassigned"].append({"Change": change.id})
        code = f"{change.id}, pull request {_join(change.pull_requests)}"
        values = (
            change.number,
            change.category,
            change.id,
            change.title,
            _join(traced, "; "),
            _join(change.requirements, "; "),
            change.id,
            _join(elements, "; ") or "none",
            code if change.pull_requests else "",
            _join(tests, "; "),
            _join(methods, "; "),
        )
        matrix_rows.append(dict(zip(MATRIX_COLUMNS, values, strict=True)))
    return matrix_rows, lists


def matrix(settings: settings_module.Settings, folder: Path, tag: str) -> Trace:
    """Return the traceability matrix of a release with the three lists under it.

    Outcomes: one row for each change the release installs, in id order; flagged when a list
    has a row; NoLoad; NoTag.
    """
    with store.connect(folder) as db:
        as_of = history.as_of(db, LOADS)
        earlier, found = changes(db, settings, tag)
        parents = latest(
            "atc_requirement_parent", ("parent", "verification_method", "specification")
        )
        links = latest("atc_verification", ("test_case", "procedure", "sub_case", "result"))
        designs = latest("atc_design", ("design_element",), traced=True)
    matrix_rows, lists = rows(found, parents, links, designs)
    statement = (
        f"{_span(tag, earlier)}: {len(found)} changes."
        f" {len(lists['unverified'])} requirements with no test case,"
        f" {len(lists['untraced'])} changes that name no requirement,"
        f" {len(lists['unassigned'])} changes with no completed pull request."
    )
    tables = [
        Table("matrix", "Traceability Matrix", MATRIX_COLUMNS, matrix_rows),
        Table(
            "unverified",
            "Requirements With No Test Case",
            ["Requirement", "Change"],
            lists["unverified"],
        ),
        Table("untraced", "Changes That Name No Requirement", ["Change"], lists["untraced"]),
        Table(
            "unassigned",
            "Changes With No Completed Pull Request",
            ["Change"],
            lists["unassigned"],
        ),
    ]
    return Trace(as_of, LOADED, statement, tables, any(lists.values()))
