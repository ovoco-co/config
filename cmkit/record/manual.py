"""Write the manual with a workspace's values beside each command."""

import re
import shutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from cmkit import settings as settings_module

HOME = "Manual.md"
FOLDER = "manual"
FENCE = re.compile(r"^(\s*)```(\w*)\s*$")
PLACEHOLDER = re.compile(r"<([a-z][a-z0-9-]*)>")
LABELS = {"powershell": "PowerShell, with your values:", "bash": "Git Bash, with your values:"}
OTHER = "With your values:"
FILLED = ("powershell", "bash", "toml", "yaml")
Values = dict[str, str]


class Refused(Exception):
    """The values or the folder cannot be used; the message says why."""


@dataclass
class Report:
    """What one build of the filled manual did."""

    folder: Path
    pages: int = 0
    filled: int = 0
    unused: list[str] = field(default_factory=list)
    fillable: dict[str, str] = field(default_factory=dict)
    several: dict[str, str] = field(default_factory=dict)
    powershell_left: dict[str, str] = field(default_factory=dict)
    left: list[str] = field(default_factory=list)
    copies: dict[str, Path] = field(default_factory=dict)
    unstarted: Path | None = None

    def flagged(self) -> bool:
        """Return whether a manual line, or a Bash or PowerShell value, fits no placeholder."""
        return bool(self.unused)


WINDOWS_PATH = re.compile(r"^(?:[A-Za-z]:\\|\\\\|~\\|\$[A-Za-z_:]+\\)")
"""A Windows path: a drive, a share, or a home folder or variable before a backslash. An
account written `domain\\name` is none."""


def _posix(value: str) -> str:
    """Return a Windows path as Git Bash writes it: the drive as a folder, forward slashes."""
    drive = re.match(r"^([A-Za-z]):\\", value)
    rest = value[3:] if drive else value
    return (f"/{drive.group(1).lower()}/" if drive else "") + rest.replace("\\", "/")


Reader = Callable[[settings_module.Settings], str | list[str]]


def _places(s: settings_module.Settings) -> list[settings_module.SqlServer]:
    """Return the warehouse's SQL Server where the file has one, else each design database's."""
    if s.warehouse_server:
        return [s.warehouse_place]
    return [d.place for d in s.designs.values()]


def _distinct(values: list[str]) -> list[str]:
    return [v for i, v in enumerate(values) if v and v not in values[:i]]


