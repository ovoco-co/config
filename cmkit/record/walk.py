"""Walk the manual's task order against a workspace folder and name the next step."""

import json
import sqlite3
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from contextlib import closing
from dataclasses import dataclass, field, replace
from importlib.metadata import entry_points
from pathlib import Path
from typing import Any

from cmkit import __version__, output, table
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.api import moment
from cmkit.atc import atc
from cmkit.errors import Failure
from cmkit.record import kinds
from cmkit.store import store, types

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
REFUSALS = (Failure,)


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
        marked = output.file_safe(tag)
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


def run(command: str, kind: str = KIT, argv: list[str] | None = None) -> State:
    """Return a step not done, with the kit command that does it."""
    words = command.removeprefix("cm ").split()
    return State(NOT_DONE, command=command, kind=kind, argv=words if argv is None else argv)


def values(command: str) -> State:
    """Return a step not done, with the command that needs the reader's values."""
    return State(NOT_DONE, command=command, kind=VALUES)


def page() -> State:
    """Return a step not done whose work is on a page and not in a kit command."""
    return State(NOT_DONE, kind=ELSEWHERE)


def counted(rows: list[str], noun: str, total: int | None = None) -> str:
    """Return the count of each kind of row, then the whole count, as one line."""
    counts = sorted(Counter(rows).items())
    whole = len(rows) if total is None else total
    return f"{whole} {noun}: " + ", ".join(f"{name} {n}" for name, n in counts)


def _always(found: Folder) -> bool:
    return True


def _tracking(found: Folder) -> bool:
    return bool(found.settings.collection)


def code(found: Folder) -> bool:
    """Return whether the workspace names a repository whose code the kit reads."""
    return bool(found.settings.repository)


def atc_on(found: Folder) -> bool:
    """Return whether the workspace names an evidence store for ATC's runs."""
    return bool(found.settings.atc_evidence_store)


def code_loaded(found: Folder) -> bool:
    """Return whether the workspace reads code and its code load has run."""
    return code(found) and bool(found.loaded("code"))


def _items_loaded(found: Folder) -> bool:
    return bool(found.loaded("work-items"))


def tagged(found: Folder) -> bool:
    """Return whether the workspace has a newest release tag to check."""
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
    return page()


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
    state = run(f"cm record manual {docs}") if docs else values("cm record manual <docs-folder>")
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
        else run("cm record load work-items")
    )


def _policies(found: Folder) -> bool:
    return code(found) and found.settings.policies is not None


