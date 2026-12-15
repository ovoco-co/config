"""Settings reads the settings file and gives every module what it names."""

import configparser
import json
import os
import re
import string
import subprocess
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from kitcore import formats as kitformats
from kitcore.sqlserver import Place

from cmkit import extensions as packages
from cmkit import workspace as workspace_module
from cmkit.errors import Failure

SETTINGS_FILE = workspace_module.SETTINGS_FILE


class NoSettingsFile(Failure):
    """The workspace folder has no settings file."""


class ServerUnreached(Exception):
    """The server that keeps the repositories' files could not be reached."""


class BadSettingsFile(Failure):
    """The settings file is not valid TOML; the message names the file and the fault."""


class SettingMissing(Failure):
    """The settings file names no value for a setting a command needs."""


class SettingsFileExists(Exception):
    """The workspace folder has a settings file, which start never writes over."""


ASCII_SMALL = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)


@dataclass(frozen=True)
class RequiredReviewer:
    """A reviewer group the branch requires, on the paths it covers or on every path."""

    group: str
    filename_patterns: tuple[str, ...] = ()
    branches: tuple[str, ...] = ()


REPOSITORY_LINES = (
    "integration_branch",
    "release_branch",
    "release_branches",
    "protected_branches",
    "clone",
    "build",
    "approvers",
    "atc",
    "area",
    "release",
    "parent_branch",
    "project",
)


@dataclass(frozen=True)
class BranchingLines:
    """The branching section: the scheme each repository has where its own table states none."""

    release_branches: tuple[str, ...] = ()
    protected_branches: tuple[str, ...] = ()
    work_item_in_branch: str = ""


@dataclass(frozen=True)
class RepositoryLines:
    """A repository's own lines: its integration branch, release branch, and clone."""

    integration_branch: str
    release_branch: str = ""
    clone: str = ""
    approvers: tuple[str, ...] = ()
    atc: bool = True
    release_branches: tuple[str, ...] = ()
    protected_branches: tuple[str, ...] = ()
    area: str = ""
    release: str = ""
    parent_branch: str = ""
    project: str = ""


@dataclass(frozen=True)
class ShownLine:
    """One line of the settings as a command reads it, with the file it came from."""

    line: str
    value: str
    file: str


@dataclass(frozen=True)
class BranchPolicy:
    """A branch's policy: its work, how changes reach it, its owner, its flow, and its end."""

    work: str
    changes: str
    owner: str
    takes_from: tuple[str, ...]
    sends_to: tuple[str, ...]
    retires: str


@dataclass(frozen=True)
class Policies:
    """The branch policies the settings file states, with the values the kit relies on."""

    build: str = ""
    minimum_approver_count: int = 1
    creator_vote_counts: bool = False
    reset_on_source_push: bool = True
    block_last_pusher_vote: bool = True
    merge_strategy: dict[str, bool] = field(default_factory=dict)
    required_reviewers: list[RequiredReviewer] = field(default_factory=list)
    builds: dict[str, str] = field(default_factory=dict)
    build_repository: str = ""

    def build_of(self, repository: str) -> str:
        """Return the pipeline a repository's pull requests run.

        Outcomes: its builds line; else build, where the file has no repository tables or the
        repository is the one whose table gave build; else blank, for a table with no build line.
        """
        wanted = folded(repository)
        own = next((p for r, p in self.builds.items() if folded(r) == wanted), None)
        if own is not None:
            return own
        if self.build_repository and folded(self.build_repository) != wanted:
            return ""
        return self.build


@dataclass(frozen=True)
class TrackedFiles:
    """The source folders, the generated file patterns, and each language's extensions."""

    folders: tuple[str, ...] = ()
    generated: tuple[str, ...] = ()
    languages: dict[str, tuple[str, ...]] = field(default_factory=dict)


POLICY_FLAGS = ("creator_vote_counts", "reset_on_source_push", "block_last_pusher_vote")
MERGE_LINES = {
    "allow_squash": "allowSquash",
    "allow_no_fast_forward": "allowNoFastForward",
    "allow_rebase": "allowRebase",
    "allow_rebase_merge": "allowRebaseMerge",
}


@dataclass(frozen=True)
class DesignDatabase:
    """One database's design database and delivered database, on one SQL Server."""

    place: Place
    designed: str
    delivered: str
    folders: tuple[str, ...] = ()


@dataclass(frozen=True)
class Settings:
    """The values the settings file states, with their defaults."""

    folder: Path
    name: str
    network: str
    collection: str | None
    project: str | None
    token_variable: str
    approved_state: str
    output_folder: Path
    export_type: str = ""
    number_field: str = ""
    reference_field: str = ""
    category_field: str = ""
    feature_type: str = "Feature"
    design_document_field: str = ""
    story_points_field: str = "Microsoft.VSTS.Scheduling.StoryPoints"
    severity_field: str = "Microsoft.VSTS.Common.Severity"
    defect_types: list[str] = field(default_factory=lambda: ["Bug"])
    planned_increment_field: str = "Custom.PlannedProgramIncrement"
    cause_field: str = "Custom.Cause"
    board_priority_field: str = "Custom.BoardPriority"
    found_in_release_field: str = "Custom.FoundInRelease"
    proposed_fix_field: str = "Microsoft.VSTS.CMMI.ProposedFix"
    workaround_field: str = "Custom.Workaround"
    increments: dict[str, str] = field(default_factory=dict)
    field_map: dict[str, str] = field(default_factory=dict)
    categories: dict[str, str] = field(default_factory=dict)
    repository: str | None = None
    release_types: dict[str, str] = field(default_factory=dict)
    change_types: tuple[str, ...] = ("Feature",)
    release_blocking: list[str] = field(default_factory=list)
    release_blocking_levels: list[str] = field(default_factory=list)
    service_request_type: str = ""
    service_change_type: str = ""
    service_field: str = ""
    service_change_field: str = ""
    service_board: list[str] = field(default_factory=list)
    svd_sections_folder: str = ""
    svd_title: str = "Software Version Description"
    svd_system: str = ""
    svd_markings: str = ""
    svd_prepared_for: str = ""
    svd_prepared_by: str = ""
    svd_distribution: str = ""
    svd_fields: list[str] = field(default_factory=list)
    svd_tailored_out: list[str] = field(default_factory=list)
    integration_branch: str = ""
    release_branch: str = ""
    more_repositories: dict[str, str] = field(default_factory=dict)
    team_lead_group: str = "Team Leads"
    project_lead_group: str = "Project Leads"
    report_period_days: int = 90
    tag_groups: list[str] = field(
        default_factory=lambda: ["Build Engineers", "Configuration Management"]
    )
    unit_test_evidence: str = "unit test"
    withdrawn_states: list[str] = field(default_factory=lambda: ["Removed"])
    approvers: list[str] = field(default_factory=list)
    tracking_approvers: list[str] = field(default_factory=list)
    approver_group: str = "Product Owners"
    atc_evidence_store: str = ""
    atc_requirements: str = ""
    atc_requirement_field: str = ""
    atc_sources_folders: list[str] = field(default_factory=list)
    atc_specifications: dict[str, list[str]] = field(default_factory=dict)
    manual: dict[str, str] = field(default_factory=dict)
    manual_bash: dict[str, str] = field(default_factory=dict)
    manual_powershell: dict[str, str] = field(default_factory=dict)
    warehouse_server: str = ""
    warehouse_port: int = 1433
    warehouse_authentication: str = "sql"
    warehouse_user: str = ""
    warehouse_password_variable: str = "CM_WAREHOUSE_PASSWORD"
    warehouse_cm_database: str = ""
    warehouse_database: str = ""
    warehouse_schema: str = "wh"
    warehouse_rebuildable: bool = False
    warehouse_rebuild_user: str = ""
    warehouse_rebuild_password_variable: str = "CM_WAREHOUSE_REBUILD_PASSWORD"
    warehouse_certificate: str = ""
    document_contract: str = ""
    policies: Policies | None = None
    code_clone: str = ""
    tracked_files: TrackedFiles | None = None
    designs: dict[str, DesignDatabase] = field(default_factory=dict)
    repository_lines: dict[str, RepositoryLines] = field(default_factory=dict)
    branching: BranchingLines = field(default_factory=BranchingLines)
    code_tables: bool = False
    layout: str = "single"
    settings_repository: str = ""
    settings_branch: str = "main"
    settings_project: str = ""
    comment_limit: int = 20
    refuse_full_copy: bool = False
    branch_policies: dict[str, dict[str, "BranchPolicy"]] = field(default_factory=dict)
    shown: dict[str, tuple["ShownLine", ...]] = field(default_factory=dict)
    repository_projects: dict[str, str] = field(default_factory=dict)
    packages: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def change_type_field(self) -> str:
        """Return the Feature field with the change request's type, as intake.fields maps it."""
        return self.field_map.get(self.category_field, "") if self.category_field else ""

    def require_work_tracking(self) -> tuple[str, str]:
        """Return the collection and project, or raise SettingMissing naming the first absent."""
        if not self.collection:
            raise SettingMissing("Settings file names no work_tracking.collection")
        if not self.project:
            raise SettingMissing("Settings file names no work_tracking.project")
        return self.collection, self.project

    def repositories(self) -> list[tuple[str, str]]:
        """Return each repository with its integration branch, the code section's first."""
        main = [(self.repository, self.integration_branch)] if self.repository else []
        return [*main, *self.more_repositories.items()]

    def project_of(self, repository: str) -> str | None:
        """Return the project a repository is in: the one its table or entry names, else the one."""
        wanted = folded(repository)
        return next(
            (p for r, p in self.repository_projects.items() if folded(r) == wanted), self.project
        )

    def projects(self) -> list[str]:
        """Return each project the repositories are in, in the order of the app's list."""
        listed = list(dict.fromkeys(self.repository_projects.values()))
        return listed or ([self.project] if self.project else [])

    def repositories_in(self, project: str) -> list[str]:
        """Return the repositories of one project, in the order of the settings."""
        return [r for r, _ in self.repositories() if self.project_of(r) == project]

    def within(self, project: str) -> "Settings":
        """Return the settings of one project's repositories, the first in the code's place.

        Outcomes: SettingMissing where no repository of the settings is in the project.
        """
        names = self.repositories_in(project)
        if not names:
            raise SettingMissing(f"No repository the settings list is in the project {project}")
        focus = self.as_code(names[0])
        return replace(
            focus,
            project=project,
            more_repositories={r: b for r, b in focus.more_repositories.items() if r in names},
            repository_projects={r: p for r, p in self.repository_projects.items() if r in names},
        )

    def branch_of(self, repository: str) -> str | None:
        """Return a repository's integration branch, its name matched as the store matches it.

        Outcomes: the branch of the repository whose name differs from the one given only in the
        capitals of its letters A to Z, or not at all; None where the settings file names none.
        """
        wanted = folded(repository)
        return next((b for r, b in self.repositories() if folded(r) == wanted), None)

    def release_branch_of(self, repository: str) -> str:
        """Return a repository's release branch, its name matched as the store matches it.

        Outcomes: the branch its own lines name; an empty text where it has none.
        """
        wanted = folded(repository)
        return next(
            (
                lines.release_branch
                for r, lines in self.repository_lines.items()
                if folded(r) == wanted
            ),
            "",
        )

    def area_of(self, repository: str) -> str:
        """Return the area path of a repository's work, its name matched as the store matches it.

        Outcomes: the area its own lines name; an empty text where it has none.
        """
        wanted = folded(repository)
        return next(
            (lines.area for r, lines in self.repository_lines.items() if folded(r) == wanted),
            "",
        )

    def release_of(self, repository: str) -> str:
        """Return the release a repository's integration branch is toward, or an empty text."""
        wanted = folded(repository)
        return next(
            (lines.release for r, lines in self.repository_lines.items() if folded(r) == wanted),
            "",
        )

    def parent_branch_of(self, repository: str) -> str:
        """Return the branch a repository's release branches are cut from, `master` by default."""
        wanted = folded(repository)
        return next(
            (
                lines.parent_branch
                for r, lines in self.repository_lines.items()
                if folded(r) == wanted and lines.parent_branch
            ),
            "master",
        )

    def as_code(self, repository: str | None) -> "Settings":
        """Return the settings with the repository named in the code section's place.

        Outcomes: the settings as they are for no name or the code section's; for another code
        repository, its name as the settings file spells it, its branch, the code section's
        repository first among the others, and no release branch, which is the code
        section's repository's; SettingMissing for a name the file lacks.
        """
        if repository is None or (
            self.repository and folded(repository) == folded(self.repository)
        ):
            return self
        found = next((r for r, _ in self.repositories() if folded(r) == folded(repository)), None)
        if found is None:
            raise SettingMissing(
                f"Settings file names no repository {repository}; list it under code.repositories,"
                " or under repositories in the split layout's settings.toml"
            )
        rest = {r: b for r, b in self.repositories() if r != found}
        own = self.repository_lines.get(found, RepositoryLines(self.more_repositories[found]))
        return replace(
            self,
            repository=found,
            integration_branch=own.integration_branch,
            release_branch=own.release_branch,
            code_clone=own.clone,
            more_repositories=rest,
            approvers=list(own.approvers) or self.tracking_approvers,
        )

    def runs_atc(self, repository: str = "") -> bool:
        """Say whether the repository runs ATC; with no name, the settings' own repository.

        Outcomes: false where the repository's table has the line atc = false; true for each
        other repository, and for a name the file lacks.
        """
        wanted = folded(repository or self.repository or "")
        return next(
            (own.atc for name, own in self.repository_lines.items() if folded(name) == wanted),
            True,
        )

    def require_repository(self) -> str:
        """Return the repository, or raise SettingMissing naming the absent code line."""
        if not self.repository:
            raise SettingMissing(
                "Settings file lists no repository; add a table for each under code.repositories,"
                " or under repositories in the split layout's settings.toml"
            )
        if not self.integration_branch:
            raise SettingMissing("Settings file names no code.integration_branch")
        return self.repository

    def require_service(self) -> None:
        """Raise SettingMissing naming the first absent line that describes service work items."""
        for line in ("request_type", "change_type", "service_field"):
            if not getattr(self, "service_" + line.removeprefix("service_")):
                raise SettingMissing(f"Settings file names no service.{line}")

    @property
    def warehouse_place(self) -> Place:
        """Return the warehouse's SQL Server and sign-in."""
        return Place(
            self.warehouse_server,
            self.warehouse_port,
            self.warehouse_authentication,
            self.warehouse_user,
            self.warehouse_password_variable,
            self.warehouse_certificate,
        )

    def require_design(self, name: str) -> DesignDatabase:
        """Return the named database's designs section, or raise SettingMissing naming a gap."""
        found = self.designs.get(name)
        if found is None:
            raise SettingMissing(f"Settings file names no designs.{name}")
        for line, value in (
            ("server", found.place.server),
            ("designed", found.designed),
            ("delivered", found.delivered),
        ):
            if not value:
                raise SettingMissing(f"Settings file names no designs.{name}.{line}")
        if found.place.authentication == "sql" and not found.place.user:
            raise SettingMissing(f"Settings file names no designs.{name}.user")
        return found

    def require_folders(self, name: str) -> tuple[str, ...]:
        """Return the named database's script folders, or raise SettingMissing naming a gap."""
        found = self.require_design(name)
        if not found.folders:
            raise SettingMissing(f"Settings file names no designs.{name}.folders")
        return found.folders

    def require_warehouse(self) -> None:
        """Raise SettingMissing naming the first absent line the warehouse commands need."""
        for line in ("server", "cm_database"):
            if not getattr(self, f"warehouse_{line}"):
                raise SettingMissing(f"Settings file names no warehouse.{line}")
        if self.warehouse_authentication == "sql" and not self.warehouse_user:
            raise SettingMissing("Settings file names no warehouse.user")

    def require_policies(self) -> Policies:
        """Return the stated policies, or raise SettingMissing naming the section or its build."""
        if self.policies is None:
            raise SettingMissing(
                "Settings file names no policies section; state the policies the branch has to"
                " have. See Policies Section on Settings File"
            )
        if not self.policies.build and self.code_tables:
            raise SettingMissing(
                f"Settings file names no code.repositories.{self.repository}.build; name the"
                " pipeline that validates the repository's pull requests, or give it on the build"
                f" line of {self.repository}'s cm-repository.toml in the split layout"
            )
        if not self.policies.build:
            raise SettingMissing(
                "Settings file names no policies.build; name the pipeline that validates pull"
                " requests"
            )
        return self.policies

    def require_intake(self) -> None:
        """Raise SettingMissing naming the first absent line that describes the export."""
        for line in ("export_type", "number_field", "reference_field"):
            if not getattr(self, line):
                raise SettingMissing(f"Settings file names no intake.{line}")


