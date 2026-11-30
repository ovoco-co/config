"""Write the manual with a workspace's values beside each command."""

import re
import shutil
from collections.abc import Callable, Sequence
from pathlib import Path
from urllib.parse import urlsplit

from kitcore import manual as kitmanual

# The page fill is kit-core's; the names its callers use are named here too
from kitcore.manual import FOLDER as FOLDER
from kitcore.manual import HOME as HOME
from kitcore.manual import Report as Report
from kitcore.manual import Values as Values
from kitcore.manual import blocks, lines_of, posix
from kitcore.manual import page as page
from kitcore.sqlserver import Place

from cmkit import settings as settings_module
from cmkit.errors import Failure


class Refused(Failure):
    """The values or the folder cannot be used; the message says why."""


WINDOWS_PATH = re.compile(r"^(?:[A-Za-z]:\\|\\\\|~\\|\$[A-Za-z_:]+\\)")
"""A Windows path: a drive, a share, or a home folder or variable before a backslash. An
account written `domain\\name` is none."""


Reader = Callable[[settings_module.Settings], str | list[str]]


def _places(s: settings_module.Settings) -> list[Place]:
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
    "settings-branch": (
        "settings.branch",
        lambda s: s.settings_branch if s.settings_repository else "",
    ),
    "settings-repository": ("settings.repository", lambda s: s.settings_repository),
    "workspace-name": ("workspace.name", lambda s: s.name),
    "network": ("workspace.network", lambda s: s.network),
    "workspace-folder": ("the workspace folder", lambda s: str(s.folder)),
    "other-workspace-folder": (
        "workspaces, in cm-local.toml",
        lambda s: list(settings_module.local_kit(s.folder)[1].values()),
    ),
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
    "kit-repository": "C:\\cm\\kits\\cm-kit",
    "docs-folder": "C:\\cm\\kits\\cm-kit\\docs",
    "atc-source": "C:\\cm\\kits\\atc",
    "additions-clone": "C:\\cm\\kits\\atcv1",
    "wheel-folder": "C:\\cm\\kits\\cm-wheels",
    "atc-wheel-folder": "C:\\cm\\kits\\atc-wheels",
    "kit-env": "C:\\cm\\env\\kit-env",
    "atc-env": "C:\\cm\\env\\atc-env",
    "dml-folder": "C:\\cm\\dml",
    "agent-folder": "C:\\cm\\agent",
}
# The lines of the CMDB module's own environment, wheel folder, and clone, which it has no longer
# since it ships in cm-kit's release. A manual section that keeps one has it named unused no more.
RETIRED = frozenset({"cmdb-env", "cmdb-wheel-folder", "cmdb-kit-folder"})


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
    bash = {name: posix(value) for name, value in common.items() if WINDOWS_PATH.match(value)}
    bash.update(settings.manual_bash)
    return common, bash


def powershell_values(settings: settings_module.Settings, common: Values) -> Values:
    """Return the values for PowerShell blocks: no Linux path, and the manual.powershell lines."""
    return kitmanual.powershell_values(common, settings.manual_powershell)


OUTLINE = "Outline.md"
# Each module's docs folder in the repository, with the folder of the manual its pages go in. The
# CMDB's pages keep a folder of their own, since they have a manual of their own, Manual.md and all.
MODULES = {"core": "", "platform": "", "cmdb": "CMDB"}


def folders(docs: Path, others: Sequence[Path] = ()) -> list[tuple[Path, str]]:
    """Return the folders of the manual's pages, each with its place in the manual.

    Outcomes: the docs folder; then each module's docs folder beside it, where the repository has
    it; then each other folder given, such as atcv1's pages, at the manual's top.
    """
    found = [(docs, "")]
    for module, place in MODULES.items():
        folder = docs.parent / module / "docs"
        if folder.is_dir():
            found.append((folder, place))
    return [*found, *((other, "") for other in others)]