FILLABLE: dict[str, tuple[str, Reader]] = {
    "collection": ("work_tracking.collection", lambda s: s.collection or ""),
    "server": ("work_tracking.collection", lambda s: urlsplit(s.collection or "").hostname or ""),
    "project": ("work_tracking.project", lambda s: s.project or ""),
    "approved-state": ("work_tracking.approved_state", lambda s: s.approved_state),
    "token-variable": ("work_tracking.token_variable", lambda s: s.token_variable),
    "repository": ("code.repositories", lambda s: s.repository or ""),
    "default-repository": (
        "code.default",
        lambda s: s.repositories()[0][0] if s.repositories() else "",
    ),
    "integration-branch": (
        "code.repositories.<repository>.integration_branch",
        lambda s: s.integration_branch,
    ),
    "release-branch": (
        "code.repositories.<repository>.release_branch",
        lambda s: s.release_branch,
    ),
    "clone-folder": ("code.repositories.<repository>.clone", lambda s: s.code_clone),
    "increment": ("work_tracking.increments", lambda s: list(s.increments)),
    "increment-iteration-path": (
        "work_tracking.increments",
        lambda s: list(s.increments.values()),
    ),
    "workspace-name": ("workspace.name", lambda s: s.name),
    "network": ("workspace.network", lambda s: s.network),
    "workspace-folder": ("the workspace folder", lambda s: str(s.folder)),
    "export-type": ("intake.export_type", lambda s: s.export_type),
    "category-field": ("intake.category_field", lambda s: s.category_field),
    "server-number-field": ("intake.fields", lambda s: s.field_map.get(s.number_field, "")),
    "pipeline": (
        "code.repositories.<repository>.build",
        lambda s: s.policies.build_of(s.repository or "") if s.policies else "",
    ),
    "group": (
        "policies.required_reviewers.group",
        lambda s: [r.group for r in s.policies.required_reviewers] if s.policies else [],
    ),
    "decision-group": (
        "policies.required_reviewers.group",
        lambda s: [
            r.group
            for r in (s.policies.required_reviewers if s.policies else ())
            if "/cm-decisions.json" in r.filename_patterns
        ],
    ),
    "evidence-store": ("atc.evidence_store", lambda s: s.atc_evidence_store),
    "requirements-folder": ("atc.requirements", lambda s: s.atc_requirements),
    "requirement-field": ("atc.requirement_field", lambda s: s.atc_requirement_field),
    "sources-folder": ("atc.sources_folders", lambda s: list(s.atc_sources_folders)),
    "source-folder": (
        "tracked_files.folders",
        lambda s: list(s.tracked_files.folders) if s.tracked_files else [],
    ),
    "generated-pattern": (
        "tracked_files.generated",
        lambda s: list(s.tracked_files.generated) if s.tracked_files else [],
    ),
    "extension": (
        "tracked_files.languages",
        lambda s: (
            [e for exts in s.tracked_files.languages.values() for e in exts]
            if s.tracked_files
            else []
        ),
    ),
    "sql-server": (
        "warehouse.server or designs.<database>.server",
        lambda s: _distinct([p.server for p in _places(s)]),
    ),
    "sql-port": (
        "warehouse.port or designs.<database>.port",
        lambda s: _distinct([str(p.port) for p in _places(s)]),
    ),
    "sql-user": (
        "warehouse.user or designs.<database>.user",
        lambda s: _distinct([p.user for p in _places(s)]),
    ),
    "database-certificate": (
        "warehouse.certificate or designs.<database>.certificate",
        lambda s: _distinct([p.certificate for p in _places(s)]),
    ),
    "password-variable": (
        "warehouse.password_variable or designs.<database>.password_variable",
        lambda s: _distinct([p.password_variable for p in _places(s)]),
    ),
    "cm-database": ("warehouse.cm_database", lambda s: s.warehouse_cm_database),
    "warehouse-database": ("warehouse.database", lambda s: s.warehouse_database),
    "database": ("designs.<database>", lambda s: list(s.designs)),
    "design-server": (
        "designs.<database>.server",
        lambda s: _distinct([d.place.server for d in s.designs.values()]),
    ),
    "design-database": (
        "designs.<database>.designed",
        lambda s: _distinct([d.designed for d in s.designs.values()]),
    ),
    "delivered-database": (
        "designs.<database>.delivered",
        lambda s: _distinct([d.delivered for d in s.designs.values()]),
    ),
    "scripts-folder": (
        "designs.<database>.folders",
        lambda s: [f for d in s.designs.values() for f in d.folders],
    ),
}


# The manual's default folder layout, which fills a folder placeholder no settings line gives and
# no manual line names.
LAYOUT: Values = {
    "projects-folder": "C:\\cm\\projects",
    "cmdb-workspace-folder": "C:\\cm\\projects\\cmdb-workspace",
    "kit-repository": "C:\\cm\\kits\\cm-kit",
    "docs-folder": "C:\\cm\\kits\\cm-kit\\docs",
    "atc-source": "C:\\cm\\kits\\atc",
    "additions-clone": "C:\\cm\\kits\\atcv1",
    "wheel-folder": "C:\\cm\\kits\\cm-wheels",
    "atc-wheel-folder": "C:\\cm\\kits\\atc-wheels",
    "kit-env": "C:\\cm\\env\\kit-env",
    "atc-env": "C:\\cm\\env\\atc-env",
    "cmdb-env": "C:\\cm\\env\\cmdb-env",
    "cmdb-kit-folder": "C:\\cm\\kits\\cmdb-kit",
    "cmdb-wheel-folder": "C:\\cm\\kits\\cmdb-wheels",
    "dml-folder": "C:\\cm\\dml",
    "agent-folder": "C:\\cm\\agent",
}