KNOWN: dict[str, tuple[str, ...] | None] = {
    "workspace": ("name", "network"),
    "work_tracking": (
        "collection",
        "project",
        "token_variable",
        "approved_state",
        "withdrawn_states",
        "approvers",
        "approver_group",
        "design_document_field",
        "story_points_field",
        "severity_field",
        "defect_types",
        "change_types",
        "planned_increment_field",
        "increments",
        "cause_field",
        "board_priority_field",
        "found_in_release_field",
        "proposed_fix_field",
        "workaround_field",
    ),
    "code": (
        "repository",
        "integration_branch",
        "release_branch",
        "repositories",
        "team_lead_group",
        "project_lead_group",
        "tag_groups",
        "report_period_days",
        "unit_test_evidence",
        "clone",
        "default",
    ),
    "intake": (
        "export_type",
        "number_field",
        "reference_field",
        "category_field",
        "feature_type",
        "fields",
        "categories",
    ),
    "release": ("blocking_categories", "blocking_levels", "types"),
    "service": ("request_type", "change_type", "service_field", "change_field", "board"),
    "svd": (
        "sections_folder",
        "title",
        "system",
        "markings",
        "prepared_for",
        "prepared_by",
        "distribution",
        "fields",
        "tailored_out",
    ),
    "output": ("folder",),
    "branching": ("release_branches", "protected_branches", "work_item_in_branch"),
    "atc": (
        "evidence_store",
        "requirements",
        "requirement_field",
        "sources_folders",
        "specifications",
        "minimum_gates",
    ),
    "warehouse": (
        "server",
        "port",
        "authentication",
        "user",
        "password_variable",
        "cm_database",
        "database",
        "schema",
        "rebuildable",
        "rebuild_user",
        "rebuild_password_variable",
        "certificate",
    ),
    "document": ("contract",),
    "tracked_files": ("folders", "generated", "languages"),
    "policies": (
        "build",
        "minimum_approver_count",
        *POLICY_FLAGS,
        *MERGE_LINES,
        "required_reviewers",
        "builds",
    ),
    "manual": None,
    "designs": None,
}
DESIGN_LINES = (
    "server",
    "port",
    "authentication",
    "user",
    "password_variable",
    "certificate",
    "designed",
    "delivered",
    "folders",
)
PLACEHOLDER = re.compile(r"(?<!\?P)<[a-z][a-z0-9-]*>")
UNSAFE = '/\\:*?"<>|'


def workspace_folder(option: str | None) -> Path:
    """Return the workspace folder from the option, else CM_WORKSPACE, else the current folder."""
    return Path(option or os.environ.get("CM_WORKSPACE") or Path.cwd()).absolute()


def _required(table: dict[str, Any], section: str, key: str) -> str:
    value = table.get(key)
    if value is not None and not isinstance(value, str):
        raise BadSettingsFile(f"Settings file {section}.{key} has to be text in quotation marks")
    if not value or not value.strip():
        raise SettingMissing(f"Settings file names no {section}.{key}")
    return value.strip()


def _web(address: str) -> bool:
    """Return whether the text is an http or https address with a host and a usable port."""
    if any(c.isspace() for c in address):
        return False
    try:
        parts = urlsplit(address)
        _ = parts.port
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.hostname)


def chosen(given: str | None, environment: Mapping[str, str]) -> str | None:
    """Return the repository a command reads: the one given, else the build's, else None.

    Outcomes: Azure Pipelines sets TF_BUILD to True in a build and BUILD_REPOSITORY_NAME to the
    repository it checked out, so a build's step reads its own repository with no option.
    """
    if given:
        return given
    if environment.get("TF_BUILD", "").lower() != "true":
        return None
    return environment.get("BUILD_REPOSITORY_NAME") or None


def folded(name: str) -> str:
    """Return a repository's name with A to Z in small letters, as the store folds a name."""
    return name.translate(ASCII_SMALL)


def unique(repository: str, branch: str, more: dict[str, str]) -> dict[str, str]:
    """Return the other code repositories, refusing a repository named twice.

    Outcomes: two repositories may have integration branches of one name, since the records of
    a branch's decisions are kept under its repository.
    """
    names = [repository, *more]
    for index, named in enumerate(names):
        if folded(named) in {folded(n) for n in names[:index]}:
            raise BadSettingsFile(f"Settings file names the repository {named} twice")
    return more