def _pages(roots: list[tuple[Path, str]]) -> list[tuple[Path, Path]]:
    """Return each file of the folders with its path in the manual; refuse a path two share."""
    seen: dict[Path, tuple[Path, Path]] = {}
    for root, place in roots:
        for source in sorted(p for p in root.rglob("*") if p.is_file()):
            rest = Path(place) / source.relative_to(root)
            if rest == Path(OUTLINE):
                continue
            if rest in seen:
                raise Refused(f"{rest.as_posix()} is in both {seen[rest][1].parent} and {root}")
            seen[rest] = (source, root)
    return [(source, rest) for rest, (source, _) in seen.items()]


def build(settings: settings_module.Settings, docs: Path, others: Sequence[Path] = ()) -> Report:
    """Write the filled copy of the manual under the output folder and report what it did.

    Outcomes: the copy, from the docs folder, kit-core's folder beside it, and each other folder
    given, with the default repository's values. Refused for a folder that is no
    manual, for the filled copy given as the docs folder, for another kit's folder that is not
    there, and for a page two folders share.
    """
    for other in others:
        if not other.is_dir():
            raise Refused(f"No folder {other}; give the other kit's docs folder")
    roots = folders(docs, others)
    if not any((root / HOME).is_file() for root, place in roots if not place):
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
    if out.exists():
        shutil.rmtree(out)
    for target, content in made:
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, Path):
            shutil.copyfile(content, target)
        else:
            target.write_text(content, encoding="utf-8", newline="\n")
    return report


def _filled(
    settings: settings_module.Settings,
    listed: list[tuple[Path, Path]],
    out: Path,
) -> tuple[Report, list[tuple[Path, Path | str]]]:
    """Return the report of the filled copy and each file it would write under the folder."""
    common, bash = values(settings)
    _, several = stated(settings)
    powershell = powershell_values(settings, common)
    report = Report(out)
    used: set[str] = set()
    left: set[str] = set()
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
        filled, page_used, page_left = page(text, common, bash, powershell)
        if source.name != DEFINING:
            filled, in_text = prose(filled, common)
            page_used |= in_text
        made.append((target, filled))
        report.pages += 1
        report.filled += blocks(filled) - blocks(text)
        used |= page_used
        left |= page_left
    given = set(settings.manual) | set(settings.manual_bash) | set(settings.manual_powershell)
    report.unused = sorted(given - used - RETIRED)
    report.powershell_left = kitmanual.powershell_left(
        common, settings.manual_powershell, left, used
    )
    unfilled = sorted(name for name in left - used if name in FILLABLE and name not in common)
    report.several = {name: several[name] for name in unfilled if name in several}
    report.fillable = {name: FILLABLE[name][0] for name in unfilled if name not in several}
    report.left = sorted(name for name in left - used if name not in unfilled)
    return report, made


# A page that defines the placeholders keeps them as written.
DEFINING = "Placeholders.md"
CODE_SPAN = re.compile(r"`([^`\n]+)`")
# A filled placeholder needs no example after it.
EXAMPLE = re.compile(r"`<([a-z][a-z0-9-]*)>`, such as `[^`\n]+`")
PLACEHOLDER = re.compile(r"<([a-z][a-z0-9-]*)>")


def prose(text: str, common: Values) -> tuple[str, set[str]]:
    """Return the text with each placeholder in a code span outside code blocks given its value.

    Outcomes: a placeholder the values name is replaced inside its backticks, and an example
    after it, as in ", such as `release/1`", is dropped; a code block, a placeholder with no
    value, and anything outside backticks stay as written.
    """
    used: set[str] = set()
    out: list[str] = []
    fenced = False

    def fill(span: re.Match[str]) -> str:
        def one(found: re.Match[str]) -> str:
            name = found.group(1)
            if name in common:
                used.add(name)
                return common[name]
            return found.group(0)

        return "`" + PLACEHOLDER.sub(one, span.group(1)) + "`"

    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
            continue
        if not fenced:
            line = EXAMPLE.sub(
                lambda m: f"`<{m.group(1)}>`" if m.group(1) in common else m.group(0), line
            )
        out.append(line if fenced else CODE_SPAN.sub(fill, line))
    return "\n".join(out), used


def text(report: Report) -> str:
    """Render the report for a person, as kit-core's lines."""
    return "\n".join(lines_of(report))