def _policy_check(found: Folder) -> State:
    folder = found.settings.output_folder / "evidence"
    files = sorted(folder.glob("policies-*.json")) if folder.is_dir() else []
    if not files:
        return run("cm pipeline policies")
    try:
        body = json.loads(files[-1].read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return run("cm pipeline policies")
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
    return values('cm governance control <day> --by "<name>" --reason "<reason>"')


def _collected(found: Folder) -> State:
    runs = found.rows("SELECT build_id FROM atc_run ORDER BY stored_at, folder")
    if not runs:
        return run("cm pipeline collect")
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


def _status_reports(found: Folder) -> State:
    for name in ("changes", "approved", "reviews"):
        if not found.reports(f"status-{name}-"):
            return run(f"cm status {name}")
    return State(DONE, "status-changes, status-approved, and status-reviews files")


def _tags(found: Folder) -> State:
    if not found.loaded("tags"):
        return run("cm record load tags")
    if not found.tag:
        return page()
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
        return run(f"cm release contents {tag}")
    ran = found.rows("SELECT result, ran_at FROM release_audit WHERE tag = ? ORDER BY id", (tag,))
    if not ran:
        return run(f"cm release audit {tag}")
    result, at = ran[-1]
    shown = f"audit {result} at {at}"
    return State(FINDINGS, shown, shown) if result == "fail" else State(DONE, shown)


def _scans(found: Folder) -> State:
    tag = str(found.tag)
    decided = found.rows(
        "SELECT kind, text FROM release_decision WHERE tag = ? AND kind <> 'baseline confirmed'"
        " ORDER BY decided_at",
        (tag,),
    )
    if found.rows("SELECT 1 FROM release_scan WHERE tag = ?", (tag,)) and decided:
        return State(DONE, f"{decided[-1][0]}: {decided[-1][1]}")
    return values(f"cm release scans {tag} <sheet>")


def _media(found: Folder) -> State:
    tag = str(found.tag)
    count = len(found.rows("SELECT path FROM release_media WHERE tag = ?", (tag,)))
    return State(DONE, f"{count} files") if count else values(f"cm release media {tag} <folder>")


def _bundle(found: Folder) -> State:
    tag = str(found.tag)
    row = found.rows("SELECT file FROM delivery_bundle WHERE tag = ?", (tag,))
    return (
        State(DONE, str(row[0][0]))
        if row
        else values(f"cm document bundle {tag} --repository <clone-folder>")
    )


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
        "S6",
        "Governance",
        VALUES,
        code,
        _control,
        heading="Control Change",
        was="Record The Control Change",
    ),
    Step("S8", "Build Agent", ELSEWHERE, code, _pull_request_build, CONFIGURATION),
    Step("S9", "Pipelines", ELSEWHERE, code, _pull_request_build, CONFIGURATION),
    Step("S10", "Pipelines", ELSEWHERE, code, _unseen, CONFIGURATION, heading="Deployment Gate"),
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
    Step("S11", "ATC", ELSEWHERE, atc_on, _pull_request_build, CONFIGURATION),
    Step(
        "S7",
        "Change Control",
        KIT,
        atc_on,
        _collected,
        heading="ATC Runs",
        was="Use ATC With The Kit",
    ),
    Step(
        "S15",
        "ATC",
        ELSEWHERE,
        atc_on,
        _unseen,
        CONFIGURATION,
        heading="Developer Computers",
        was="Developer Workstation",
    ),
    Step(
        "S17",
        "ATC Files",
        ELSEWHERE,
        atc_on,
        _unseen,
        heading="ATC Files For A Change",
        was="Write The ATC Files For A Change",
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
    Step("S21", "Releases", ELSEWHERE, code, _tags, heading="Release Tag", was="Tag A Release"),
    Step(
        "S22",
        "Releases",
        KIT,
        tagged,
        _release,
        heading="Release Audit",
        was="Load And Audit A Release",
    ),
    Step(
        "S26",
        "Releases",
        VALUES,
        tagged,
        _scans,
        heading="Scans And Promotion",
        was="Record Scan Results And The Promotion Decision",
    ),
    Step(
        "S27",
        "Release Delivery",
        VALUES,
        tagged,
        _media,
        heading="Media",
        was="Record And Verify Media",
    ),
    Step(
        "S28",
        "Release Delivery",
        VALUES,
        tagged,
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


ORDER: tuple[str, ...] = (
    "S1", "S2", "S3b", "S3", "S4", "S5", "S6", "S8", "S9", "S10", "S9b", "S11", "S7", "S15",
    "S13", "S14", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S23b", "S24", "S25",
    "S26", "S27", "S27b", "S28",
)  # fmt: skip
STEP_GROUP = "cm.steps"


def ordered(steps: Iterable[Step]) -> list[Step]:
    """Return the steps in the manual's order; raises Failure on a key it does not know or repeats.

    Outcomes: known keys, each once, come back in the manual's order; a key outside the order, or
    a key given twice, is refused with its key named.
    """
    found: dict[str, Step] = {}
    for step in steps:
        if step.key not in ORDER:
            raise Failure(f"The walk has no place for step {step.key}, from {step.page}")
        if step.key in found:
            raise Failure(f"Step {step.key} is given twice, from {step.page}")
        found[step.key] = step
    return [found[key] for key in ORDER if key in found]


def all_steps() -> list[Step]:
    """Return record's own steps and each module's, from the cm.steps entry points, in order."""
    modules = [step for entry in entry_points(group=STEP_GROUP) for step in entry.load()]
    return ordered([*STEPS, *modules])


def newest_tag(db: sqlite3.Connection) -> str | None:
    """Return the tag whose commit is newest by its committer date, then by the tag's name."""
    tags = db.execute(
        "SELECT t.name, COALESCE(c.committer_date, '') FROM tag t LEFT JOIN \"commit\" c"
        " ON c.id = t.commit_id"
    ).fetchall()
    return max(tags, key=lambda t: (t[1], t[0]))[0] if tags else None


def _first(
    walked: Walk, folder: Path, load: Callable[[Path], settings_module.Settings]
) -> tuple[settings_module.Settings, sqlite3.Connection] | None:
    """Walk S1 and S2, and return the Settings and the store where S2 is done."""
    walked.steps.append((STEPS[0], State(DONE, f"cm {__version__}", kind=KIT)))
    try:
        found = load(folder)
    except settings_module.NoSettingsFile:
        walked.steps.append((STEPS[1], values(START)))
        return None
    except (settings_module.BadSettingsFile, settings_module.SettingMissing) as error:
        raise Unreadable(str(error)) from error
    if not workspace_module.store(folder).exists():
        walked.steps.append((STEPS[1], run("cm record create")))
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
        walked.steps.append((STEPS[1], run("cm record create")))
        return None
    if not store.later_keys_ready(db):
        db.close()
        walked.steps.append((STEPS[1], run("cm workspace upgrade")))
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


def walk(
    folder: Path,
    environ: Mapping[str, str],
    load: Callable[[Path], settings_module.Settings] = settings_module.load,
) -> Walk:
    """Return the state of each step that applies to the folder, read without a write.

    Outcomes: a walk whose next step is the first not done; a walk with none, each step done or
    with findings; Unreadable for a settings file the kit cannot read or a store that is no store.
    """
    walked = Walk()
    first = _first(walked, folder, load)
    if first is None:
        return walked
    settings, db = first
    with closing(db):
        found = Folder(folder, settings, db, environ, newest_tag(db))
        walked.tag = found.tag
        walked.output_folder = settings.output_folder
        walked.steps.append((STEPS[1], STEPS[1].check(found)))
        walked.no_server = not _tracking(found) and not code(found)
        kind = kinds.kind(found.tag, settings.release_types) if found.tag else ""
        leave_out = settings.release_leave_out.get(kind, []) if kind else []
        for step in all_steps()[2:]:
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