def unstarted(folder: Path, manual: dict[str, str]) -> Settings:
    """Return the settings of a folder with no settings file: the folder and the manual lines."""
    return Settings(
        folder=folder,
        name="",
        network="",
        collection=None,
        project=None,
        token_variable="",
        approved_state="",
        output_folder=workspace_module.output(folder),
        manual=manual,
    )


def load(folder: Path) -> Settings:
    """Read settings.toml into Settings; raises NoSettingsFile, BadSettingsFile, SettingMissing."""
    path = workspace_module.settings_file(folder)
    if not path.is_file():
        raise NoSettingsFile(f"No settings file: {path}")
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise BadSettingsFile(
            f"Settings file {path} is not UTF-8 text; save it as UTF-8"
        ) from error
    if is_app_file(text):
        raise SettingMissing(
            f"{path} is the app's settings file; the kit reads each repository's"
            f" {REPOSITORY_FILE} from the server, so run the command with the server in reach"
        )
    return parse(text, path)


START_LINES = (
    ("workspace", "name"),
    ("workspace", "network"),
    ("work_tracking", "collection"),
    ("work_tracking", "project"),
    ("work_tracking", "token_variable"),
    ("code", "repository"),
    ("code", "integration_branch"),
)


def start_text(
    values: dict[str, str],
    manual: dict[str, str] | None = None,
    repositories: list[tuple[str, str, str]] | None = None,
    projects: dict[str, str] | None = None,
) -> str:
    """Return the settings file's text for the start lines and manual lines, one section each.

    Outcomes: a table under code.repositories for each repository, with its integration branch
    and its clone where one is given, the repository and branch values the first; a default
    line where there are two or more; a project line in the table of each repository the
    projects name, which is one in another project than the work tracking section's.
    """
    sections: list[str] = []
    for section in dict.fromkeys(name for name, _ in START_LINES):
        if section == "code":
            continue
        lines = [
            f"{line} = {json.dumps(values[line], ensure_ascii=False)}\n"
            for name, line in START_LINES
            if name == section and values.get(line)
        ]
        if lines:
            sections.append(f"[{section}]\n" + "".join(lines))
    listed = list(repositories or [])
    if not listed and values.get("repository"):
        listed = [(values["repository"], values.get("integration_branch", ""), "")]
    if len(listed) > 1:
        sections.append(f"[code]\ndefault = {json.dumps(listed[0][0], ensure_ascii=False)}\n")
    for repository, branch, clone in listed:
        lines = [f"integration_branch = {json.dumps(branch, ensure_ascii=False)}\n"]
        if (projects or {}).get(repository):
            other = json.dumps((projects or {})[repository], ensure_ascii=False)
            lines.insert(0, f"project = {other}\n")
        if clone:
            lines.append(f"clone = {json.dumps(clone, ensure_ascii=False)}\n")
        name = json.dumps(repository, ensure_ascii=False)
        sections.append(f"[code.repositories.{name}]\n" + "".join(lines))
    if manual:
        lines = [
            f"{name} = {json.dumps(value, ensure_ascii=False)}\n" for name, value in manual.items()
        ]
        sections.append("[manual]\n" + "".join(lines))
    return "\n".join(["format = 1\n", *sections])


def write_start(folder: Path, text: str) -> Path:
    """Write the settings file as UTF-8 with newline ends; raises SettingsFileExists."""
    path = workspace_module.settings_file(folder)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError as error:
        raise SettingsFileExists(f"{path} exists; start never writes over it") from error
    return path


def _toml(body: str, path: Path) -> dict[str, Any]:
    """Return a TOML file's tables; raise BadSettingsFile naming the file and the fault."""
    try:
        return tomllib.loads(body)
    except tomllib.TOMLDecodeError as error:
        advice = (
            "; write a Windows path with forward slashes, or in single quotation marks"
            if "\\" in str(error)
            else ""
        )
        raise BadSettingsFile(f"Settings file {path} is not valid TOML: {error}{advice}") from error


def _formatted(data: dict[str, Any], where: str, kind: str) -> dict[str, Any]:
    """Return a file's tables with its format line taken; raise BadSettingsFile for a bad one."""
    try:
        stated = workspace_module.FORMATS.take(data, where, kind)
    except kitformats.FormatFault as error:
        raise BadSettingsFile(str(error)) from error
    listed = "repositories" in data
    if kind == "settings" and stated is not None and stated != (2 if listed else 1):
        shown = "it has a repositories section" if listed else "it has no repositories section"
        more = _layout_faults(data) if listed else []
        raise BadSettingsFile("\n".join([f"{where} says format {stated}, but {shown}", *more]))
    return data


def parse(body: str, path: Path) -> Settings:
    """Read a settings file's text into Settings for the folder the path is in."""
    return parse_data(_formatted(_toml(body, path), str(path), "settings"), path)


