"""The manual's steps in a workspace: those done, the next one, and what a restart empties."""

import shutil
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from cmdbkit import model, settings, start
from cmdbkit.records import commands as records
from cmdbkit.records.files import file_of
from cmdbkit.schema import check
from cmdbkit.sources import maps
from cmdbkit.workbooks import provenance, teams

TRIAL = "trial"
FILES = "files"
OUTPUT = "output"
MANUAL = "output/manual/Manual.md"
SITE_TYPES = (
    "Actual Location",
    "Fielded Capability",
    "Capability Configuration",
    "Actual Resource Role",
    "Version",
    "Library Item",
)
RECORD_TYPES = (
    "Actual Organization",
    "Actual Person",
    "Actual Post",
    "Fills Post",
    "Actual Responsibility",
    "System",
    "Software",
    "Version",
    "Information",
    "Actual Location",
    "Fielded Capability",
    "Actual Resource Role",
    "Baseline",
)
CM_KIT = "cm-kit"
COLLECTION = "Record Collection"


@dataclass(frozen=True)
class Step:
    """A step of the manual, the command it gives, and the words `--run` passes to cmdb.

    `page` is the chapter, `task` the chapter's section for the task, and `section` the heading
    of the step. A step whose page is in cm-kit's manual has `manual` set, and `page` and
    `section` are that manual's. `was` is the title the step's page had before the manual had
    parts.
    """

    page: str
    section: str
    command: str
    words: tuple[str, ...] = ()
    codex: bool = False
    task: str = ""
    manual: str = ""
    was: str = ""

    @property
    def where(self) -> str:
        """Return the manual's place for the step, down to its task."""
        if self.manual == CM_KIT:
            return f"cm-kit's manual, {self.page}"
        return f"{self.page}, {self.task}" if self.task else self.page


def fit(section: str, command: str, words: tuple[str, ...] = ()) -> Step:
    """Return a step of Schema Fit."""
    return Step(COLLECTION, section, command, words, task="Schema Fit", was=FIT)


START = "Start The Workspace"
FIT = "Fit The Schema To One Site"
DRAFT = "Draft Records With Codex"
OUTLINE = "Outline The Components With Codex"
FILL = "Fill In The Records"
MANUAL_PAGE = "Fill The Manual With Your Values"


@dataclass(frozen=True)
class Outcome:
    """Whether a step is done, what shows it or what is missing, and whether any of it is there."""

    done: bool
    shown: str
    begun: bool = True


@dataclass
class Walked:
    """The steps passed in order, those done, the Codex tasks left out, and the next step."""

    passed: list[tuple[Step, Outcome]] = field(default_factory=list)
    done: list[tuple[Step, Outcome]] = field(default_factory=list)
    left_out: list[tuple[Step, Outcome]] = field(default_factory=list)
    next: tuple[Step, Outcome] | None = None


@dataclass(frozen=True)
class Seen:
    """What the walk's folder steps read in a workspace."""

    folder: Path
    settings: bool = False
    model: bool = False
    agents: bool = False
    trial_files: int = 0
    types_page: bool = False
    trial_data: int = 0
    findings: bool = False
    mapping: bool = False
    trial_provenance: int = 0
    outline: bool = False
    install_places: bool = False
    manual: bool = False
    manual_stale: bool = False
    docs_folder: str = ""
    faults: int = 0
    record_findings: int = 0
    workspace_records: int = 0
    data_name: str = "model/data"


@dataclass
class Emptying:
    """The paths a restart empties, and the folders outside the workspace it leaves."""

    paths: list[Path] = field(default_factory=list)
    left: list[Path] = field(default_factory=list)


def command_line(words: Iterable[str]) -> str:
    """Return a cmdb command as a person types it, with a word that has a space quoted."""
    return " ".join(["cmdb", *(f'"{w}"' if " " in w else w for w in words)])


def counted(found: int, what: str) -> str:
    """Return a count with its noun, made plural where it is not one."""
    return f"{found} {what}{'' if found == 1 else 's'}"


def lists_of(found_model: model.Model) -> set[str]:
    """Return the list types a start keeps, whose records are part of the model."""
    return set(start.kept(found_model, teams.load(found_model)))


