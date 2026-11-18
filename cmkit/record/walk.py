"""Walk the manual's task order against a workspace folder and name the next step."""

import json
import sqlite3
from collections import Counter
from collections.abc import Callable, Mapping
from contextlib import closing
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from cmkit import __version__, table
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.change import listing, rule
from cmkit.excerpt import components
from cmkit.governance import findings
from cmkit.intake import listing as intake_listing
from cmkit.pipeline import atc, audit
from cmkit.record import store, types
from cmkit.release import audit as release_audit
from cmkit.release import baseline, history, kinds
from cmkit.status import moment, traces

KIT = "kit"
VALUES = "kit, values"
ELSEWHERE = "elsewhere"
DONE = "done"
FINDINGS = "findings"
NOT_DONE = "not done"
NOT_SEEN = "not seen"
LEFT_OUT = "left out"
START = "cm record start --clone <clone-folder>"
UNTYPED_SHOWN = 5
BRANCH_STEPS = ("S5", "S6", "S16")
NAMES_REPOSITORY = ("cm governance control",)
SERVER = ("record load", "intake create")
TRACES = ("unimplemented", "test-trace", "requirements-trace", "matrix", "parents")
OTHER_WORK: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ("Site expectations", (("", "site_expected"),)),
    ("Installs", (("", "install"),)),
    (
        "Documents",
        (
            ("", "document_revision"),
            ("", "document_review"),
            ("", "submission"),
            ("", "contract_deliverable"),
        ),
    ),
    ("Transfers", (("", "transfer"),)),
    ("Receipts", (("", "receipt"),)),
    ("Warehouse", ()),
    ("Shared Services", (("", "service"),)),
    ("Map rows", (("", "component_map"),)),
    ("Component lists", (("", "excerpt"), ("marks", "excerpt_mark"))),
)
REFUSALS = (
    moment.NoLoad,
    history.NoTag,
    listing.NoCommits,
    listing.NoWorkItems,
    settings_module.SettingMissing,
    findings.Refused,
    release_audit.UnknownRepository,
)


class Unreadable(Exception):
    """The settings file or the store cannot be read; the message names it."""


@dataclass
class State:
    """A step's state, with the text that shows it and its command where it is not done."""

    state: str
    shown_by: str = ""
    findings: str = ""
    command: str = ""
    argv: list[str] = field(default_factory=list)
    kind: str = ""


@dataclass
class Folder:
    """What a step's check reads: the folder, its Settings, its store, and the environment."""

    path: Path
    settings: settings_module.Settings
    db: sqlite3.Connection
    environ: Mapping[str, str]
    tag: str | None
    states: dict[str, State] = field(default_factory=dict)

    def rows(self, sql: str, values: tuple[Any, ...] = ()) -> list[Any]:
        """Return the rows of a read of the store."""
        return list(self.db.execute(sql, values))

    def loaded(self, loader: str) -> str:
        """Return the finish time of the loader's latest run that wrote, or blank."""
        try:
            return moment.of(self.db, loader)
        except moment.NoLoad:
            return ""

    def reports(self, start: str, tag: str = "") -> bool:
        """Return whether the output folder's reports have a file whose name starts so."""
        folder = self.settings.output_folder / "reports"
        if not folder.is_dir():
            return False
        marked = release_audit.safe(tag)
        return any(
            p.name.startswith(start) and (not tag or f"-{marked}-" in p.name)
            for p in folder.iterdir()
        )


INSTALLATION = "Installation"
CONFIGURATION = "Configuration"
USER_GUIDE = "User-Guide"
CHAPTERS = "cm-kit"

Check = Callable[[Folder], State]
Applies = Callable[[Folder], bool]