def parse_data(data: dict[str, Any], path: Path) -> Settings:
    """Read a settings file's tables into Settings for the folder the path is in."""
    folder = path.parent

    def table(name: str, inside: dict[str, Any] | None = None, within: str = "") -> dict[str, Any]:
        found = (data if inside is None else inside).get(name, {})
        if not isinstance(found, dict):
            raise BadSettingsFile(f"Settings file {within}{name} has to be a section of lines")
        return found

    def text(section: str, lines: dict[str, Any], key: str) -> str:
        found = lines.get(key)
        if found is None:
            return ""
        if not isinstance(found, str):
            raise BadSettingsFile(
                f"Settings file {section}.{key} has to be text in quotation marks"
            )
        if (section != "output" and "<" in found and ">" in found) or PLACEHOLDER.search(found):
            raise BadSettingsFile(
                f"Settings file {section}.{key} still has its angle brackets; type your own value"
            )
        if any(ord(c) < 32 for c in found):
            raise BadSettingsFile(
                f"Settings file {section}.{key} has a tab or a line end in it, which a backslash"
                " in double quotation marks can make; write a Windows path with forward slashes,"
                " or in single quotation marks"
            )
        return found.strip()

    def filled(section: str, key: str, values: list[str]) -> None:
        if any(PLACEHOLDER.search(value) for value in values):
            raise BadSettingsFile(
                f"Settings file {section}.{key} still has its angle brackets; type your own value"
            )

    def texts(section: str, lines: dict[str, Any], key: str) -> list[str]:
        found = lines.get(key)
        if found is None:
            return []
        if not isinstance(found, list) or not all(isinstance(one, str) for one in found):
            raise BadSettingsFile(
                f"Settings file {section}.{key} has to be a list in square brackets,"
                " each value in quotation marks"
            )
        filled(section, key, found)
        return list(found)

    def pairs(section: str, lines: dict[str, Any]) -> dict[str, str]:
        for key, found in lines.items():
            if not isinstance(found, str):
                raise BadSettingsFile(
                    f"Settings file {section}.{key} has to be text in quotation marks"
                )
        for key, found in lines.items():
            filled(section, str(key), [str(key), str(found)])
        return {str(key): str(found) for key, found in lines.items()}

    package_lines: dict[str, dict[str, Any]] = {}
    for section, lines in data.items():
        if section in packages.APP_SECTIONS and section not in KNOWN:
            known, check = packages.APP_SECTIONS[section]
            if not isinstance(lines, dict):
                raise BadSettingsFile(f"Settings file {section} has to be a section of lines")
            for key in lines:
                if key not in known:
                    raise BadSettingsFile(f"Settings file has no line {section}.{key}")
            faults = check(lines)
            if faults:
                raise BadSettingsFile(f"Settings file: {faults[0]}")
            package_lines[section] = dict(lines)
            continue
        if section not in KNOWN:
            raise BadSettingsFile(f"Settings file has no section {section}")
        allowed = KNOWN[section]
        if isinstance(lines, dict) and allowed is not None:
            for key in lines:
                if key not in allowed:
                    raise BadSettingsFile(f"Settings file has no line {section}.{key}")
    workspace = table("workspace")
    tracking = table("work_tracking")
    output = table("output")
    intake = table("intake")
    code = table("code")
    release = table("release")
    service = table("service")
    svd = table("svd")
    manual = table("manual")
    atc = table("atc")
    branching = table("branching")
    warehouse = table("warehouse")
    document = table("document")
    bash = table("bash", manual, "manual.")
    powershell = table("powershell", manual, "manual.")
    named = table("specifications", atc, "atc.")
    specifications = {str(name): texts("atc.specifications", named, name) for name in named}
    withdrawn = texts("work_tracking", tracking, "withdrawn_states")
    change_types = tuple(texts("work_tracking", tracking, "change_types")) or ("Feature",)
    for key in ("name", "network"):
        filled("workspace", key, [str(workspace.get(key, ""))])
        if any(c in UNSAFE or ord(c) < 32 for c in str(workspace.get(key, ""))):
            raise BadSettingsFile(
                f"Settings file workspace.{key} has a character a filename cannot have"
            )
    address = text("work_tracking", tracking, "collection")
    if address and not _web(address):
        raise BadSettingsFile(
            "Settings file work_tracking.collection has to be a web address that starts with"
            " http:// or https:// and has no space. Write %20 for a space in the collection's"
            " name"
        )
    port = _port("warehouse", warehouse)
    period_days = code.get("report_period_days", 90)
    if isinstance(period_days, bool) or not isinstance(period_days, int) or period_days < 1:
        raise BadSettingsFile(
            "Settings file code.report_period_days has to be a whole number of days from 1"
        )
    rebuildable = warehouse.get("rebuildable", False)
    if not isinstance(rebuildable, bool):
        raise BadSettingsFile("Settings file warehouse.rebuildable has to be true or false")
    sign_in = _sign_in("warehouse", text("warehouse", warehouse, "authentication"))
    designs = {}
    for name in table("designs"):
        section = f"designs.{name}"
        lines = table(str(name), table("designs"), "designs.")
        for key in lines:
            if key not in DESIGN_LINES:
                raise BadSettingsFile(f"Settings file has no line {section}.{key}")
        place = Place(
            text(section, lines, "server"),
            _port(section, lines),
            _sign_in(section, text(section, lines, "authentication")),
            text(section, lines, "user"),
            text(section, lines, "password_variable") or "CM_DESIGN_PASSWORD",
            _certificate(path.parent, text(section, lines, "certificate")),
        )
        folders = tuple(
            f.replace("\\", "/").removeprefix("./").strip("/")
            for f in texts(section, lines, "folders")
        )
        if any(not folder for folder in folders):
            raise BadSettingsFile(
                f"Settings file {section}.folders has an empty folder; name each folder"
                " from the top of the repository"
            )
        designs[str(name)] = DesignDatabase(
            place,
            text(section, lines, "designed"),
            text(section, lines, "delivered"),
            folders,
        )
    code_form = _code_form(data, code, table, text)
    cm_database = text("warehouse", warehouse, "cm_database")
    in_cmdb = _cmdb_database(path.parent, data)
    if cm_database and in_cmdb and cm_database.casefold() != in_cmdb.casefold():
        raise BadSettingsFile(
            f"warehouse.cm_database names {cm_database} and cmdb.database names {in_cmdb};"
            " name the CM database once, in the cmdb section"
        )
    cm_database = cm_database or in_cmdb
    out = text("output", output, "folder")
    if out and (Path(out).is_absolute() or ".." in Path(out).parts):
        raise BadSettingsFile(
            "Settings file output.folder has to be a folder under the workspace folder"
        )
    made = Settings(
        packages=package_lines,
        folder=folder,
        name=_required(workspace, "workspace", "name"),
        network=_required(workspace, "workspace", "network"),
        collection=text("work_tracking", tracking, "collection") or None,
        project=text("work_tracking", tracking, "project") or None,
        token_variable=text("work_tracking", tracking, "token_variable") or "CM_TOKEN",
        approved_state=text("work_tracking", tracking, "approved_state") or "Approved",
        output_folder=workspace_module.output(folder, out),
        export_type=text("intake", intake, "export_type"),
        number_field=text("intake", intake, "number_field"),
        reference_field=text("intake", intake, "reference_field"),
        category_field=text("intake", intake, "category_field"),
        feature_type=text("intake", intake, "feature_type") or "Feature",
        field_map=pairs("intake.fields", table("fields", intake, "intake.")),
        categories=_categories(pairs("intake.categories", table("categories", intake, "intake."))),
        repository=code_form.repository or None,
        release_types=pairs("release.types", table("types", release, "release.")),
        release_blocking=texts("release", release, "blocking_categories"),
        release_blocking_levels=texts("release", release, "blocking_levels"),
        change_types=change_types,
        service_request_type=text("service", service, "request_type"),
        service_change_type=text("service", service, "change_type"),
        service_field=text("service", service, "service_field"),
        service_change_field=text("service", service, "change_field"),
        service_board=texts("service", service, "board"),
        svd_sections_folder=text("svd", svd, "sections_folder"),
        svd_title=text("svd", svd, "title") or "Software Version Description",
        svd_system=text("svd", svd, "system"),
        svd_markings=text("svd", svd, "markings"),
        svd_prepared_for=text("svd", svd, "prepared_for"),
        svd_prepared_by=text("svd", svd, "prepared_by"),
        svd_distribution=text("svd", svd, "distribution"),
        svd_fields=texts("svd", svd, "fields"),
        svd_tailored_out=texts("svd", svd, "tailored_out"),
        integration_branch=code_form.integration_branch,
        release_branch=code_form.release_branch,
        team_lead_group=text("code", code, "team_lead_group") or "Team Leads",
        project_lead_group=text("code", code, "project_lead_group") or "Project Leads",
        report_period_days=period_days,
        tag_groups=texts("code", code, "tag_groups")
        if "tag_groups" in code
        else ["Build Engineers", "Configuration Management"],
        unit_test_evidence=text("code", code, "unit_test_evidence") or "unit test",
        more_repositories=unique(
            code_form.repository,
            code_form.integration_branch,
            code_form.more
            if code_form.tables
            else pairs("code.repositories", table("repositories", code, "code.")),
        ),
        withdrawn_states=withdrawn if "withdrawn_states" in tracking else ["Removed"],
        approvers=texts("work_tracking", tracking, "approvers"),
        approver_group=text("work_tracking", tracking, "approver_group") or "Product Owners",
        design_document_field=text("work_tracking", tracking, "design_document_field"),
        story_points_field=text("work_tracking", tracking, "story_points_field")
        or "Microsoft.VSTS.Scheduling.StoryPoints",
        severity_field=text("work_tracking", tracking, "severity_field")
        or "Microsoft.VSTS.Common.Severity",
        defect_types=texts("work_tracking", tracking, "defect_types") or ["Bug"],
        planned_increment_field=text("work_tracking", tracking, "planned_increment_field")
        or "Custom.PlannedProgramIncrement",
        cause_field=text("work_tracking", tracking, "cause_field") or "Custom.Cause",
        board_priority_field=text("work_tracking", tracking, "board_priority_field")
        or "Custom.BoardPriority",
        found_in_release_field=text("work_tracking", tracking, "found_in_release_field")
        or "Custom.FoundInRelease",
        proposed_fix_field=text("work_tracking", tracking, "proposed_fix_field")
        or "Microsoft.VSTS.CMMI.ProposedFix",
        workaround_field=text("work_tracking", tracking, "workaround_field") or "Custom.Workaround",
        increments=pairs(
            "work_tracking.increments", table("increments", tracking, "work_tracking.")
        ),
        atc_evidence_store=text("atc", atc, "evidence_store"),
        atc_requirements=text("atc", atc, "requirements"),
        atc_requirement_field=text("atc", atc, "requirement_field"),
        atc_sources_folders=texts("atc", atc, "sources_folders"),
        atc_specifications=specifications,
        manual=pairs(
            "manual", {k: v for k, v in manual.items() if k not in ("bash", "powershell")}
        ),
        manual_bash=pairs("manual.bash", bash),
        manual_powershell=pairs("manual.powershell", powershell),
        warehouse_server=text("warehouse", warehouse, "server"),
        warehouse_port=port,
        warehouse_authentication=sign_in,
        warehouse_user=text("warehouse", warehouse, "user"),
        warehouse_password_variable=text("warehouse", warehouse, "password_variable")
        or "CM_WAREHOUSE_PASSWORD",
        warehouse_cm_database=cm_database,
        warehouse_database=text("warehouse", warehouse, "database") or cm_database,
        warehouse_schema=text("warehouse", warehouse, "schema") or "wh",
        warehouse_rebuildable=rebuildable,
        warehouse_certificate=_certificate(
            path.parent, text("warehouse", warehouse, "certificate")
        ),
        warehouse_rebuild_user=text("warehouse", warehouse, "rebuild_user"),
        warehouse_rebuild_password_variable=text(
            "warehouse", warehouse, "rebuild_password_variable"
        )
        or "CM_WAREHOUSE_REBUILD_PASSWORD",
        document_contract=text("document", document, "contract"),
        policies=code_form.policies,
        branching=_branching(branching),
        code_clone=code_form.clone,
        tracked_files=_tracked(data["tracked_files"]) if "tracked_files" in data else None,
        designs=designs,
    )
    made = replace(
        made,
        repository_lines=_lines_of(made, code_form),
        repository_projects=_table_projects(made.project, code_form),
        code_tables=code_form.tables,
        shown={
            "*": tuple(
                ShownLine(line, _shown_value(value), SETTINGS_FILE)
                for line, value in _flat("", data)
            )
        },
    )
    default_lines = made.repository_lines.get(made.repository or "")
    made = replace(
        made,
        tracking_approvers=made.approvers,
        approvers=list(default_lines.approvers)
        if default_lines and default_lines.approvers
        else made.approvers,
    )
    if made.policies is None or not made.policies.builds:
        return made
    return replace(made, policies=replace(made.policies, builds=_named(made, made.policies.builds)))


@dataclass(frozen=True)
class CodeForm:
    """The repositories the code section lists, in either of its two forms."""

    tables: bool
    repository: str
    integration_branch: str
    release_branch: str
    clone: str
    more: dict[str, str]
    lines: dict[str, RepositoryLines]
    policies: "Policies | None"


def _listing(names: list[str]) -> str:
    """Return names joined with commas and a last "and"."""
    if len(names) < 3:
        return " and ".join(names)
    return ", ".join(names[:-1]) + ", and " + names[-1]


def _code_form(data: dict[str, Any], code: dict[str, Any], table: Any, text: Any) -> CodeForm:
    """Read the code section's repositories, as tables of their own lines or in the earlier form.

    Outcomes: the default repository's lines, the others' branches, each one's own lines, and the
    policies with each table's build line; BadSettingsFile for a table with a line it does not
    have or no integration branch, a default that names no table, two tables and no default, and
    a table beside the lines of the earlier form.
    """
    listed = table("repositories", code, "code.")
    raw_policies = data.get("policies")
    if not any(isinstance(lines, dict) for lines in listed.values()):
        if "default" in code:
            raise BadSettingsFile(
                "Settings file code.default names the default among the tables under"
                " code.repositories, and the file lists none"
            )
        policies = _policies(raw_policies) if "policies" in data else None
        return CodeForm(
            False,
            text("code", code, "repository"),
            text("code", code, "integration_branch"),
            text("code", code, "release_branch"),
            text("code", code, "clone"),
            {},
            {},
            policies,
        )
    for name, lines in listed.items():
        if not isinstance(lines, dict):
            raise BadSettingsFile(
                f"Settings file code.repositories.{name} has to be a table of the repository's"
                f" lines, written [code.repositories.{name}]"
            )
    for line in ("repository", "integration_branch", "release_branch", "clone"):
        if line in code:
            raise BadSettingsFile(
                f"Settings file code.{line} is for a file that lists no repository tables; give"
                " each repository's lines in its table under code.repositories"
            )
    if isinstance(raw_policies, dict):
        for line in ("build", "builds"):
            if line in raw_policies:
                raise BadSettingsFile(
                    f"Settings file policies.{line} is for a file that lists no repository"
                    " tables; give each repository's pipeline on the build line of its table"
                    " under code.repositories"
                )
    own: dict[str, RepositoryLines] = {}
    builds: dict[str, str] = {}
    for name, lines in listed.items():
        section = f"code.repositories.{name}"
        for key in lines:
            if key == "approver_group":
                raise BadSettingsFile(
                    f"Settings file {section}.approver_group: the approval group is one for the"
                    " project; give it on work_tracking.approver_group"
                )
            if key not in REPOSITORY_LINES:
                raise BadSettingsFile(f"Settings file has no line {section}.{key}")
        branch = text(section, lines, "integration_branch")
        if not branch:
            raise BadSettingsFile(f"Settings file names no {section}.integration_branch")
        if "release_branch" in lines and "release_branches" in lines:
            raise BadSettingsFile(
                f"Settings file {section} has release_branch and release_branches; keep one"
            )
        if not isinstance(lines.get("atc", True), bool):
            raise BadSettingsFile(f"Settings file {section}.atc has to be true or false")
        own[str(name)] = RepositoryLines(
            branch,
            text(section, lines, "release_branch"),
            text(section, lines, "clone"),
            _names(section, lines.get("approvers", [])),
            bool(lines.get("atc", True)),
            _branches(section, "release_branches", lines),
            _branches(section, "protected_branches", lines),
            text(section, lines, "area").rstrip("\\"),
            text(section, lines, "release"),
            text(section, lines, "parent_branch"),
            text(section, lines, "project"),
        )
        if text(section, lines, "build"):
            builds[str(name)] = text(section, lines, "build")
    names = list(own)
    named = text("code", code, "default")
    if not named and len(names) > 1:
        raise BadSettingsFile(
            f"Settings file lists the repositories {_listing(names)} and no code.default; name"
            " the one a command reads when --repository is left out"
        )
    default = next((n for n in names if folded(n) == folded(named or names[0])), None)
    if default is None:
        raise BadSettingsFile(
            f"Settings file code.default names {named}, which code.repositories does not list"
        )
    policies = _policies(raw_policies) if "policies" in data else None
    if builds:
        policies = replace(
            policies or Policies(),
            build=builds.get(default, ""),
            builds={n: b for n, b in builds.items() if n != default},
            build_repository=default,
        )
    first = own[default]
    return CodeForm(
        True,
        default,
        first.integration_branch,
        first.release_branch,
        first.clone,
        {n: lines.integration_branch for n, lines in own.items() if n != default},
        own,
        policies,
    )