def seen(folder: Path) -> Seen:
    """Return what the folder steps read in a workspace, and nothing past a missing part."""
    agents = (folder / start.AGENTS).is_file()
    if not (folder / settings.FILE).is_file():
        return Seen(folder, agents=agents, model=(folder / start.MODEL).exists())
    try:
        found = settings.load(folder)
    except settings.Refused:
        if (folder / start.MODEL).exists():
            raise
        return Seen(folder, settings=True, agents=agents)
    trial = folder / TRIAL
    faults = len(check.faults_in(found.model_folder))
    findings, workspace_records = 0, 0
    if not faults:
        found_model, found_records, found_findings = records.read_records(found)
        lists = lists_of(found_model)
        findings = len(found_findings)
        workspace_records = sum(
            len(found_records.records[t]) for t in found_model.types() if t not in lists
        )
    data = found.data_folder
    return Seen(
        folder,
        settings=True,
        model=found.model_folder.is_dir(),
        agents=agents,
        trial_files=sum(1 for p in (trial / FILES).rglob("*") if p.is_file()),
        types_page=(trial / "types.md").is_file(),
        trial_data=len(list((trial / "data").glob("*.json"))),
        findings=(trial / "findings.md").is_file(),
        mapping=(trial / "mapping.md").is_file(),
        trial_provenance=len(list((trial / "data" / provenance.FOLDER).glob("*.json"))),
        outline=(trial / "outline.md").is_file(),
        install_places=(trial / "install-places.md").is_file(),
        manual=(folder / MANUAL).is_file(),
        manual_stale=older(folder / MANUAL, folder / settings.FILE),
        docs_folder=found.manual.get("docs-folder", ""),
        faults=faults,
        record_findings=findings,
        workspace_records=workspace_records,
        data_name=data.relative_to(folder).as_posix() if data.is_relative_to(folder) else str(data),
    )


def start_step(found: Seen) -> tuple[Step, Outcome]:
    """Return the start step, with the --agents form where the rules alone are missing."""
    missing = [
        n for n, there in ((settings.FILE, found.settings), ("model", found.model)) if not there
    ] + ([] if found.agents else [start.AGENTS])
    if missing == [start.AGENTS]:
        step = Step(
            "Workspaces",
            "CMDB-kit Workspace",
            "cmdb start <workspace-folder> --agents",
            ("start", str(found.folder), "--agents"),
            manual=CM_KIT,
            was=START,
        )
    else:
        step = Step(
            "Workspaces",
            "CMDB-kit Workspace",
            "cmdb start <workspace-folder>",
            manual=CM_KIT,
            was=START,
        )
    if missing:
        return step, Outcome(False, f"no {' and no '.join(missing)}")
    return step, Outcome(True, "settings.toml, model, and AGENTS.md are there")


def fit_steps(found: Seen) -> Iterator[tuple[Step, Outcome]]:
    """Return Schema Fit's steps, each with its outcome."""
    yield (
        fit("Site Paperwork", ""),
        Outcome(
            found.trial_files > 0,
            f"trial/files has {counted(found.trial_files, 'file')}"
            if found.trial_files
            else "trial/files has no file",
        ),
    )
    out = found.folder / TRIAL / "types.md"
    describe = ("model", "describe", "--types", *SITE_TYPES)
    yield (
        fit(
            "Site Types",
            command_line((*describe, "--out", "trial/types.md")),
            (*describe, "--out", str(out)),
        ),
        Outcome(
            found.types_page, "trial/types.md is there" if found.types_page else "no trial/types.md"
        ),
    )
    yield (
        fit("Trial Records By Hand", ""),
        Outcome(
            found.trial_data > 0,
            f"trial/data has {counted(found.trial_data, 'data file')}"
            if found.trial_data
            else "trial/data has no data file; write it by hand, or have Codex draft it. "
            "See Record Drafts on Record Collection",
        ),
    )
    yield (
        fit("Findings", ""),
        Outcome(
            found.findings,
            "trial/findings.md is there" if found.findings else "no trial/findings.md",
        ),
    )
    if found.faults:
        yield (
            fit("Result", "cmdb model check", ("model", "check")),
            Outcome(False, f"cmdb model check finds {counted(found.faults, 'fault')}"),
        )
    elif found.record_findings:
        yield (
            fit("Result", "cmdb records check", ("records", "check")),
            Outcome(False, f"cmdb records check finds {counted(found.record_findings, 'finding')}"),
        )
    else:
        yield (
            fit("Result", "cmdb model check"),
            Outcome(True, "cmdb model check finds no fault, and cmdb records check no finding"),
        )


