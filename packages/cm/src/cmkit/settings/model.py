"""The settings' data: the errors, Settings and its parts, and the name helpers."""

import re
import string
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any
from urllib.parse import urlsplit

from kitcore.sqlserver import Place

from cmkit import layout
from cmkit.errors import Failure
from cmkit.settings import lines

SETTINGS_FILE = layout.SETTINGS_FILE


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
    "collection",
    "token_variable",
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
    # the repository's own collection and token, where it isn't in the app's (Phase 7.5)
    collection: str = ""
    token_variable: str = ""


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
    # how the kit signs in: "pat", "entra" or "pipeline" (Phase 8.4)
    auth: str = "pat"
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
    database_server: str = ""
    database_port: int = 1433
    database_authentication: str = "sql"
    database_user: str = ""
    database_password_variable: str = "CM_DATABASE_PASSWORD"
    cm_database: str = ""
    warehouse_database: str = ""
    warehouse_schema: str = "wh"
    warehouse_rebuildable: bool = False
    warehouse_rebuild_user: str = ""
    warehouse_rebuild_password_variable: str = "CM_WAREHOUSE_REBUILD_PASSWORD"
    database_certificate: str = ""
    document_contract: str = ""
    policies: Policies | None = None
    code_clone: str = ""
    tracked_files: TrackedFiles | None = None
    designs: dict[str, DesignDatabase] = field(default_factory=dict)
    repository_lines: dict[str, RepositoryLines] = field(default_factory=dict)
    branching: BranchingLines = field(default_factory=BranchingLines)
    code_tables: bool = False
    layout: str = "joined"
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

    def server_of(self, repository: str | None = None) -> tuple[str, str]:
        """Return the collection and token variable of a repository's server calls.

        Outcomes: the repository's own, where its entry names them, else the app's work
        tracking section's; SettingMissing where neither names a collection. With no
        repository, the app's.
        """
        held = self.repository_lines.get(repository or "") if repository else None
        if held is None and repository:
            held = next(
                (
                    lines
                    for name, lines in self.repository_lines.items()
                    if folded(name) == folded(repository)
                ),
                None,
            )
        collection = (held.collection if held else "") or self.collection or ""
        if not collection:
            raise SettingMissing("Settings file names no work_tracking.collection")
        return collection, (held.token_variable if held else "") or self.token_variable

    def server_of_project(self, project: str | None = None) -> tuple[str, str]:
        """Return the collection and token variable of a project: its repositories' server.

        Outcomes: the server of the project's first repository, the app's for a project with
        none listed or no project; SettingMissing where nothing names a collection.
        """
        named = self.repositories_in(project) if project else []
        return self.server_of(named[0] if named else None)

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
        """Return the warehouse's SQL Server and sign-in: the CM database's, which it's on."""
        return self.cm_database_place

    @property
    def cm_database_place(self) -> Place:
        """Return the CM database's SQL Server and sign-in, which the database section states."""
        return Place(
            self.database_server,
            self.database_port,
            self.database_authentication,
            self.database_user,
            self.database_password_variable,
            self.database_certificate,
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

    def require_cm_database(self) -> str:
        """Return the CM database's name, or raise SettingMissing naming the first absent line."""
        if not self.database_server:
            raise SettingMissing("Settings file names no database.server")
        if not self.cm_database:
            raise SettingMissing("Settings file names no database.cm_database or cmdb.database")
        if self.database_authentication == "sql" and not self.database_user:
            raise SettingMissing("Settings file names no database.user")
        return self.cm_database

    def require_warehouse(self) -> None:
        """Raise SettingMissing naming the first absent line the warehouse commands need."""
        if not self.database_server:
            raise SettingMissing("Settings file names no database.server")
        if not self.cm_database:
            raise SettingMissing("Settings file names no database.cm_database or cmdb.database")
        if self.database_authentication == "sql" and not self.database_user:
            raise SettingMissing("Settings file names no database.user")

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


# The sections and lines of the app's file, from the one table of every line (Phase 7.1).
KNOWN: dict[str, tuple[str, ...] | None] = lines.known()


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


def under_workspace(text: str) -> bool:
    """Return whether a folder's path stays under the workspace folder on every system.

    Outcomes: False for a drive, a root, or a step up, on Windows or elsewhere: `/x` and `D:x`
    land outside the workspace on Windows though Windows calls neither absolute.
    """
    windows = PureWindowsPath(text)
    return not (
        windows.drive or windows.root or PurePosixPath(text).is_absolute() or ".." in windows.parts
    )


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


def unstarted(folder: Path) -> Settings:
    """Return the settings of a folder with no settings file: the folder alone."""
    return Settings(
        folder=folder,
        name="",
        network="",
        collection=None,
        project=None,
        token_variable="",
        approved_state="",
        output_folder=layout.output(folder),
    )


REPOSITORY_FILE = "cm-repository.toml"


LOCAL_FILE = layout.LOCAL_FILE