@dataclass(frozen=True)
class Step:
    """One step of the walk: its order, its page and the page's part, its kind, and its check.

    `heading` is the section of the page the step is in, blank where the step is the whole page.
    `was` is the title the step had before the manual had parts. A settings file may still name it.
    """

    key: str
    page: str
    kind: str
    applies: Applies
    check: Check
    section: str = USER_GUIDE
    heading: str = ""
    was: str = ""
    repository: str = ""

    @property
    def name(self) -> str:
        """Return the step's own name: its section of the page, or the page itself."""
        return self.heading or self.page

    @property
    def names(self) -> tuple[str, ...]:
        """Return each name a settings file may give the step."""
        return tuple(n for n in (self.name, self.was) if n)

    @property
    def title(self) -> str:
        """Return the step's name, with the repository it was checked for where it names one."""
        return f"{self.name} ({self.repository})" if self.repository else self.name

    @property
    def place(self) -> str:
        """Return where the step is in the manual: its page, and its section of the page."""
        return f"{self.page}, under {self.heading}" if self.heading else self.page

    @property
    def file(self) -> str:
        """Return the page file in its part folder, where a User Guide chapter is in cm-kit's."""
        name = self.page.replace(" ", "-") + ".md"
        return f"{CHAPTERS}/{name}" if self.section == USER_GUIDE else name


def _run(command: str, kind: str = KIT, argv: list[str] | None = None) -> State:
    words = command.removeprefix("cm ").split()
    return State(NOT_DONE, command=command, kind=kind, argv=words if argv is None else argv)


def _values(command: str) -> State:
    return State(NOT_DONE, command=command, kind=VALUES)


def _page() -> State:
    return State(NOT_DONE, kind=ELSEWHERE)


def _counted(rows: list[str], noun: str, total: int | None = None) -> str:
    counts = sorted(Counter(rows).items())
    whole = len(rows) if total is None else total
    return f"{whole} {noun}: " + ", ".join(f"{name} {n}" for name, n in counts)


def _always(found: Folder) -> bool:
    return True


def _tracking(found: Folder) -> bool:
    return bool(found.settings.collection)


def _code(found: Folder) -> bool:
    return bool(found.settings.repository)


def _atc(found: Folder) -> bool:
    return bool(found.settings.atc_evidence_store)


def _code_loaded(found: Folder) -> bool:
    return _code(found) and bool(found.loaded("code"))


def _items_loaded(found: Folder) -> bool:
    return bool(found.loaded("work-items"))


def _tagged(found: Folder) -> bool:
    return found.tag is not None


def _kit(found: Folder) -> State:
    return State(DONE, f"cm {__version__}", kind=KIT)


def _set_up(found: Folder) -> State:
    shown = f"{found.settings.name}, {found.settings.network}"
    return State(DONE, f"{shown}, {len(types.RECORD_TYPES)} record types", kind=KIT)


def _token(found: Folder) -> State:
    variable = found.settings.token_variable
    if found.environ.get(variable):
        return State(DONE, f"{variable} is set")
    finished = found.loaded("work-items") or found.loaded("code")
    if finished:
        return State(DONE, f"a load from the server finished {finished}")
    return _page()


def _filled(found: Folder) -> State:
    """Return the state of the filled manual.

    Outcomes: done where the copy is as new as the settings file; not done, with the reason,
    where the copy is older than the settings file; not done where there is no copy.
    """
    copy = found.settings.output_folder / "manual" / "Manual.md"
    file = workspace_module.settings_file(found.settings.folder)
    stale = copy.is_file() and file.is_file() and copy.stat().st_mtime < file.stat().st_mtime
    if copy.is_file() and not stale:
        return State(DONE, "output/manual/Manual.md")
    docs = found.settings.manual.get("docs-folder")
    state = _run(f"cm record manual {docs}") if docs else _values("cm record manual <docs-folder>")
    if stale:
        state.findings = (
            f"output/manual/Manual.md is older than {settings_module.SETTINGS_FILE}; fill it again"
        )
    return state


def _work_items(found: Folder) -> State:
    finished = found.loaded("work-items")
    return (
        State(DONE, f"work-items load finished {finished}")
        if finished
        else _run("cm record load work-items")
    )