def codex_steps(found: Seen) -> Iterator[tuple[Step, Outcome]]:
    """Return the two Codex tasks' steps, each begun where a file only Codex writes is there."""
    draft = Step(COLLECTION, "Drafting Prompt", "", codex=True, task="Record Drafts", was=DRAFT)
    if found.mapping and found.trial_provenance:
        yield draft, Outcome(True, "trial/mapping.md and trial/data/provenance are there")
    elif not found.mapping:
        yield draft, Outcome(False, "no trial/mapping.md", False)
    else:
        yield draft, Outcome(False, "no file in trial/data/provenance")
    outline = Step(
        COLLECTION,
        "Install Questions Prompt",
        "",
        codex=True,
        task="Component Outline",
        was=OUTLINE,
    )
    there = [
        n
        for n, t in (("outline.md", found.outline), ("install-places.md", found.install_places))
        if t
    ]
    if len(there) == 2:
        yield outline, Outcome(True, "trial/outline.md and trial/install-places.md are there")
    else:
        missing = "install-places.md" if there == ["outline.md"] else "outline.md"
        yield outline, Outcome(False, f"no trial/{missing}", bool(there))


def fill_steps(found: Seen) -> Iterator[tuple[Step, Outcome]]:
    """Return the step of First Workbook that takes the workbook in."""

    def taken_in(command: str, words: tuple[str, ...] = ()) -> Step:
        return Step(
            "Workbooks", "Workbook Taken In", command, words, task="First Workbook", was=FILL
        )

    write = ("workbooks", "write", "--types", *RECORD_TYPES, "--from", "trial/data")
    if found.record_findings:
        yield (
            taken_in("cmdb records check", ("records", "check")),
            Outcome(False, f"cmdb records check finds {counted(found.record_findings, 'finding')}"),
        )
    elif found.workspace_records:
        yield (
            taken_in(""),
            Outcome(
                True,
                f"{found.data_name} has {counted(found.workspace_records, 'record')} "
                "of its own types",
            ),
        )
    else:
        yield (
            taken_in(command_line((*write, "--out", "<workbook-file>"))),
            Outcome(False, f"no record of its own types in {found.data_name}"),
        )


def older(copy: Path, source: Path) -> bool:
    """Return whether both files are there and the copy was written before the source."""
    return copy.is_file() and source.is_file() and copy.stat().st_mtime < source.stat().st_mtime


def manual_step(found: Seen) -> tuple[Step, Outcome]:
    """Return the step that fills the manual.

    Outcomes: no filled copy; a copy older than the settings file, to fill again; a copy as new
    as the settings file, which is done.
    """
    step = Step(
        "Filled Manuals",
        "CMDB-kit Manual",
        f"cmdb manual {found.docs_folder or '<docs-folder>'}",
        manual=CM_KIT,
        was=MANUAL_PAGE,
    )
    if not found.manual:
        return step, Outcome(False, f"no {MANUAL}")
    if found.manual_stale:
        return step, Outcome(False, f"{MANUAL} is older than {settings.FILE}; fill it again")
    return step, Outcome(True, f"{MANUAL} is there")


def folder_steps(found: Seen) -> Iterator[tuple[Step, Outcome]]:
    """Return each step the workspace shows, in the manual's order, with its outcome."""
    yield start_step(found)
    yield manual_step(found)
    yield from fit_steps(found)
    yield from codex_steps(found)
    yield from fill_steps(found)


def walked(pairs: Iterable[tuple[Step, Outcome]]) -> Walked:
    """Return the steps done, the Codex tasks left out, and the first step not done."""
    found = Walked()
    for step, outcome in pairs:
        if outcome.done:
            found.done.append((step, outcome))
        elif step.codex and not outcome.begun:
            found.left_out.append((step, outcome))
        else:
            found.next = (step, outcome)
            return found
        found.passed.append((step, outcome))
    return found


def to_empty(found: settings.Settings) -> Emptying:
    """Return what a restart empties: the trial but its files and its map, the output, and the
    records."""
    folder = found.folder
    emptying = Emptying()
    trial = folder / TRIAL
    if trial.is_dir():
        emptying.paths += [p for p in sorted(trial.iterdir()) if p.name not in (FILES, maps.FILE)]
    if (folder / OUTPUT).is_dir():
        emptying.paths += sorted(p for p in (folder / OUTPUT).iterdir() if p.name != "manual")
    data = found.data_folder
    if not data.resolve().is_relative_to(folder.resolve()):
        emptying.left.append(data)
        return emptying
    found_model = model.load(found.model_folder)
    lists = lists_of(found_model)
    names = sorted(file_of(t) for t in found_model.types() if t not in lists)
    for each in (data, data / provenance.FOLDER):
        emptying.paths += [each / n for n in names if (each / n).exists()]
    return emptying


def empty(paths: Iterable[Path]) -> None:
    """Remove each path, a folder with what is in it."""
    for path in paths:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