def _branching(lines: dict[str, Any]) -> BranchingLines:
    """Read the branching section; raise BadSettingsFile naming a line of the wrong kind."""
    pattern = lines.get("work_item_in_branch", "")
    if not isinstance(pattern, str):
        raise BadSettingsFile(
            "Settings file branching.work_item_in_branch has to be text in quotation marks"
        )
    if pattern:
        try:
            groups = re.compile(pattern).groups
        except re.error as fault:
            raise BadSettingsFile(
                f"Settings file branching.work_item_in_branch is no pattern the kit can read:"
                f" {fault}"
            ) from None
        if groups != 1:
            raise BadSettingsFile(
                "Settings file branching.work_item_in_branch has to be a pattern with one pair"
                " of round brackets, around the work item's number"
            )
    return BranchingLines(
        _branches("branching", "release_branches", lines),
        _branches("branching", "protected_branches", lines),
        pattern,
    )


def _branches(section: str, line: str, lines: Any) -> tuple[str, ...]:
    """Read a list of branch names; raise BadSettingsFile naming an item of the wrong kind."""
    given = lines.get(line, [])
    if not isinstance(given, list) or not all(isinstance(n, str) and n.strip() for n in given):
        raise BadSettingsFile(f"Settings file {section}.{line} has to be a list of branch names")
    for item in given:
        if item == "*":
            raise BadSettingsFile(
                f"Settings file {section}.{line}: * names each branch; give the start of the names"
            )
        if "*" in item[:-1]:
            raise BadSettingsFile(
                f"Settings file {section}.{line}: {item} has a star that is not at its end"
            )
    return tuple(given)


def _names(section: str, given: Any) -> tuple[str, ...]:
    """Return a repository table's approvers, refusing a value that is not a list of names."""
    if not isinstance(given, list) or not all(isinstance(n, str) for n in given):
        raise BadSettingsFile(f"Settings file {section}.approvers has to be a list of names")
    return tuple(given)


def _lines_of(made: "Settings", form: CodeForm) -> dict[str, RepositoryLines]:
    """Return each repository's own lines; in the earlier form the code section's alone has more."""
    if form.tables:
        return form.lines
    found = {r: RepositoryLines(b) for r, b in made.more_repositories.items()}
    if made.repository:
        found = {
            made.repository: RepositoryLines(
                made.integration_branch, made.release_branch, made.code_clone
            ),
            **found,
        }
    return found


def _table_projects(project: str | None, form: CodeForm) -> dict[str, str]:
    """Return each repository's project where a table of a single file names one, else {}.

    Outcomes: a repository whose table leaves the line out is in the work tracking section's
    project; a file none of whose tables has the line gives {}, as it did before the line.
    """
    if not form.tables or not any(lines.project for lines in form.lines.values()):
        return {}
    return {name: lines.project or project or "" for name, lines in form.lines.items()}


def _named(made: Settings, builds: dict[str, str]) -> dict[str, str]:
    """Return the builds lines with each repository spelled as the code sections spell it.

    Outcomes: BadSettingsFile naming a repository neither code section names.
    """
    found: dict[str, str] = {}
    for repository, pipeline in builds.items():
        spelled = next((r for r, _ in made.repositories() if folded(r) == folded(repository)), None)
        if spelled is None:
            raise BadSettingsFile(
                f"Settings file policies.builds names the repository {repository},"
                " which neither code section names"
            )
        found[spelled] = pipeline
    return found


def _port(section: str, lines: dict[str, Any]) -> int:
    port = lines.get("port", 1433)
    if not isinstance(port, int) or isinstance(port, bool) or not 0 < port < 65536:
        raise BadSettingsFile(f"Settings file {section}.port has to be a whole number, 1 to 65535")
    return port


def _certificate(folder: Path, given: str) -> str:
    """Return the certificate file's path, from the workspace folder where it is not absolute."""
    if not given:
        return ""
    path = Path(given)
    return str(path if path.is_absolute() else folder / path)


def _sign_in(section: str, given: str) -> str:
    sign_in = given or "sql"
    if sign_in not in ("sql", "windows"):
        raise BadSettingsFile(
            f"Settings file {section}.authentication has to be sql or windows, not {sign_in}"
        )
    return sign_in


def _categories(lines: dict[str, str]) -> dict[str, str]:
    """Return each CR Type's category in capitals; raise BadSettingsFile for one not ER or DR."""
    for kind, category in lines.items():
        if category.upper() not in ("ER", "DR"):
            raise BadSettingsFile(f'Settings file intake.categories."{kind}" has to be ER or DR')
    return {kind: category.upper() for kind, category in lines.items()}


def _tracked(lines: Any) -> TrackedFiles:
    """Read the tracked files section; raise BadSettingsFile naming a value of the wrong kind."""
    if not isinstance(lines, dict):
        raise BadSettingsFile("Settings file tracked_files has to be a section of lines")

    def listed(name: str, found: Any) -> tuple[str, ...]:
        if not isinstance(found, list) or not all(isinstance(one, str) for one in found):
            raise BadSettingsFile(
                f"Settings file {name} has to be a list in square brackets,"
                " each value in quotation marks"
            )
        return tuple(found)

    languages = lines.get("languages", {})
    if not isinstance(languages, dict):
        raise BadSettingsFile("Settings file tracked_files.languages has to be a section of lines")
    folders = tuple(
        f.replace("\\", "/").removeprefix("./").strip("/")
        for f in listed("tracked_files.folders", lines.get("folders", []))
    )
    if any(not folder for folder in folders):
        raise BadSettingsFile(
            "Settings file tracked_files.folders has an empty folder; name each folder"
            " from the top of the repository"
        )
    named = {
        str(name): listed(f"tracked_files.languages.{name}", extensions)
        for name, extensions in languages.items()
    }
    for name, extensions in named.items():
        for extension in extensions:
            if not extension.startswith("."):
                raise BadSettingsFile(
                    f'Settings file tracked_files.languages.{name} extension "{extension}"'
                    f' has no dot; write ".{extension}"'
                )
    return TrackedFiles(
        folders=folders,
        generated=listed("tracked_files.generated", lines.get("generated", [])),
        languages=named,
    )


def _policies(lines: Any) -> Policies:
    """Read the policies section; raise BadSettingsFile naming a line of the wrong kind."""
    if not isinstance(lines, dict):
        raise BadSettingsFile("Settings file policies has to be a section of lines")
    build = lines.get("build", "")
    if not isinstance(build, str):
        raise BadSettingsFile("Settings file policies.build has to be text in quotation marks")
    if PLACEHOLDER.search(build):
        raise BadSettingsFile(
            "Settings file policies.build still has its angle brackets; type your own value"
        )
    count = lines.get("minimum_approver_count", 1)
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise BadSettingsFile(
            "Settings file policies.minimum_approver_count has to be a whole number, 1 or more"
        )
    for line in (*POLICY_FLAGS, *MERGE_LINES):
        if line in lines and not isinstance(lines[line], bool):
            raise BadSettingsFile(f"Settings file policies.{line} has to be true or false")
    builds = lines.get("builds", {})
    if not isinstance(builds, dict) or not all(isinstance(p, str) for p in builds.values()):
        raise BadSettingsFile(
            "Settings file policies.builds has to be lines of a repository's name and its"
            " pipeline's name, each in quotation marks"
        )
    if any(PLACEHOLDER.search(p) for p in builds.values()):
        raise BadSettingsFile(
            "Settings file policies.builds still has its angle brackets; type your own value"
        )
    return Policies(
        builds={r: p.strip() for r, p in builds.items()},
        build=build.strip(),
        minimum_approver_count=count,
        **{line: lines[line] for line in POLICY_FLAGS if line in lines},
        merge_strategy={name: lines[line] for line, name in MERGE_LINES.items() if line in lines},
        required_reviewers=[_reviewer(one) for one in lines.get("required_reviewers", [])],
    )


def _reviewer(lines: Any) -> RequiredReviewer:
    """Read one required reviewer; raise BadSettingsFile naming what is wrong with it."""
    within = "Settings file policies.required_reviewers"
    if not isinstance(lines, dict):
        raise BadSettingsFile(f"{within} has to be written as [[policies.required_reviewers]]")
    for key in lines:
        if key not in ("group", "filename_patterns", "branches"):
            raise BadSettingsFile(f"{within} has no line {key}")
    group = lines.get("group")
    if not isinstance(group, str) or not group.strip():
        raise BadSettingsFile(f"{within} names no group; give the group's name in quotation marks")
    if PLACEHOLDER.search(group):
        raise BadSettingsFile(f"{within} still has its angle brackets; type your own value")
    patterns = lines.get("filename_patterns", [])
    if not isinstance(patterns, list) or not all(isinstance(p, str) for p in patterns):
        raise BadSettingsFile(
            f"{within}.filename_patterns has to be a list in square brackets,"
            " each path in quotation marks"
        )
    branches = _branches("policies.required_reviewers", "branches", lines)
    return RequiredReviewer(group.strip(), tuple(patterns), branches)