def stated(settings: settings_module.Settings) -> tuple[Values, dict[str, str]]:
    """Return each settings-backed placeholder's value, and the lines that give several values."""
    common: Values = {}
    several: dict[str, str] = {}
    for name, (line, read) in FILLABLE.items():
        found = read(settings)
        entries = found if isinstance(found, list) else [found]
        entries = [e for e in entries if e]
        if len(entries) == 1:
            common[name] = entries[0]
        elif entries:
            several[name] = f"{line}, which has {' and '.join(entries)}"
    return common, several


def values(settings: settings_module.Settings) -> tuple[Values, Values]:
    """Return the value of each placeholder the settings file gives, and those for bash blocks."""
    sections = (settings.manual, settings.manual_bash, settings.manual_powershell)
    if any("token" in section for section in sections):
        raise Refused("Settings file manual.token: a token does not go in the settings file")
    for section in sections:
        for name, value in section.items():
            if '"' in value:
                raise Refused(
                    f"Settings file manual.{name}: leave the quotation marks out of the value"
                )
    common = dict(LAYOUT)
    common.update(stated(settings)[0])
    common.update(settings.manual)
    bash = {name: _posix(value) for name, value in common.items() if WINDOWS_PATH.match(value)}
    bash.update(settings.manual_bash)
    return common, bash


def powershell_values(settings: settings_module.Settings, common: Values) -> Values:
    """Return the values for PowerShell blocks: no Linux path, and the manual.powershell lines."""
    found = {name: value for name, value in common.items() if not value.startswith("/")}
    found.update(settings.manual_powershell)
    return found