def _branch(found: Folder) -> State:
    finished = found.loaded("code")
    if not finished:
        return _run("cm record load code")
    try:
        rows = listing.rows(found.settings, found.path)
    except listing.NoCommits:
        return State(DONE, f"code load finished {finished}, 0 commits")
    except listing.NoWorkItems:
        return _run("cm record load work-items")
    shown = f"code load finished {finished}, {len(rows)} commits"
    flagged = [r["Status"] for r in rows if r["Status"] not in listing.PASSING]
    return State(FINDINGS, shown, _counted(flagged, "commits")) if flagged else State(DONE, shown)


def _policies(found: Folder) -> bool:
    return _code(found) and found.settings.policies is not None


def _policy_check(found: Folder) -> State:
    folder = found.settings.output_folder / "evidence"
    files = sorted(folder.glob("policies-*.json")) if folder.is_dir() else []
    if not files:
        return _run("cm pipeline policies")
    try:
        body = json.loads(files[-1].read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _run("cm pipeline policies")
    shown = f"policy check of {body.get('as_of', files[-1].name)}"
    if body.get("exit") == 0:
        return State(DONE, shown)
    rows = body.get("rows") or []
    return State(FINDINGS, shown, f"{len(rows)} policies not as stated")


def _control(found: Folder) -> State:
    line = (found.settings.repository or "", found.settings.integration_branch)
    for table_name, column, form, standing in (
        ("control_commit", "commit_id", "commit {}", " AND withdrawn_at IS NULL"),
        ("control_change", "controlled_from", "{}", ""),
    ):
        row = found.rows(
            f"SELECT {column}, decided_by FROM {table_name}"
            f" WHERE repository = ? COLLATE NOCASE AND branch = ?{standing}",
            line,
        )
        if row:
            value = str(row[0][0])
            value = value[:8] if column == "commit_id" else value
            return State(DONE, f"controlled from {form.format(value)}, by {row[0][1]}")
    return _values('cm governance control <day> --by "<name>" --reason "<reason>"')


def _collected(found: Folder) -> State:
    runs = found.rows("SELECT build_id FROM atc_run ORDER BY stored_at, folder")
    if not runs:
        return _run("cm pipeline collect")
    return State(DONE, f"{len(runs)} ATC runs, newest build {runs[-1][0]}")


def _pull_request_build(found: Folder) -> State:
    runs = found.rows(
        "SELECT build_id FROM atc_run WHERE branch LIKE ? ORDER BY stored_at, folder",
        (f"{atc.PULL}%",),
    )
    if not runs:
        return State(NOT_SEEN)
    return State(DONE, f"build {runs[-1][0]}, read from the evidence store")


def _unseen(found: Folder) -> State:
    return State(NOT_SEEN)


def _intake(found: Folder) -> bool:
    return bool(found.settings.export_type)


def _requirements(found: Folder) -> bool:
    return _intake(found) and bool(found.settings.atc_requirements)


def _converted(found: Folder) -> State:
    rows = intake_listing.rows(found.settings, found.path)
    if not rows:
        return _values("cm intake convert <export>")
    if any(r["Feature"] == "" for r in rows):
        return _run("cm intake create")
    features = ", ".join(str(r["Feature"]) for r in rows)
    return State(DONE, f"{len(rows)} change requests, Features {features}")


def _requirement_files(found: Folder) -> State:
    rows = intake_listing.rows(found.settings, found.path)
    if rows and all(r["Requirement file"] == "found" for r in rows):
        return State(DONE, f"{len(rows)} found")
    return _page()


def _traced(found: Folder) -> State:
    items, _, _ = listing.facts(found.db)
    prs, _ = listing.pull_requests(found.db, settings=found.settings)
    completed = found.rows(
        "SELECT id FROM pull_request WHERE status = 'completed' AND target_branch = ?"
        " AND (repository IS NULL OR repository = ? COLLATE NOCASE)"
        " ORDER BY closed_at DESC, id DESC",
        (found.settings.integration_branch, found.settings.repository),
    )
    for (pr_id,) in completed:
        changes = rule.changes_of(prs[int(pr_id)], items, found.settings.change_types)
        if changes:
            return State(DONE, f"pull request {pr_id}, change {changes[0]}")
    return _page()


def _audited(found: Folder) -> State:
    rows = audit.rows(found.settings, found.path).rows
    shown = f"{len(rows)} pull requests"
    flagged = [f for r in rows for f in str(r["Finding"]).split("; ") if f]
    with_findings = sum(1 for r in rows if r["Finding"])
    return (
        State(FINDINGS, shown, _counted(flagged, "pull requests", with_findings))
        if flagged
        else State(DONE, shown)
    )


def _status_reports(found: Folder) -> State:
    for name in ("changes", "approved", "reviews"):
        if not found.reports(f"status-{name}-"):
            return _run(f"cm status {name}")
    return State(DONE, "status-changes, status-approved, and status-reviews files")


def _tags(found: Folder) -> State:
    if not found.loaded("tags"):
        return _run("cm record load tags")
    if not found.tag:
        return _page()
    forms = found.settings.release_types
    untyped = (
        sorted(
            n for (n,) in found.rows("SELECT DISTINCT name FROM tag") if not kinds.kind(n, forms)
        )
        if forms
        else []
    )
    if untyped:
        shown = ", ".join(untyped[:UNTYPED_SHOWN]) + (
            ", and more" if len(untyped) > UNTYPED_SHOWN else ""
        )
        return State(FINDINGS, str(found.tag), f"{len(untyped)} tags fit no release type: {shown}")
    return State(DONE, str(found.tag))


def _release(found: Folder) -> State:
    tag = str(found.tag)
    if not found.reports("release-contents-", tag):
        return _run(f"cm release contents {tag}")
    ran = found.rows("SELECT result, ran_at FROM release_audit WHERE tag = ? ORDER BY id", (tag,))
    if not ran:
        return _run(f"cm release audit {tag}")
    result, at = ran[-1]
    shown = f"audit {result} at {at}"
    return State(FINDINGS, shown, shown) if result == "fail" else State(DONE, shown)


def _baseline(found: Folder) -> State:
    tag = str(found.tag)
    report = findings.rows(found.settings, found.path, tag, None)
    if report.may_ship:
        standing = baseline.confirmation(found.path, tag)
        if standing.state == "confirmed":
            return State(DONE, f"baseline confirmed by {standing.by} at {standing.at}")
        return _values(f"cm release confirm {tag} --by <name> --reason <reason>")
    dispositions = [str(r["Disposition"]) for r in report.rows]
    return State(FINDINGS, f"{len(report.rows)} findings", _counted(dispositions, "findings"))


def _declared(found: Folder) -> State:
    tag = str(found.tag)
    made = baseline.declaration(found.path, tag)
    if made is None:
        return _run(f"cm release problems {tag}")
    return State(DONE, f"problems declared on {made.day}: {len(made.problems)}")


def _trace_reports(found: Folder) -> State:
    tag = str(found.tag)
    if not traces.release_runs(found.db, tag):
        state = _page()
        state.findings = (
            f"No ATC run of {tag}'s commit is loaded; run ATC in a build of the tag's commit,"
            " then cm pipeline collect"
        )
        return state
    for name in TRACES:
        if not found.reports(f"status-{name}-", tag):
            return _run(f"cm status {name} {tag}")
    return State(DONE, "the five trace reports")


def _mapped(found: Folder) -> bool:
    return _tagged(found) and bool(found.rows("SELECT 1 FROM component_map LIMIT 1"))


def _excerpts(found: Folder) -> State:
    if not found.loaded("files"):
        return _run("cm record load files")
    tag = str(found.tag)
    rows = components.check(found.settings, found.path, tag, None)
    produced = sum(1 for r in rows if r["Excerpt"] == components.PRODUCED)
    shown = f"{produced} of {len(rows)} produced"
    if components.flagged(rows):
        flagged = [str(r["Excerpt"]) for r in rows if r["Excerpt"] != components.PRODUCED]
        state = State(FINDINGS, shown, _counted(flagged, "changes"))
        state.command = f"cm excerpt check {tag}"
        return state
    return State(DONE, shown)


def _scans(found: Folder) -> State:
    tag = str(found.tag)
    decided = found.rows(
        "SELECT kind, text FROM release_decision WHERE tag = ? AND kind <> 'baseline confirmed'"
        " ORDER BY decided_at",
        (tag,),
    )
    if found.rows("SELECT 1 FROM release_scan WHERE tag = ?", (tag,)) and decided:
        return State(DONE, f"{decided[-1][0]}: {decided[-1][1]}")
    return _values(f"cm release scans {tag} <sheet>")


def _media(found: Folder) -> State:
    tag = str(found.tag)
    count = len(found.rows("SELECT path FROM release_media WHERE tag = ?", (tag,)))
    return State(DONE, f"{count} files") if count else _values(f"cm release media {tag} <folder>")


def _svd_section(found: Folder) -> bool:
    return _tagged(found) and bool(found.settings.svd_sections_folder)


def _svd(found: Folder) -> State:
    tag = str(found.tag)
    folder = found.settings.output_folder / "reports"
    marked = release_audit.safe(tag)
    written = sorted(folder.glob(f"svd-{marked}-*.md")) if folder.is_dir() else []
    return State(DONE, written[-1].name) if written else _values(f"cm release svd {tag}")


def _bundle(found: Folder) -> State:
    tag = str(found.tag)
    row = found.rows("SELECT file FROM delivery_bundle WHERE tag = ?", (tag,))
    return (
        State(DONE, str(row[0][0]))
        if row
        else _values(f"cm document bundle {tag} --repository <clone-folder>")
    )


def _tagged_with_atc(found: Folder) -> bool:
    return _tagged(found) and _atc(found)


STEPS: tuple[Step, ...] = (
    Step("S1", "Kits", KIT, _always, _kit, INSTALLATION, was="Kit Installs"),
    Step(
        "S2",
        "Workspaces",
        VALUES,
        _always,
        _set_up,
        INSTALLATION,
        heading="cm-kit Workspace",
        was="Workspace Start",
    ),
    Step("S3b", "Filled Manuals", KIT, _always, _filled, INSTALLATION),
    Step("S3", "Tokens", ELSEWHERE, _tracking, _token, INSTALLATION),
    Step(
        "S4",
        "Records",
        KIT,
        _tracking,
        _work_items,
        heading="Work Item Load",
        was="Load The Work Items",
    ),
    Step(
        "S5",
        "Change Control",
        KIT,
        _code,
        _branch,
        heading="Branch List",
        was="Check A Branch Before Integration Testing",
    ),
    Step(
        "S6",
        "Governance",
        VALUES,
        _code,
        _control,
        heading="Control Change",
        was="Record The Control Change",
    ),
    Step("S8", "Build Agent", ELSEWHERE, _code, _pull_request_build, CONFIGURATION),
    Step("S9", "Pipelines", ELSEWHERE, _code, _pull_request_build, CONFIGURATION),
    Step("S10", "Pipelines", ELSEWHERE, _code, _unseen, CONFIGURATION, heading="Deployment Gate"),
    Step(
        "S9b",
        "Server Project",
        KIT,
        _policies,
        _policy_check,
        CONFIGURATION,
        heading="Policy Check",
        was="Check The Branch Policies",
    ),
    Step("S11", "ATC", ELSEWHERE, _atc, _pull_request_build, CONFIGURATION),
    Step(
        "S7",
        "Change Control",
        KIT,
        _atc,
        _collected,
        heading="ATC Runs",
        was="Use ATC With The Kit",
    ),
    Step(
        "S15",
        "ATC",
        ELSEWHERE,
        _atc,
        _unseen,
        CONFIGURATION,
        heading="Developer Computers",
        was="Developer Workstation",
    ),
    Step(
        "S13",
        "Change Requests",
        VALUES,
        _intake,
        _converted,
        heading="Change Request Export",
        was="Convert A Change Request Export",
    ),
    Step(
        "S14",
        "Change Requests",
        ELSEWHERE,
        _requirements,
        _requirement_files,
        heading="Requirement Files",
        was="Write Requirement Files From A Change Request Export",
    ),
    Step(
        "S16",
        "Development",
        ELSEWHERE,
        _code_loaded,
        _traced,
        heading="Branch And Pull Request",
        was="Branch And Open A Pull Request That Traces",
    ),
    Step(
        "S17",
        "ATC Files",
        ELSEWHERE,
        _atc,
        _unseen,
        heading="ATC Files For A Change",
        was="Write The ATC Files For A Change",
    ),
    Step(
        "S18",
        "Change Control",
        KIT,
        _code_loaded,
        _audited,
        heading="Unit Test Audit",
        was="Run The Unit Test Audit",
    ),
    Step(
        "S19",
        "Reports",
        KIT,
        _items_loaded,
        _status_reports,
        heading="Status Reports",
        was="Produce A Status Report",
    ),
    Step("S20", "Scheduled Checks", ELSEWHERE, _items_loaded, _unseen, CONFIGURATION),
    Step("S21", "Releases", ELSEWHERE, _code, _tags, heading="Release Tag", was="Tag A Release"),
    Step(
        "S22",
        "Releases",
        KIT,
        _tagged,
        _release,
        heading="Release Audit",
        was="Load And Audit A Release",
    ),
    Step(
        "S23",
        "Releases",
        KIT,
        _tagged,
        _baseline,
        heading="Baseline Audit",
        was="Run The Baseline Audit",
    ),
    Step(
        "S23b",
        "Releases",
        KIT,
        _tagged,
        _declared,
        heading="Known Problems",
        was="Declare The Problems A Release Ships With",
    ),
    Step(
        "S24",
        "Trace Reports",
        KIT,
        _tagged_with_atc,
        _trace_reports,
        was="Produce The Trace Reports Of A Release",
    ),
    Step(
        "S25",
        "Model Excerpts",
        KIT,
        _mapped,
        _excerpts,
        heading="Excerpt",
        was="Produce A Model Excerpt",
    ),
    Step(
        "S26",
        "Releases",
        VALUES,
        _tagged,
        _scans,
        heading="Scans And Promotion",
        was="Record Scan Results And The Promotion Decision",
    ),
    Step(
        "S27",
        "Release Delivery",
        VALUES,
        _tagged,
        _media,
        heading="Media",
        was="Record And Verify Media",
    ),
    Step(
        "S27b",
        "Release Delivery",
        VALUES,
        _svd_section,
        _svd,
        heading="Software Version Description",
        was="Write The Software Version Description",
    ),
    Step(
        "S28",
        "Release Delivery",
        VALUES,
        _tagged,
        _bundle,
        heading="Delivery Bundle",
        was="Build The Delivery Bundle",
    ),
)


@dataclass
class Walk:
    """The walked steps with their states, the next step, and what the walk names after it."""

    steps: list[tuple[Step, State]] = field(default_factory=list)
    tag: str | None = None
    other_work: list[str] = field(default_factory=list)
    token_note: str = ""

    no_server: bool = False
    output_folder: Path | None = None

    @property
    def next(self) -> tuple[Step, State] | None:
        """Return the first step whose state is not done, or None."""
        return next(((s, f) for s, f in self.steps if f.state == NOT_DONE), None)

    @property
    def unseen(self) -> list[Step]:
        """Return the steps done elsewhere that the folder does not show."""
        return [s for s, f in self.steps if f.state == NOT_SEEN]

    @property
    def exit(self) -> int:
        """Return 0 when each walked step is done, else 1."""
        return 1 if any(f.state in (NOT_DONE, FINDINGS) for _, f in self.steps) else 0


def newest_tag(db: sqlite3.Connection) -> str | None:
    """Return the tag whose commit is newest by its committer date, then by the tag's name."""
    tags = db.execute(
        "SELECT t.name, COALESCE(c.committer_date, '') FROM tag t LEFT JOIN \"commit\" c"
        " ON c.id = t.commit_id"
    ).fetchall()
    return max(tags, key=lambda t: (t[1], t[0]))[0] if tags else None


def _first(
    walked: Walk, folder: Path
) -> tuple[settings_module.Settings, sqlite3.Connection] | None:
    """Walk S1 and S2, and return the Settings and the store where S2 is done."""
    walked.steps.append((STEPS[0], State(DONE, f"cm {__version__}", kind=KIT)))
    try:
        found = settings_module.load(folder)
    except settings_module.NoSettingsFile:
        walked.steps.append((STEPS[1], _values(START)))
        return None
    except (settings_module.BadSettingsFile, settings_module.SettingMissing) as error:
        raise Unreadable(str(error)) from error
    if not workspace_module.store(folder).exists():
        walked.steps.append((STEPS[1], _run("cm record create")))
        return None
    try:
        db = store.connect(folder)
        db.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    except (store.NotAStore, store.StoreBusy) as error:
        raise Unreadable(str(error)) from error
    columns = {
        t.name: {r[1] for r in db.execute(f'PRAGMA table_info("{t.name}")')}
        for t in types.RECORD_TYPES
    }
    lacking = any(f.name not in columns[t.name] for t in types.RECORD_TYPES for f in t.fields)
    if lacking:
        db.close()
        walked.steps.append((STEPS[1], _run("cm record create")))
        return None
    if not store.later_keys_ready(db):
        db.close()
        walked.steps.append((STEPS[1], _run("cm workspace upgrade")))
        return None
    return found, db


def _other_work(found: Folder) -> list[str]:
    """Return each section of other work with its count of rows, or where the file names it."""
    named = []
    for section, record_types in OTHER_WORK:
        if section == "Warehouse":
            if found.settings.warehouse_server:
                named.append(section)
            continue
        counts: dict[str, int] = {}
        for label, record_type in record_types:
            count = found.rows(f'SELECT COUNT(*) FROM "{record_type}"')[0][0]
            counts[label] = counts.get(label, 0) + count
        if not counts.get(""):
            continue
        shown = [f"{section} {counts.pop('')}"] + [f"{n} {c}" for n, c in counts.items() if c]
        named.append(", ".join(shown))
    return named


def _for_each_repository(step: Step, found: Folder) -> list[tuple[Step, Folder]]:
    """Return the step once for each repository where it reads a branch and there are several.

    Outcomes: the step and the folder as they are for a step that reads no branch, or for one
    repository; otherwise the step named for each repository, with that repository's settings.
    """
    named = [name for name, _ in found.settings.repositories()]
    if step.key not in BRANCH_STEPS or len(named) < 2:
        return [(step, found)]
    return [
        (replace(step, repository=name), replace(found, settings=found.settings.as_code(name)))
        for name in named
    ]


def walk(folder: Path, environ: Mapping[str, str]) -> Walk:
    """Return the state of each step that applies to the folder, read without a write.

    Outcomes: a walk whose next step is the first not done; a walk with none, each step done or
    with findings; Unreadable for a settings file the kit cannot read or a store that is no store.
    """
    walked = Walk()
    first = _first(walked, folder)
    if first is None:
        return walked
    settings, db = first
    with closing(db):
        found = Folder(folder, settings, db, environ, newest_tag(db))
        walked.tag = found.tag
        walked.output_folder = settings.output_folder
        walked.steps.append((STEPS[1], STEPS[1].check(found)))
        walked.no_server = not _tracking(found) and not _code(found)
        kind = kinds.kind(found.tag, settings.release_types) if found.tag else ""
        leave_out = settings.release_leave_out.get(kind, []) if kind else []
        for step in STEPS[2:]:
            if not step.applies(found):
                continue
            if any(name in leave_out for name in step.names):
                left = State(LEFT_OUT, f"not taken by {kind} releases", kind=step.kind)
                walked.steps.append((step, left))
                continue
            for each, at in _for_each_repository(step, found):
                try:
                    state = each.check(at)
                except REFUSALS as error:
                    state = State(NOT_DONE, findings=str(error), kind=each.kind)
                state.kind = state.kind or each.kind
                if each.repository and state.command.startswith(NAMES_REPOSITORY):
                    name = each.repository
                    state.command += f" --repository {f'"{name}"' if ' ' in name else name}"
                found.states[each.key] = state
                walked.steps.append((each, state))
        walked.other_work = _other_work(found)
        upcoming = walked.next
        if (
            upcoming
            and upcoming[1].command.removeprefix("cm ").startswith(SERVER)
            and not environ.get(settings.token_variable)
        ):
            walked.token_note = settings.token_variable
    return walked


def argv(walked: Walk, workspace: str | None) -> list[str]:
    """Return the argument list that runs the next step, with the workspace folder where given."""
    upcoming = walked.next
    if upcoming is None or not upcoming[1].argv:
        return []
    return (["--workspace", workspace] if workspace else []) + upcoming[1].argv


def page_line(step: Step, output_folder: Path | None) -> str:
    """Return the page's title, with its path in the filled copy of the manual where it is."""
    filled = output_folder / "manual" / step.section / step.file if output_folder else None
    return f"{step.place}, {filled}" if filled and filled.is_file() else step.place


def _shown(step: Step, state: State) -> str:
    if state.state == FINDINGS:
        said = state.findings.startswith(state.shown_by)
        shown = state.findings if said else f"{state.shown_by}; {state.findings}"
        return f"{shown}; see {step.title}"
    return state.shown_by


def text(walked: Walk) -> str:
    """Return the table of the done steps and the lines that name the next step."""
    rows = [
        {"Step": step.title, "State": state.state, "Shown by": _shown(step, state)}
        for step, state in walked.steps
        if state.state in (DONE, FINDINGS, LEFT_OUT)
    ]
    lines = [table.render(rows)] if rows else []
    upcoming = walked.next
    if walked.no_server:
        lines.append("This folder has no server; the walk is for a folder with one")
    elif upcoming:
        step, state = upcoming
        lines += [f"Next: {step.title}", f"Page: {page_line(step, walked.output_folder)}"]
        if state.command:
            lines.append(f"Run: {state.command}")
        if state.findings:
            lines.append(state.findings)
    elif any(state.state == FINDINGS for _, state in walked.steps):
        lines.append("Each step of the walk is done, with findings open")
    else:
        lines.append("Each step of the walk is done")
    if walked.token_note:
        lines.append(f"Set {walked.token_note} first. See Tokens.")
    if walked.unseen:
        lines.append("Not seen from this folder: " + "; ".join(s.name for s in walked.unseen))
    if walked.other_work:
        lines.append("Other work in the store: " + ", ".join(walked.other_work))
    return "\n".join(lines)


def as_json(walked: Walk) -> str:
    """Return the walk as JSON for a script."""
    upcoming = walked.next
    body = {
        "steps": [
            {
                "step": step.key,
                "page": step.page,
                "section": step.heading,
                "repository": step.repository,
                "state": state.state,
                "shown_by": state.shown_by,
                "findings": state.findings,
            }
            for step, state in walked.steps
        ],
        "next": None
        if upcoming is None
        else {
            "step": upcoming[0].key,
            "page": upcoming[0].page,
            "section": upcoming[0].heading,
            "file": upcoming[0].file,
            "kind": upcoming[1].kind,
            "command": upcoming[1].command,
        },
        "unseen": [step.name for step in walked.unseen],
        "other_work": walked.other_work,
        "token_note": walked.token_note,
    }
    return json.dumps(body, indent=2)