REPOSITORY_FILE = "cm-repository.toml"
LOCAL_FILE = workspace_module.LOCAL_FILE
DRAFT = "<to be written by the team>"
POLICY_LINES = ("work", "changes", "owner", "takes_from", "sends_to", "retires")
REPOSITORY_FILE_LINES: dict[str, tuple[str, ...] | None] = {
    "repository": ("release_branch", "build", "approvers", "area", "release", "parent_branch"),
    "branching": ("release_branches", "protected_branches", "work_item_in_branch"),
    "atc": ("runs", "requirements"),
    "svd": KNOWN["svd"],
    "branch_policies": None,
}
ENTRY_LINES = (
    "project",
    "integration_branch",
    "release_branch",
    "release_branches",
    "protected_branches",
    "build",
    "approvers",
    "atc",
    "area",
    "release",
    "parent_branch",
)
SETTINGS_LINES = (
    "repository",
    "branch",
    "project",
    "refuse_full_copy",
    "known_differences",
    "comment_limit",
)
REPOSITORY_HOME = {
    ("work_tracking", "approvers"),
    ("atc", "requirements"),
    ("branching", "release_branches"),
    ("branching", "protected_branches"),
    ("branching", "work_item_in_branch"),
}
LIST_HOME = {
    ("work_tracking", "project"),
    ("code", "repository"),
    ("code", "integration_branch"),
    ("code", "release_branch"),
    ("code", "repositories"),
}
LOCAL_HOME = {("code", "clone"), ("warehouse", "certificate")}

Reader = Callable[[str, str, str], str | None]


def is_app_file(text: str) -> bool:
    """Return whether a settings file's text is the app's file: it has a repositories section."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return False
    return isinstance(data.get("repositories"), dict)


APP_ALONE = ("workspace", "settings", "repositories", "projects", "warehouse", "output")
SERVER_LINES = (("work_tracking", "collection"), ("work_tracking", "token_variable"))


def _project_tables(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return the app's project tables; BadSettingsFile for a line no project table takes.

    Outcomes: a project table may set any line of the app's sections, for a project a
    repository of the list is in, but the server's, the settings repository's, the store's
    output, and the warehouse's; a repository's or the local file's line is refused naming
    its file, as in the app's file.
    """
    tables = data.get("projects", {})
    if not isinstance(tables, dict):
        raise BadSettingsFile("projects is no table; give one table for each project")
    listed = {
        str(e.get("project", "")).strip()
        for e in data.get("repositories", {}).values()
        if isinstance(e, dict)
    }
    for project, lines in tables.items():
        if project not in listed:
            raise BadSettingsFile(
                f"projects.{project} names a project no repository of the repositories section"
                " is in"
            )
        for section, held in lines.items() if isinstance(lines, dict) else []:
            for line in held if isinstance(held, dict) else [""]:
                if section in APP_ALONE or (section, line) in SERVER_LINES:
                    raise BadSettingsFile(
                        f"projects.{project}.{section}.{line} is the app's alone; a project"
                        " table takes the lines of the project's process and rules"
                    )
        _app_placement({k: v for k, v in lines.items() if k != "projects"})
    return tables


def _app_faults(data: dict[str, Any]) -> list[str]:
    """Return a line for each line of the app's file that belongs in another file."""
    found: list[str] = []
    for section, lines in data.items():
        if section in ("settings", "repositories", "projects"):
            continue
        if section == "manual":
            name = next(iter(lines), "") if isinstance(lines, dict) else ""
            found.append(
                f"manual.{name} belongs in {LOCAL_FILE}, not {SETTINGS_FILE}".replace(
                    "manual. ", "manual "
                )
            )
            continue
        if section == "branching":
            name = next(iter(lines), "") if isinstance(lines, dict) else ""
            found.append(f"branching.{name} belongs in {REPOSITORY_FILE}, not {SETTINGS_FILE}")
            continue
        if not isinstance(lines, dict):
            continue
        for line in lines:
            if (section, line) in REPOSITORY_HOME:
                found.append(f"{section}.{line} belongs in {REPOSITORY_FILE}, not {SETTINGS_FILE}")
            elif (section, line) in LOCAL_HOME:
                found.append(f"{section}.{line} belongs in {LOCAL_FILE}, not {SETTINGS_FILE}")
            elif (section, line) in LIST_HOME:
                found.append(
                    f"{section}.{line} belongs in the repositories section of {SETTINGS_FILE},"
                    " one table per repository"
                )
    return found


def _layout_faults(app: dict[str, Any]) -> list[str]:
    """Return each misplaced line of the app's file, and the settings repository where unnamed."""
    found = _app_faults(app)
    lines = app.get("settings", {})
    name = lines.get("repository") if isinstance(lines, dict) else None
    if not isinstance(name, str) or not name.strip():
        found.append("Settings file names no settings.repository")
    return found


def _app_placement(data: dict[str, Any]) -> None:
    """Refuse the lines of a table of the app's file that belong in another file, each named."""
    _project_tables(data)
    found = _app_faults(data)
    if found:
        raise BadSettingsFile("\n".join(found))


def _app_layout(app: dict[str, Any]) -> None:
    """Refuse the app's file for its misplaced lines, each named in the one refusal.

    Outcomes: nothing where each line is in its own file; BadSettingsFile with a line for each
    misplaced line, and one for the settings repository where the file also leaves it unnamed.
    """
    _project_tables(app)
    if _app_faults(app):
        raise BadSettingsFile("\n".join(_layout_faults(app)))