def _fill(
    lines: list[str], known: Values, shell: str | None
) -> tuple[list[str], set[str], set[str]]:
    """Fill each line; in a shell block a filled word with a space becomes one quoted word."""
    used: set[str] = set()
    left: set[str] = set()

    def swap(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in known:
            used.add(name)
            return known[name]
        left.add(name)
        return match.group(0)

    def word(text: str, first: bool) -> str:
        end = text[-1] if text[-1:] in (";", ",") else ""
        body = text[: len(text) - len(end)]
        filled = PLACEHOLDER.sub(swap, body)
        acted_on = any(c in filled for c in " &;`") or (shell == "bash" and "\\" in filled)
        if shell is None or filled == body or not acted_on or '"' in body or "'" in body:
            return filled + end
        quoted = f'"{filled}"{end}'
        return f"& {quoted}" if shell == "powershell" and first else quoted

    out = []
    for line in lines:
        indent = line[: len(line) - len(line.lstrip())]
        words = line.strip().split(" ")
        out.append(indent + " ".join(word(w, i == 0) for i, w in enumerate(words)))
    return out, used, left


def _generic(lines: list[str]) -> list[str]:
    """Return the page without the filled blocks an earlier fill added, so a copy refills."""
    labels = {*LABELS.values(), OTHER}
    out: list[str] = []
    at = 0
    while at < len(lines):
        if lines[at].strip() in labels and out and not out[-1].strip():
            at += 2
            if at < len(lines) and FENCE.match(lines[at]):
                at += 1
                while at < len(lines) and not FENCE.match(lines[at]):
                    at += 1
                at += 1
                out.pop()
                continue
        out.append(lines[at])
        at += 1
    return out


REPOSITORY_COMMANDS = frozenset(
    {
        ("change", "list"),
        ("governance", "close"),
        ("governance", "control"),
        ("governance", "decisions"),
        ("governance", "measures"),
        ("governance", "settle"),
        ("governance", "settled"),
        ("intake", "convert"),
        ("intake", "create"),
        ("pipeline", "audit"),
        ("pipeline", "create"),
        ("status", "parents"),
    }
)


def _for_repository(lines: list[str], repository: str) -> tuple[list[str], bool]:
    """Give the repository to each command that records for one repository and names none.

    Outcomes: a line that starts with cm and one of those commands, with no --repository
    option, gains the option after the command, its value quoted where it has a space; each
    other line is left as it is. Also says whether a line changed.
    """
    value = f'"{repository}"' if " " in repository else repository
    out = []
    for line in lines:
        words = line.split()
        if (
            len(words) >= 3
            and words[0] == "cm"
            and (words[1], words[2]) in REPOSITORY_COMMANDS
            and "--repository" not in words
        ):
            start = line.index(words[2], line.index(words[1]) + len(words[1])) + len(words[2])
            line = f"{line[:start]} --repository {value}{line[start:]}"
        out.append(line)
    return out, out != lines


def page(
    markdown: str,
    common: Values,
    bash: Values,
    powershell: Values | None = None,
    repository: str = "",
) -> tuple[str, set[str], set[str]]:
    """Return the page with a filled block after each block that has a known placeholder.

    Also returns the placeholders filled and those left. A text block is left alone. With a
    repository, a shell block also gets a filled block where one of its commands records for
    one repository and names none, with that repository given.
    """
    lines = _generic(markdown.split("\n"))
    out: list[str] = []
    used: set[str] = set()
    left: set[str] = set()
    at = 0
    while at < len(lines):
        opened = FENCE.match(lines[at])
        if not opened or opened.group(2) not in FILLED:
            out.append(lines[at])
            if opened:
                at += 1
                while at < len(lines) and not FENCE.match(lines[at]):
                    out.append(lines[at])
                    at += 1
                if at < len(lines):
                    out.append(lines[at])
            at += 1
            continue
        indent, language = opened.group(1), opened.group(2)
        end = next(
            i for i in range(at + 1, len(lines) + 1) if i == len(lines) or FENCE.match(lines[i])
        )
        body = lines[at + 1 : end]
        if language == "bash":
            known = {**common, **bash}
        elif language == "powershell":
            known = common if powershell is None else powershell
        elif language == "toml":
            known = {name: value.replace("\\", "/") for name, value in common.items()}
        else:
            known = {name: value for name, value in common.items() if "\\" not in value}
        filled, block_used, block_left = _fill(
            body, known, language if language in LABELS else None
        )
        named = False
        if repository and language in LABELS:
            filled, named = _for_repository(filled, repository)
        out.extend(lines[at : end + 1])
        used |= block_used
        left |= block_left
        if block_used or named:
            label = LABELS.get(language, OTHER)
            out.extend(["", indent + label, "", lines[at], *filled, indent + "```"])
        at = end + 1
    return "\n".join(out), used, left


COPIES = "repositories"


OUTLINE = "Outline.md"


def folders(docs: Path, others: Sequence[Path] = ()) -> list[Path]:
    """Return the folders of the manual's pages: the docs folder, the module folders, others.

    Outcomes: the docs folder; then `core/docs` and `platform/docs` beside it, each where the
    kit repository has it; then each other folder given, such as CMDB-kit's or atcv1's pages.
    """
    found = [docs]
    for module in ("core", "platform"):
        folder = docs.parent / module / "docs"
        if folder.is_dir():
            found.append(folder)
    return [*found, *others]


def _pages(roots: list[Path]) -> list[tuple[Path, Path]]:
    """Return each file of the folders with its path in the manual; refuse a path two share."""
    seen: dict[Path, Path] = {}
    for root in roots:
        for source in sorted(p for p in root.rglob("*") if p.is_file()):
            rest = source.relative_to(root)
            if rest == Path(OUTLINE):
                continue
            if rest in seen:
                raise Refused(f"{rest.as_posix()} is in both {seen[rest].parent} and {root}")
            seen[rest] = root
    return [(root / rest, rest) for rest, root in seen.items()]


def build(settings: settings_module.Settings, docs: Path, others: Sequence[Path] = ()) -> Report:
    """Write the filled copy of the manual under the output folder and report what it did.

    Outcomes: the copy, from the docs folder, kit-core's folder beside it, and each other folder
    given, with the default repository's values, and a whole copy for each other repository the
    settings file lists, under the copy's repositories folder. Refused for a folder that is no
    manual, for the filled copy given as the docs folder, for another kit's folder that is not
    there, and for a page two folders share.
    """
    for other in others:
        if not other.is_dir():
            raise Refused(f"No folder {other}; give the other kit's docs folder")
    roots = folders(docs, others)
    if not any((root / HOME).is_file() for root in roots):
        raise Refused(f"{docs} has no {HOME}; give the kit's docs folder")
    out = settings.output_folder / FOLDER
    if docs.resolve() == out.resolve() or out.resolve() in docs.resolve().parents:
        raise Refused(f"{docs} is the filled copy; give the kit's docs folder")
    core = docs.parent / "core" / "docs"
    if not core.is_dir():
        raise Refused(
            f"No {core} beside {docs}, so kit-core's pages would be left out; give the docs"
            " folder of a whole cm-kit clone"
        )
    listed = _pages(roots)
    report, made = _filled(settings, listed, out)
    repositories = {name: settings.as_code(name) for name, _ in settings.repositories()[1:]}
    copies = {
        name: _filled(on, listed, out / COPIES / name, name)[1] for name, on in repositories.items()
    }
    if out.exists():
        shutil.rmtree(out)
    for target, content in [*made, *(m for listed in copies.values() for m in listed)]:
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, Path):
            shutil.copyfile(content, target)
        else:
            target.write_text(content, encoding="utf-8")
    report.copies = {name: out / COPIES / name for name in copies}
    return report


def _filled(
    settings: settings_module.Settings,
    listed: list[tuple[Path, Path]],
    out: Path,
    repository: str = "",
) -> tuple[Report, list[tuple[Path, Path | str]]]:
    """Return the report of one filled copy and each file it would write under the folder.

    With a repository, the copy is that repository's, and its commands name it.
    """
    common, bash = values(settings)
    _, several = stated(settings)
    powershell = powershell_values(settings, common)
    report = Report(out)
    used: set[str] = set()
    left: set[str] = set()
    labels = {*LABELS.values(), OTHER}
    made: list[tuple[Path, Path | str]] = []
    for source, rest in sorted(listed, key=lambda item: item[1]):
        target = out / rest
        if source.suffix != ".md":
            made.append((target, source))
            continue
        try:
            text = source.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise Refused(f"{source} is not UTF-8 text") from error
        filled, page_used, page_left = page(text, common, bash, powershell, repository)
        made.append((target, filled))
        report.pages += 1
        report.filled += sum(1 for line in filled.split("\n") if line.strip() in labels) - sum(
            1 for line in text.split("\n") if line.strip() in labels
        )
        used |= page_used
        left |= page_left
    given = set(settings.manual) | set(settings.manual_bash) | set(settings.manual_powershell)
    report.unused = sorted(given - used)
    report.powershell_left = {
        name: f"manual.powershell.{name}"
        for name in sorted(left & used)
        if common.get(name, "").startswith("/") and name not in settings.manual_powershell
    }
    unfilled = sorted(name for name in left - used if name in FILLABLE and name not in common)
    report.several = {name: several[name] for name in unfilled if name in several}
    report.fillable = {name: FILLABLE[name][0] for name in unfilled if name not in several}
    report.left = sorted(name for name in left - used if name not in unfilled)
    return report, made


def text(report: Report) -> str:
    """Render the report for a person.

    Outcomes: the count line first where the fill read a settings file; before it, a line that
    names the folder with no settings file, where the fill used the default folder layout.
    """
    opening = (
        [f"No settings file in {report.unstarted}; filled from the default folder layout"]
        if report.unstarted
        else []
    )
    pages = f"{report.pages} page{'' if report.pages == 1 else 's'}"
    blocks = f"{report.filled} block{'' if report.filled == 1 else 's'}"
    return "\n".join(
        [
            *opening,
            f"Manual filled: {pages}, {blocks} with your values",
            f"Values unused: {', '.join(report.unused) or 'none'}",
            "A settings line would fill: "
            + (", ".join(f"{n} ({line})" for n, line in report.fillable.items()) or "none"),
            "Lines with several entries: " + (", ".join(report.several.values()) or "none"),
            "For the PowerShell blocks: "
            + (", ".join(f"{n} ({line})" for n, line in report.powershell_left.items()) or "none"),
            f"The reader's: {', '.join(report.left) or 'none'}",
            f"Folder: {report.folder}",
            *(
                [
                    "Each repository's copy: "
                    + ", ".join(f"{name} in {folder}" for name, folder in report.copies.items())
                ]
                if report.copies
                else []
            ),
        ]
    )