def _entries(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return the app's list of repositories; raise BadSettingsFile for an entry it cannot use."""
    listed = data["repositories"]
    entries: dict[str, dict[str, Any]] = {}
    for name, lines in listed.items():
        section = f"repositories.{name}"
        if not isinstance(lines, dict):
            raise BadSettingsFile(f"Settings file {section} has to be a table, [{section}]")
        for key in lines:
            if key not in ENTRY_LINES:
                raise BadSettingsFile(f"Settings file has no line {section}.{key}")
        for key in ("project", "integration_branch"):
            value = lines.get(key)
            if not isinstance(value, str) or not value.strip():
                raise BadSettingsFile(f"Settings file names no {section}.{key}")
        entries[str(name)] = lines
    if not entries:
        raise BadSettingsFile("Settings file lists no repository under repositories")
    return entries


def _settings_section(data: dict[str, Any]) -> tuple[str, str, bool]:
    """Return the settings repository's name, its branch, and whether inline lines are refused."""
    lines = data.get("settings", {})
    if not isinstance(lines, dict):
        raise BadSettingsFile("Settings file settings has to be a section of lines")
    for key in lines:
        if key not in SETTINGS_LINES:
            raise BadSettingsFile(f"Settings file has no line settings.{key}")
    name = lines.get("repository")
    if not isinstance(name, str) or not name.strip():
        raise SettingMissing("Settings file names no settings.repository")
    refuse = lines.get("refuse_full_copy", False)
    if not isinstance(refuse, bool):
        raise BadSettingsFile("Settings file settings.refuse_full_copy has to be true or false")
    branch = lines.get("branch", "main")
    if not isinstance(branch, str) or not branch.strip():
        raise BadSettingsFile("Settings file settings.branch has to be a branch's name")
    return name.strip(), branch.strip(), refuse


def branch_of_settings(app: dict[str, Any], name: str, branch: str) -> str:
    """Return the settings branch, from the settings repository's entry where it is listed.

    Outcomes: the `branch` line where the settings repository is not in `repositories`; its
    `integration_branch` where the `branch` line is missing; BadSettingsFile where both are given
    and differ.
    """
    entry = next(
        (e for n, e in app.get("repositories", {}).items() if folded(str(n)) == folded(name)),
        None,
    )
    if not isinstance(entry, dict) or not str(entry.get("integration_branch", "")).strip():
        return branch
    listed = str(entry["integration_branch"]).strip()
    if "branch" not in app.get("settings", {}):
        return listed
    if listed != branch:
        raise BadSettingsFile(
            f"Settings file settings.branch is {branch}, and repositories.{name}."
            f"integration_branch "
            f"is {listed}; the settings repository has one integration branch"
        )
    return branch


def _settings_project(app: dict[str, Any], entries: dict[str, dict[str, Any]]) -> str:
    """Return the settings repository's project: its line, else the default repository's."""
    named = app.get("settings", {}).get("project")
    if isinstance(named, str) and named.strip():
        return named.strip()
    default = app.get("code", {}).get("default")
    chosen = next((n for n in entries if folded(n) == folded(str(default or ""))), None)
    return str(entries[chosen or next(iter(entries))]["project"]).strip()


def _local_placement(data: dict[str, Any]) -> None:
    """Refuse the lines of the local file outside its own sections and lines, each named."""
    found: list[str] = []
    for section, lines in data.items():
        # the cmdb section is the CMDB module's, kept here on the computer with the CM database
        if section in ("clones", "manual", "workspaces", "cmdb"):
            continue
        keys = list(lines) if isinstance(lines, dict) else [""]
        for line in keys:
            if (section, line) in (("warehouse", "certificate"), ("kit", "wheels")):
                continue
            if section in KNOWN:
                found.append(f"{section}.{line} belongs in {SETTINGS_FILE}, not {LOCAL_FILE}")
            else:
                found.append(f"{LOCAL_FILE} has no line {section}.{line}")
    if found:
        raise BadSettingsFile("\n".join(found))


def _cmdb_database(folder: Path, data: dict[str, Any]) -> str:
    """Return the CM database the CMDB module's cmdb section names, or "" where none does.

    The section is in the local file where the workspace has one, else in the settings file.
    """
    section = data.get("cmdb")
    if not isinstance(section, dict):
        path = workspace_module.local_file(folder)
        local = _toml(path.read_bytes().decode("utf-8-sig"), path) if path.is_file() else {}
        section = local.get("cmdb")
    named = section.get("database") if isinstance(section, dict) else None
    return named.strip() if isinstance(named, str) else ""


def _read_local(folder: Path) -> dict[str, Any]:
    """Return the local file's tables, checked for lines that belong elsewhere; {} with no file."""
    path = workspace_module.local_file(folder)
    if not path.is_file():
        return {}
    local = _formatted(_toml(path.read_bytes().decode("utf-8-sig"), path), str(path), "local")
    _local_placement(local)
    return local


def local_kit(folder: Path) -> tuple[str, dict[str, str]]:
    """Return the local file's wheel folder and the workspaces it names, each folder as text.

    Outcomes: the folder, "" where it names none, and each named workspace's folder;
    BadSettingsFile for a line that is not text or does not belong in the local file.
    """
    local = _read_local(folder)
    kit = local.get("kit", {})
    wheels = kit.get("wheels", "") if isinstance(kit, dict) else ""
    if not isinstance(wheels, str):
        raise BadSettingsFile(f"{LOCAL_FILE} kit.wheels has to be a folder's path")
    named = local.get("workspaces", {})
    if not isinstance(named, dict):
        raise BadSettingsFile(f"{LOCAL_FILE} workspaces has to be a table of folders")
    for name, value in named.items():
        if not isinstance(value, str) or not value.strip():
            raise BadSettingsFile(f"{LOCAL_FILE} workspaces.{name} has to be a folder's path")
    return wheels.strip(), {str(n): str(v).strip() for n, v in named.items()}


# Each section a retired module wrote, with the cm-kit release that retired it. The kit reads past
# it, and the settings check names it with that release.
RETIRED_REPOSITORY_SECTIONS = {"platform": "0.13.0"}


def retired_sections(data: dict[str, Any]) -> list[str]:
    """Return each section of a repository's file that a retired module wrote, in its order."""
    return [section for section in data if section in RETIRED_REPOSITORY_SECTIONS]


def repository_placement(name: str, data: dict[str, Any]) -> list[tuple[str, str]]:
    """Return each line of a repository's file that is not one of its own, with its message.

    Outcomes: an app line names settings.toml as its file; a line no file has is named as such;
    a section that is no table is named; an empty list for a file of its own lines alone.
    """
    where = f"{REPOSITORY_FILE} of {name}"
    found: list[tuple[str, str]] = []
    for section, lines in data.items():
        if section in RETIRED_REPOSITORY_SECTIONS:
            continue
        if section in packages.SECTIONS and isinstance(lines, dict):
            known, check = packages.SECTIONS[section]
            unknown = [line for line in lines if line not in known]
            found += [(f"{section}.{u}", f"{where} has no line {section}.{u}") for u in unknown]
            if not unknown:
                found += [(section, f"{where}: {fault}") for fault in check(lines)]
            continue
        allowed = REPOSITORY_FILE_LINES.get(section, ())
        if section in REPOSITORY_FILE_LINES and not isinstance(lines, dict):
            found.append((section, f"{where}: {section} has to be a section of lines"))
            continue
        for line in list(lines) if isinstance(lines, dict) else [""]:
            if allowed is None or (allowed and line in allowed):
                continue
            named = f"{section}.{line}"
            if section in KNOWN or section == "projects":
                found.append((named, f"{named} belongs in {SETTINGS_FILE}, not {where}"))
            else:
                found.append((named, f"{where} has no line {named}"))
    return found


def _repository_placement(name: str, data: dict[str, Any]) -> None:
    """Refuse a line of a repository's file that is not one of its own, naming its file."""
    found = repository_placement(name, data)
    if found:
        raise BadSettingsFile(found[0][1])


def branch_policies(name: str, data: dict[str, Any], branch: str) -> dict[str, BranchPolicy]:
    """Return a repository file's branch policies; raise BadSettingsFile for a bad one."""
    return _branch_policies(name, data, branch)


def _branch_policies(name: str, data: dict[str, Any], branch: str) -> dict[str, BranchPolicy]:
    """Read a repository file's branch policies; refuse a policy missing a line or one needed."""
    where = f"{REPOSITORY_FILE} of {name}"
    found: dict[str, BranchPolicy] = {}
    for pattern, lines in data.get("branch_policies", {}).items():
        section = f"branch_policies.{pattern}"
        if not isinstance(lines, dict):
            raise BadSettingsFile(f"{where}: {section} has to be a table of the policy's lines")
        for key in lines:
            if key not in POLICY_LINES:
                raise BadSettingsFile(f"{where} has no line {section}.{key}")
        values: dict[str, Any] = {}
        for key in POLICY_LINES:
            value = lines.get(key)
            if value is None:
                raise BadSettingsFile(f"{where}: the policy of {pattern} has no line {key}")
            listed = key in ("takes_from", "sends_to")
            if listed and (
                not isinstance(value, list) or not all(isinstance(v, str) for v in value)
            ):
                raise BadSettingsFile(
                    f"{where}: {section}.{key} has to be a list of branches in square brackets"
                )
            if not listed and not isinstance(value, str):
                raise BadSettingsFile(f"{where}: {section}.{key} has to be text in quotation marks")
            if DRAFT in (value if listed else [value]):
                raise BadSettingsFile(
                    f"{where}: the policy of {pattern} still reads {DRAFT}; write its {key}"
                )
            values[key] = tuple(value) if listed else value.strip()
        found[str(pattern)] = BranchPolicy(**values)
    if not any(fnmatchcase(branch, p) or p == branch for p in found):
        raise BadSettingsFile(
            f"{where} has no policy for its integration branch {branch};"
            f' add a table [branch_policies."{branch}"]'
        )
    own = data.get("repository", {})
    scheme = data.get("branching", {})
    releases = [
        *([own["release_branch"]] if isinstance(own.get("release_branch"), str) else []),
        *list(scheme.get("release_branches", [])),
    ]
    for release in releases:
        if not any(p == release or fnmatchcase(release, p) for p in found):
            raise BadSettingsFile(
                f"{where} has no policy for its release branch {release};"
                f' add a table [branch_policies."{release}"]'
            )
    others = [
        p
        for p in found
        if not fnmatchcase(branch, p) and not any(p == r or fnmatchcase(r, p) for r in releases)
    ]
    if not others:
        raise BadSettingsFile(
            f"{where} has no policy for its feature branches;"
            ' add a table such as [branch_policies."feature/*"]'
        )
    return found


def _inline(entry: dict[str, Any]) -> dict[str, Any]:
    """Return an entry's repository lines, the lines beyond its project and branch."""
    return {k: v for k, v in entry.items() if k not in ("project", "integration_branch")}


def joined(
    app: dict[str, Any],
    local: dict[str, Any],
    files: dict[str, dict[str, Any] | None],
    focus: str | None = None,
) -> dict[str, Any]:
    """Return the single-file tables the app's file, the local file, and repository files make.

    Outcomes: each listed repository's table under code.repositories, with its integration
    branch from the list, its lines from its file or else the list's inline lines, and its
    clone from the local file; the focus repository's project, svd, requirements, and branch
    pattern; the local file's manual and certificate; a default where the app names none.
    """
    entries = app["repositories"]
    data = {k: dict(v) if isinstance(v, dict) else v for k, v in app.items()}
    data.pop("format", None)
    data.pop("settings", None)
    data.pop("repositories", None)
    projects = data.pop("projects", {})
    code = data.setdefault("code", {})
    clones = local.get("clones", {})
    tables: dict[str, dict[str, Any]] = {}
    for name, entry in entries.items():
        table: dict[str, Any] = {"integration_branch": entry["integration_branch"]}
        own = files.get(name)
        if own is None:
            for key, value in _inline(entry).items():
                table[key] = value
        else:
            for key, value in own.get("repository", {}).items():
                table[key] = value
            for key in ("release_branches", "protected_branches"):
                if key in own.get("branching", {}):
                    table[key] = own["branching"][key]
            if "runs" in own.get("atc", {}):
                table["atc"] = own["atc"]["runs"]
        if name in clones:
            table["clone"] = clones[name]
        tables[name] = table
    code["repositories"] = tables
    names = list(entries)
    if len(names) > 1 and "default" not in code:
        code["default"] = names[0]
    chosen_name = next(
        (n for n in names if focus and folded(n) == folded(focus)),
        next((n for n in names if folded(n) == folded(code.get("default", names[0]))), names[0]),
    )
    project = entries[chosen_name]["project"]
    data.setdefault("work_tracking", {})["project"] = project
    for section, held in projects.get(project, {}).items():
        target = data.setdefault(section, {})
        for line, value in held.items():
            target[line] = value
    own = files.get(chosen_name)
    if own is not None:
        svd = {**data.get("svd", {}), **own.get("svd", {})}
        if svd:
            data["svd"] = svd
        if "requirements" in own.get("atc", {}):
            data.setdefault("atc", {})["requirements"] = own["atc"]["requirements"]
        pattern = own.get("branching", {}).get("work_item_in_branch")
        if pattern is not None:
            data["branching"] = {"work_item_in_branch": pattern}
    if "manual" in local:
        data["manual"] = local["manual"]
    certificate = local.get("warehouse", {}).get("certificate")
    if certificate is not None:
        data.setdefault("warehouse", {})["certificate"] = certificate
    return data


def _flat(prefix: str, lines: Any) -> list[tuple[str, Any]]:
    """Return a table's lines as dotted names with their values, tables within it opened."""
    if not isinstance(lines, dict):
        return [(prefix, lines)]
    found: list[tuple[str, Any]] = []
    for key, value in lines.items():
        found += _flat(f"{prefix}.{key}" if prefix else str(key), value)
    return found


def _shown_value(value: Any) -> str:
    """Return a value as a person reads it in a TOML file."""
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    return json.dumps(value, ensure_ascii=False)


def shown_lines(
    app: dict[str, Any], local: dict[str, Any], own: dict[str, Any] | None, name: str
) -> tuple[ShownLine, ...]:
    """Return the lines a repository's commands read, each with the file it came from.

    Outcomes: the app's lines, less a default SVD line the repository's file replaces; the
    repository's entry, its project and branch alone where it has a file; the file's lines
    but its policies; the local file's clone of the repository, manual, and certificate.
    """
    own_lines = _flat("", {k: v for k, v in (own or {}).items() if k != "branch_policies"})
    replaced = {line for line, _ in own_lines if line.startswith("svd.")}
    entry = app["repositories"][name]
    shared = {
        k: dict(v) if isinstance(v, dict) else v
        for k, v in app.items()
        if k not in ("repositories", "settings", "projects")
    }
    for section, held in app.get("projects", {}).get(str(entry["project"]).strip(), {}).items():
        shared.setdefault(section, {}).update(held)
    rows = [
        ShownLine(line, _shown_value(value), SETTINGS_FILE)
        for line, value in _flat("", shared)
        if line not in replaced
    ]
    kept = entry if own is None else {k: entry[k] for k in ("project", "integration_branch")}
    rows += [
        ShownLine(line, _shown_value(value), SETTINGS_FILE)
        for line, value in _flat(f"repositories.{name}", kept)
    ]
    rows += [ShownLine(line, _shown_value(value), REPOSITORY_FILE) for line, value in own_lines]
    near = {
        k: v
        for k, v in {
            "clones": {name: local["clones"][name]} if name in local.get("clones", {}) else {},
            "manual": local.get("manual", {}),
            "warehouse": local.get("warehouse", {}),
        }.items()
        if v
    }
    rows += [ShownLine(line, _shown_value(value), LOCAL_FILE) for line, value in _flat("", near)]
    return tuple(rows)


def from_clone(
    local: dict[str, Any], name: str, branch: str, error: Exception
) -> tuple[str, str | None]:
    """Return a repository's clone and its file on `origin/<branch>`, read without the server.

    Outcomes: the clone's folder and the file's text, or None where the branch has no file;
    BadSettingsFile where the local file lists no clone of the repository, or the clone has no
    `origin/<branch>`.
    """
    clones = {folded(k): str(v) for k, v in local.get("clones", {}).items()}
    clone = clones.get(folded(name))
    if not clone:
        raise BadSettingsFile(
            f"{REPOSITORY_FILE} of {name} not read: {error}. List the repository's clone under"
            f" clones in {LOCAL_FILE} to read the file from the clone when the server is not"
            " reached"
        )
    remote = f"origin/{branch}"
    known = subprocess.run(
        ["git", "-C", clone, "rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}"],
        capture_output=True,
        text=True,
    )
    if known.returncode != 0:
        raise BadSettingsFile(
            f"{REPOSITORY_FILE} of {name} not read: {error}. The clone at {clone} has no"
            f" {remote}; fetch it while the server is reached"
        )
    shown = subprocess.run(
        ["git", "-C", clone, "show", f"{remote}:{REPOSITORY_FILE}"],
        capture_output=True,
        encoding="utf-8",
    )
    return clone, shown.stdout if shown.returncode == 0 else None


def load_joined(
    folder: Path, read: Reader, repository: str | None = None, notes: list[str] | None = None
) -> Settings:
    """Read the app's file, the local file, and each repository's file into joined Settings.

    Where the reader raises ServerUnreached, a repository's file is read from its clone, as
    `origin/<integration-branch>` stood at the clone's last fetch, and a note naming the clone
    is added to notes.

    Outcomes: the joined settings with layout joined, their branch policies, and each line's
    file; BadSettingsFile for a line in the wrong file, a read that failed, a server not
    reached with no clone listed or a clone without the branch, or inline lines the app
    refuses; SettingMissing for a file with no settings repository.
    """
    path = workspace_module.settings_file(folder)
    if not path.is_file():
        raise NoSettingsFile(f"No settings file: {path}")
    app = _formatted(_toml(path.read_bytes().decode("utf-8-sig"), path), str(path), "settings")
    if not isinstance(app.get("repositories"), dict):
        raise BadSettingsFile(f"{path} lists no repositories, so it is not the app's file")
    _app_layout(app)
    entries = _entries(app)
    settings_repository, settings_branch_line, refuse = _settings_section(app)
    settings_branch = branch_of_settings(app, settings_repository, settings_branch_line)
    local = _read_local(folder)
    files: dict[str, dict[str, Any] | None] = {}
    policies: dict[str, dict[str, BranchPolicy]] = {}
    for name, entry in entries.items():
        branch = entry["integration_branch"].strip()
        try:
            text = read(entry["project"].strip(), name, branch)
        except ServerUnreached as error:
            clone, text = from_clone(local, name, branch, error)
            if notes is not None:
                notes.append(
                    f"Settings: the server is not reached ({error}); {REPOSITORY_FILE} of {name}"
                    f" is read from the clone at {clone}, as of its last fetch"
                )
        except Exception as error:
            raise BadSettingsFile(f"{REPOSITORY_FILE} of {name} not read: {error}") from error
        if text is None:
            if refuse and _inline(entry):
                raise BadSettingsFile(
                    f"Repository {name} has no {REPOSITORY_FILE}, and the app refuses its lines"
                    f" in {SETTINGS_FILE}; bring its {REPOSITORY_FILE} to {branch}"
                )
            files[name] = None
            continue
        own = _formatted(
            _toml(text, Path(f"{name}/{REPOSITORY_FILE}")),
            f"{REPOSITORY_FILE} of {name}",
            "repository",
        )
        _repository_placement(name, own)
        policies[name] = _branch_policies(name, own, branch)
        files[name] = own
    made = parse_data(joined(app, local, files, repository), path)
    return replace(
        made,
        layout="joined",
        settings_repository=settings_repository,
        settings_branch=settings_branch,
        comment_limit=_comment_limit(app),
        refuse_full_copy=refuse,
        branch_policies=policies,
        shown={n: shown_lines(app, local, files[n], n) for n in entries},
        repository_projects={n: e["project"].strip() for n, e in entries.items()},
        settings_project=_settings_project(app, entries),
    ).as_code(repository)


def layout_warning(found: Settings, environment: Mapping[str, str]) -> str | None:
    """Return the warning a build on a single settings file shows, or None.

    Outcomes: the warning where TF_BUILD is True and the layout is single; None outside a
    build and for the joined layout.
    """
    if environment.get("TF_BUILD", "").lower() != "true" or found.layout != "single":
        return None
    return (
        "Settings: this build reads a full copy of the settings file."
        " Split it by hand: see Settings Split on Workspaces."
    )


def app_server(folder: Path) -> tuple[str, str] | None:
    """Return the app's file's collection and token variable, or None for no app's file.

    Outcomes: None with no settings file or a single settings file; SettingMissing for an
    app's file that names no collection.
    """
    path = workspace_module.settings_file(folder)
    if not path.is_file():
        return None
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    if not is_app_file(text):
        return None
    tracking = _formatted(_toml(text, path), str(path), "settings").get("work_tracking", {})
    collection = tracking.get("collection") if isinstance(tracking, dict) else None
    if not isinstance(collection, str) or not collection.strip():
        raise SettingMissing("Settings file names no work_tracking.collection")
    token = tracking.get("token_variable") or "CM_TOKEN"
    return collection.strip(), str(token)


def output_line(data: dict[str, Any]) -> str:
    """Return a settings file's output folder line, or "" where it names none."""
    lines = data.get("output", {})
    found = lines.get("folder", "") if isinstance(lines, dict) else ""
    return found.strip() if isinstance(found, str) else ""


def read_app(folder: Path) -> dict[str, Any]:
    """Return the app's file's tables, checked for lines in the wrong file and for its list.

    Outcomes: the tables; SettingMissing for a folder whose settings file is not the app's;
    BadSettingsFile for a line that belongs in another file or an entry that cannot be used.
    """
    path = workspace_module.settings_file(folder)
    if not path.is_file():
        raise NoSettingsFile(f"No settings file: {path}")
    app = _formatted(_toml(path.read_bytes().decode("utf-8-sig"), path), str(path), "settings")
    if not isinstance(app.get("repositories"), dict):
        raise SettingMissing(
            f"{path} is not the app's settings file; it lists no repositories section"
        )
    _app_layout(app)
    _entries(app)
    _settings_section(app)
    return app


def _comment_limit(app: dict[str, Any]) -> int:
    """Return the most comments one run posts, from the settings section, 20 where left out."""
    found = app.get("settings", {}).get("comment_limit", 20)
    if isinstance(found, bool) or not isinstance(found, int) or found < 1:
        raise BadSettingsFile(
            "Settings file settings.comment_limit has to be a whole number, 1 or more"
        )
    return found


@dataclass(frozen=True)
class WorkspaceChoice:
    """The workspace a command reads, where the choice came from, and why it is refused."""

    folder: Path
    source: str
    other: Path | None = None
    refusal: str = ""


GIT_ADDRESS = re.compile(r"/([^/]+)/_git/([^/?#]+)")


def nearest_workspace(folder: Path) -> Path | None:
    """Return the nearest folder at or above the folder with a settings file, or None."""
    for candidate in (folder, *folder.parents):
        if workspace_module.settings_file(candidate).is_file():
            return candidate
    return None


def clone_match(origin: str, listed: Mapping[tuple[str, str], str]) -> str | None:
    """Return the listed repository a clone's origin address is, or None.

    Outcomes: the part after the collection, the project and the repository, in small letters,
    matched against the settings' repositories; None where the address has no such part.
    """
    found = GIT_ADDRESS.search(origin)
    if not found:
        return None
    wanted = (unquote(found.group(1)).casefold(), unquote(found.group(2)).casefold())
    return next((name for key, name in listed.items() if key == wanted), None)


def _git_folder(folder: Path) -> Path | None:
    """Return the git folder of the clone the folder is in, as git finds it, or None."""
    for here in (folder, *folder.parents):
        marker = here / ".git"
        if marker.is_dir():
            return marker
        if marker.is_file():
            named = marker.read_text(encoding="utf-8").strip()
            if not named.startswith("gitdir:"):
                return None
            return here / named.removeprefix("gitdir:").strip()
    return None


def origin_of(folder: Path) -> str:
    """Return the url of the origin remote of the clone the folder is in, or nothing.

    Reads the clone's config file, where a worktree's .git file and its commondir lead. Outcomes:
    a folder in no clone, a clone with no origin, or a file that cannot be read gives nothing.
    """
    try:
        found = _git_folder(folder.absolute())
        if found is None:
            return ""
        common = found / "commondir"
        if common.is_file():
            found = found / common.read_text(encoding="utf-8").strip()
        config = configparser.ConfigParser(strict=False, interpolation=None)
        config.read_string((found / "config").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, configparser.Error):
        return ""
    return config.get('remote "origin"', "url", fallback="")


def listed_repositories(folder: Path) -> dict[tuple[str, str], str]:
    """Return the repositories the folder's settings file lists, by project and name folded."""
    try:
        found = load(folder)
    except (NoSettingsFile, SettingMissing, BadSettingsFile, OSError):
        return {}
    return {
        ((found.project_of(name) or "").casefold(), name.casefold()): name
        for name, _ in found.repositories()
    }


def workspace_choice(
    option: str | None,
    environment: Mapping[str, str],
    current: Path,
    origin: Callable[[Path], str] = origin_of,
    listed: Callable[[Path], Mapping[tuple[str, str], str]] = listed_repositories,
) -> WorkspaceChoice:
    """Return the workspace a command reads: the option, else CM_WORKSPACE, else the current folder.

    Outcomes: outside a build, CM_WORKSPACE naming another workspace than the one the current
    folder is in is refused, naming both; a workspace that is a clone of a repository its own
    settings list is refused. In a build, where TF_BUILD is True, neither is refused.
    """
    in_build = environment.get("TF_BUILD", "").lower() == "true"
    variable = environment.get("CM_WORKSPACE")
    if option:
        choice = WorkspaceChoice(Path(option).absolute(), "option")
    elif variable:
        chosen = Path(variable).absolute()
        here = nearest_workspace(current.absolute())
        if not in_build and here is not None and _key(here) != _key(chosen):
            refusal = (
                f"CM_WORKSPACE names {chosen}, and this folder is in the workspace {here}. Run"
                f" with --workspace {chosen} or --workspace {here}, or clear CM_WORKSPACE"
            )
            return WorkspaceChoice(chosen, "variable", here, refusal)
        choice = WorkspaceChoice(chosen, "variable")
    else:
        choice = WorkspaceChoice(current.absolute(), "folder")
    if in_build:
        return choice
    repository = clone_match(origin(choice.folder), listed(choice.folder))
    if repository is None:
        return choice
    refusal = (
        f"{choice.folder} is a clone of {repository}, which its settings list as a product"
        " repository"
    )
    return replace(choice, refusal=refusal)


def _key(folder: Path) -> str:
    return os.path.normcase(str(folder.resolve()))
