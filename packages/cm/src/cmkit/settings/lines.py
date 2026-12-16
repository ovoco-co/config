"""Every line of every settings file, declared once: its type, default, files and meaning.

The table is the one place a line is known. `KNOWN`, the sections and lines the parser
accepts in the app's file, is worked out from it; the reference page and the JSON Schemas the
editor reads are written from it by `tools/settings_reference.py`, and the gate checks they
agree (Phase 7, step 7.1). A name with `<placeholder>` stands for a table of tables, such as
one table for each repository.

The files:
- `settings.toml`, the app's file: the team's rules for every repository;
- `cm-repository.toml`, a repository's file, in the repository's own settings folder;
- `cm-local.toml`, this computer's file: its clones, its wheels, and its certificates.

A line marked `JOINED` is made by the kit as it joins them, and is in no file.
"""

from dataclasses import dataclass

APP, REPOSITORY, LOCAL = "settings.toml", "cm-repository.toml", "cm-local.toml"
# A line the kit makes as it joins the files, from the repositories list and this computer's
# clones; the parser reads it, and no file holds it.
JOINED = "joined"

TEXT = "text"
INT = "integer"
BOOL = "true or false"
PATH = "path"
URL = "address"
PATTERN = "pattern"
TEXTS = "list of text"
PAIRS = "table of text"
LISTS = "table of lists of text"
TABLES = "list of tables"
FREE = "table"

# Sections of the app's file a project's table may not set, and the lines the server's alone.
APP_ALONE = (
    "workspace",
    "settings",
    "repositories",
    "projects",
    "database",
    "warehouse",
    "output",
)
SERVER_LINES = ("work_tracking.collection", "work_tracking.token_variable")
# Sections of the split layout's app file the parser reads apart from the rest.
SPLIT_SECTIONS = ("settings", "repositories", "projects")


@dataclass(frozen=True)
class Line:
    """One line of a settings file."""

    name: str
    type: str | tuple[str, ...]
    doc: str
    default: object = None
    files: tuple[str, ...] = (APP,)
    check: str = ""

    @property
    def section(self) -> str:
        """Return the section the line is in, such as `work_tracking`."""
        return self.name.split(".")[0]

    @property
    def key(self) -> str:
        """Return the line's name within its section; a table's name for its lines."""
        return self.name.split(".")[1]

    @property
    def project(self) -> bool:
        """Return whether a `[projects.<project>]` table may set the line for one project."""
        return (
            APP in self.files
            and self.section not in APP_ALONE
            and self.name not in SERVER_LINES
            and not self.name.startswith("designs.")
        )


def _field(name: str, doc: str, default: str = "") -> Line:
    return Line(f"work_tracking.{name}", TEXT, doc, default or None)


LINES: tuple[Line, ...] = (
    # workspace
    Line("workspace.name", TEXT, "The workspace's name, which its facts and reports carry"),
    Line("workspace.network", TEXT, "The network the workspace is on, such as low or high"),
    # work tracking
    Line("work_tracking.collection", URL, "The Azure DevOps collection the work items are in"),
    Line("work_tracking.project", TEXT, "The Azure DevOps project of the app", files=(JOINED,)),
    Line(
        "work_tracking.token_variable",
        TEXT,
        "The variable, or Credential Manager entry, that holds the personal access token",
        "CM_TOKEN",
    ),
    Line(
        "work_tracking.auth",
        ("pat", "entra", "pipeline"),
        "How the kit signs in to Azure DevOps: a personal access token, Entra ID through the"
        " Azure CLI, or the pipeline's own token",
        "pat",
    ),
    Line(
        "work_tracking.approved_state",
        TEXT,
        "The state a change is in once it's approved",
        "Approved",
    ),
    Line(
        "work_tracking.withdrawn_states",
        TEXTS,
        "The states that withdraw a change's approval",
        ["Removed"],
    ),
    Line(
        "work_tracking.approvers",
        TEXTS,
        "The people who may approve a change, by display name or account",
        files=(JOINED,),
    ),
    Line(
        "work_tracking.approver_group",
        TEXT,
        "The group whose members may approve a change",
        "Product Owners",
    ),
    _field("design_document_field", "The work item field that links a change's design document"),
    _field(
        "story_points_field",
        "The field of a work item's story points",
        "Microsoft.VSTS.Scheduling.StoryPoints",
    ),
    _field("severity_field", "The field of a defect's severity", "Microsoft.VSTS.Common.Severity"),
    Line("work_tracking.defect_types", TEXTS, "The work item types that are defects", ["Bug"]),
    Line("work_tracking.change_types", TEXTS, "The work item types that are changes"),
    _field(
        "planned_increment_field",
        "The field of the program increment a work item is planned for",
        "Custom.PlannedProgramIncrement",
    ),
    Line(
        "work_tracking.increments",
        PAIRS,
        "Each program increment with the iteration path it covers",
    ),
    _field("cause_field", "The field of a defect's cause", "Custom.Cause"),
    _field(
        "board_priority_field", "The field of a work item's board priority", "Custom.BoardPriority"
    ),
    _field(
        "found_in_release_field",
        "The field of the release a defect was found in",
        "Custom.FoundInRelease",
    ),
    _field(
        "proposed_fix_field",
        "The field of a defect's proposed fix",
        "Microsoft.VSTS.CMMI.ProposedFix",
    ),
    _field("workaround_field", "The field of a defect's workaround", "Custom.Workaround"),
    # code
    Line("code.repository", TEXT, "The repository, where the file lists one", files=(JOINED,)),
    Line(
        "code.integration_branch", TEXT, "The branch pull requests complete into", files=(JOINED,)
    ),
    Line(
        "code.release_branch",
        TEXT,
        "The branch a release is cut from, where it isn't the tag's",
        files=(JOINED,),
    ),
    Line(
        "code.repositories",
        PAIRS,
        "The other repositories, each with its integration branch",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.integration_branch",
        TEXT,
        "The branch the repository's pull requests complete into",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.release_branch",
        TEXT,
        "The repository's release branch",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.release_branches",
        TEXTS,
        "The repository's release branches, as names or patterns",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.protected_branches",
        TEXTS,
        "The repository's branches no one pushes to but through a pull request",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.clone",
        PATH,
        "Where the repository is cloned",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.build",
        TEXT,
        "The build that gates the repository",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.approvers",
        TEXTS,
        "The people who may approve the repository's changes",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.atc",
        BOOL,
        "Whether the repository's builds run ATC",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.area",
        TEXT,
        "The area path of the repository's work",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.release",
        TEXT,
        "The release the repository is part of",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.parent_branch",
        TEXT,
        "The branch the repository's integration branch was made from",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.collection",
        URL,
        "The repository's collection",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.token_variable",
        TEXT,
        "The variable of the token for the repository's collection",
        files=(JOINED,),
    ),
    Line(
        "code.repositories.<repository>.project",
        TEXT,
        "The project the repository is in",
        files=(JOINED,),
    ),
    Line("code.team_lead_group", TEXT, "The group of team leads", "Team Leads"),
    Line("code.project_lead_group", TEXT, "The group of project leads", "Project Leads"),
    Line(
        "code.tag_groups",
        TEXTS,
        "The groups whose members may make a release tag",
        ["Build Engineers", "Configuration Management"],
    ),
    Line("code.report_period_days", INT, "The days a report looks back over", 90),
    Line(
        "code.unit_test_evidence",
        TEXT,
        "The name of the unit test evidence a pull request carries",
        "unit test",
    ),
    Line("code.clone", PATH, "Where the repository is cloned on this computer", files=(JOINED,)),
    Line(
        "code.default",
        TEXT,
        "The default repository among the tables of code.repositories",
        files=(JOINED,),
    ),
    # intake
    Line("intake.export_type", TEXT, "The work item type the tracker's export holds"),
    Line("intake.number_field", TEXT, "The export's field of a change request's number"),
    Line("intake.reference_field", TEXT, "The export's field of a change request's reference"),
    Line(
        "intake.category_field", TEXT, "The export's field a change request's category is read from"
    ),
    Line("intake.feature_type", TEXT, "The work item type a change request becomes", "Feature"),
    Line("intake.fields", PAIRS, "Each export field with the work item field it fills"),
    Line("intake.categories", PAIRS, "Each change request type with the category it is"),
    # release
    Line(
        "release.blocking_categories", TEXTS, "The scan categories whose findings block a release"
    ),
    Line("release.blocking_levels", TEXTS, "The finding levels that block a release"),
    Line("release.types", PAIRS, "Each release type with what it means"),
    # service
    Line("service.request_type", TEXT, "The work item type of a service request"),
    Line("service.change_type", TEXT, "The work item type of a service change"),
    Line("service.service_field", TEXT, "The field of the service a request is for"),
    Line("service.change_field", TEXT, "The field that links a request to its change"),
    Line("service.board", TEXTS, "The board columns of the service desk"),
    # svd
    Line(
        "svd.sections_folder",
        PATH,
        "The folder of the version description's sections",
        files=(APP, REPOSITORY),
    ),
    Line(
        "svd.title",
        TEXT,
        "The version description's title",
        "Software Version Description",
        files=(APP, REPOSITORY),
    ),
    Line("svd.system", TEXT, "The system the version description is of", files=(APP, REPOSITORY)),
    Line("svd.markings", TEXT, "The markings on each page", files=(APP, REPOSITORY)),
    Line("svd.prepared_for", TEXT, "Who the version description is for", files=(APP, REPOSITORY)),
    Line("svd.prepared_by", TEXT, "Who prepares the version description", files=(APP, REPOSITORY)),
    Line("svd.distribution", TEXT, "The distribution statement", files=(APP, REPOSITORY)),
    Line(
        "svd.fields", TEXTS, "The work item fields the description lists", files=(APP, REPOSITORY)
    ),
    Line(
        "svd.tailored_out",
        TEXTS,
        "The sections tailored out of the description",
        files=(APP, REPOSITORY),
    ),
    # output
    Line(
        "output.folder",
        PATH,
        "The folder reports are written into",
        "output",
        check="under the workspace folder",
    ),
    # branching
    Line(
        "branching.release_branches",
        TEXTS,
        "The release branches, as names or patterns",
        files=(REPOSITORY,),
    ),
    Line(
        "branching.protected_branches",
        TEXTS,
        "The branches no one pushes to but through a pull request",
        files=(REPOSITORY,),
    ),
    Line(
        "branching.work_item_in_branch",
        PATTERN,
        "The pattern of a branch name, with the work item's number in its one pair of brackets",
        check="one group, around the number",
        files=(REPOSITORY, JOINED),
    ),
    # atc
    Line("atc.evidence_store", PATH, "The folder ATC stores each run's evidence in"),
    Line(
        "atc.requirements",
        PATH,
        "The folder of ATC's requirement files",
        files=(REPOSITORY, JOINED),
    ),
    Line("atc.requirement_field", TEXT, "The work item field that names a change's requirement"),
    Line("atc.sources_folders", TEXTS, "The folders ATC traces source files under"),
    Line("atc.specifications", LISTS, "Each specification with the paragraphs it has"),
    Line("atc.minimum_gates", INT, "The fewest gates an ATC run has to pass"),
    Line("atc.runs", BOOL, "Whether the repository's builds run ATC", files=(REPOSITORY,)),
    # database: the CM database's server and sign-in, and its name
    Line("database.server", TEXT, "The SQL Server of the CM database, and of the warehouse"),
    Line("database.port", INT, "The SQL Server's port", 1433),
    Line("database.authentication", ("sql", "windows"), "How to sign in to the SQL Server", "sql"),
    Line("database.user", TEXT, "The SQL login, for a sql sign-in"),
    Line(
        "database.password_variable",
        TEXT,
        "The variable that holds the SQL login's password",
        "CM_DATABASE_PASSWORD",
    ),
    Line("database.cm_database", TEXT, "The CM database: the CMDB, the records and the facts"),
    Line(
        "database.certificate",
        PATH,
        "The certificate of the authority that signed the server's; none accepts an"
        " unencrypted connection",
        files=(LOCAL, JOINED),
    ),
    # warehouse: its own database, where it isn't the CM database, and its schema
    Line("warehouse.database", TEXT, "The warehouse's database, where it isn't the CM database"),
    Line("warehouse.schema", TEXT, "The warehouse's schema", "wh"),
    Line(
        "warehouse.rebuildable",
        BOOL,
        "Whether the warehouse's tables may be dropped and made again",
        False,
    ),
    Line("warehouse.rebuild_user", TEXT, "The SQL login that may drop the warehouse's tables"),
    Line(
        "warehouse.rebuild_password_variable",
        TEXT,
        "The variable that holds the rebuild login's password",
        "CM_WAREHOUSE_REBUILD_PASSWORD",
    ),
    # document
    Line("document.contract", TEXT, "The contract the deliverables are under"),
    # tracked files
    Line(
        "tracked_files.folders",
        TEXTS,
        "The folders whose files are counted, from the repository's top",
    ),
    Line("tracked_files.generated", TEXTS, "The generated files left out of the counts"),
    Line("tracked_files.languages", LISTS, "Each language with its file extensions"),
    # policies
    Line("policies.build", TEXT, "The build a pull request has to pass"),
    Line("policies.minimum_approver_count", INT, "The fewest approvals a pull request needs", 1),
    Line("policies.creator_vote_counts", BOOL, "Whether the creator's own vote counts"),
    Line("policies.reset_on_source_push", BOOL, "Whether a push resets the votes"),
    Line("policies.block_last_pusher_vote", BOOL, "Whether the last pusher's vote is refused"),
    Line("policies.allow_squash", BOOL, "Whether a squash merge is allowed"),
    Line("policies.allow_no_fast_forward", BOOL, "Whether a merge commit is allowed"),
    Line("policies.allow_rebase", BOOL, "Whether a rebase and fast-forward is allowed"),
    Line("policies.allow_rebase_merge", BOOL, "Whether a rebase with a merge commit is allowed"),
    Line("policies.required_reviewers", TABLES, "The reviewers each pull request needs"),
    Line("policies.builds", PAIRS, "Each repository's build, where it isn't policies.build"),
    # designs: one table for each database whose design is compared
    Line("designs.<database>.server", TEXT, "The SQL Server of the design databases"),
    Line("designs.<database>.port", INT, "The SQL Server's port", 1433),
    Line("designs.<database>.authentication", ("sql", "windows"), "How to sign in", "sql"),
    Line("designs.<database>.user", TEXT, "The SQL login, for a sql sign-in"),
    Line(
        "designs.<database>.password_variable",
        TEXT,
        "The variable that holds the SQL login's password",
        "CM_DESIGN_PASSWORD",
    ),
    Line("designs.<database>.certificate", PATH, "The certificate of the server's authority"),
    Line("designs.<database>.designed", TEXT, "The database the design is kept in"),
    Line("designs.<database>.delivered", TEXT, "The database the release delivered"),
    Line("designs.<database>.folders", TEXTS, "The folders of the design's scripts"),
    # the split layout's app file
    Line("settings.repository", TEXT, "The repository that holds the settings"),
    Line("settings.branch", TEXT, "The settings repository's branch"),
    Line("settings.project", TEXT, "The settings repository's project"),
    Line(
        "settings.refuse_full_copy",
        BOOL,
        "Whether a repository's file may not copy the app's whole",
    ),
    Line("settings.known_differences", TEXTS, "The differences between files the team accepts"),
    Line("settings.comment_limit", INT, "The longest comment a settings file may carry"),
    Line("repositories.<repository>.project", TEXT, "The project the repository is in"),
    Line(
        "repositories.<repository>.integration_branch",
        TEXT,
        "The branch the repository's pull requests complete into",
    ),
    Line("repositories.<repository>.release_branch", TEXT, "The repository's release branch"),
    Line("repositories.<repository>.release_branches", TEXTS, "The repository's release branches"),
    Line(
        "repositories.<repository>.protected_branches",
        TEXTS,
        "The repository's protected branches",
    ),
    Line("repositories.<repository>.build", TEXT, "The build that gates the repository"),
    Line("repositories.<repository>.approvers", TEXTS, "Who may approve the repository's changes"),
    Line("repositories.<repository>.atc", BOOL, "Whether the repository's builds run ATC"),
    Line("repositories.<repository>.area", TEXT, "The area path of the repository's work"),
    Line("repositories.<repository>.release", TEXT, "The release the repository is part of"),
    Line("repositories.<repository>.parent_branch", TEXT, "The branch it was made from"),
    Line(
        "repositories.<repository>.collection",
        URL,
        "The repository's Azure DevOps collection, where it isn't work_tracking.collection",
    ),
    Line(
        "repositories.<repository>.token_variable",
        TEXT,
        "The variable of the token for the repository's collection",
    ),
    Line("projects.<project>", FREE, "The lines of the app's sections set for one project"),
    # a repository's file
    Line("repository.release_branch", TEXT, "The repository's release branch", files=(REPOSITORY,)),
    Line("repository.build", TEXT, "The build that gates the repository", files=(REPOSITORY,)),
    Line(
        "repository.approvers",
        TEXTS,
        "Who may approve the repository's changes",
        files=(REPOSITORY,),
    ),
    Line("repository.area", TEXT, "The area path of the repository's work", files=(REPOSITORY,)),
    Line("repository.release", TEXT, "The release the repository is part of", files=(REPOSITORY,)),
    Line("repository.parent_branch", TEXT, "The branch it was made from", files=(REPOSITORY,)),
    Line(
        "branch_policies.<branch>",
        FREE,
        "The policies of one of the repository's branches",
        files=(REPOSITORY,),
    ),
    # this computer's file
    Line(
        "clones.<repository>", PATH, "Where a repository is cloned on this computer", files=(LOCAL,)
    ),
    Line(
        "workspaces.<workspace>",
        PATH,
        "Another workspace's folder on this computer",
        files=(LOCAL,),
    ),
    Line("kit.wheels", PATH, "The folder of the kit's wheels on this computer", files=(LOCAL,)),
    Line("cmdb.<line>", FREE, "The CMDB module's lines on this computer", files=(LOCAL,)),
)


def known() -> dict[str, tuple[str, ...] | None]:
    """Return the sections and lines of the app's file the parser reads together.

    A section whose lines are tables of a placeholder, such as `designs`, takes any name, so
    it maps to None. The split layout's own sections are read apart, and are left out.
    """
    found: dict[str, list[str] | None] = {}
    for line in LINES:
        if not {APP, JOINED} & set(line.files) or line.section in SPLIT_SECTIONS:
            continue
        if line.key.startswith("<"):
            found[line.section] = None
            continue
        held = found.setdefault(line.section, [])
        if held is not None and line.key not in held:
            held.append(line.key)
    return {s: (tuple(k) if k is not None else None) for s, k in found.items()}


_TEXTS = (TEXT, PATH, URL, PATTERN)
_SAID = {
    INT: "a whole number",
    BOOL: "true or false",
    TEXTS: "a list in square brackets, each value in quotation marks",
    PAIRS: "a table of lines, each value in quotation marks",
    LISTS: "a table of lists in square brackets",
    TABLES: "a list of tables",
    FREE: "a section of lines",
}


def _fits(kind: str | tuple[str, ...], value: object) -> bool:
    """Return whether a value is of a line's type."""
    if isinstance(kind, tuple):
        return isinstance(value, str)
    if kind in _TEXTS:
        return isinstance(value, str)
    if kind == INT:
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == BOOL:
        return isinstance(value, bool)
    if kind == TEXTS:
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    if kind == PAIRS:
        return isinstance(value, dict) and all(
            isinstance(v, str) or isinstance(v, dict) for v in value.values()
        )
    if kind == LISTS:
        return isinstance(value, dict) and all(isinstance(v, list) for v in value.values())
    if kind == TABLES:
        return isinstance(value, list) and all(isinstance(v, dict) for v in value)
    return isinstance(value, dict)


def _said(kind: str | tuple[str, ...]) -> str:
    if isinstance(kind, tuple):
        return "one of " + ", ".join(kind)
    return _SAID.get(kind, "text in quotation marks")


def _line(name: str) -> "Line | None":
    """Return the line of a dotted name, a placeholder's line where the name fills one."""
    found = _BY_NAME.get(name)
    if found is not None:
        return found
    parts = name.split(".")
    for line in LINES:
        held = line.name.split(".")
        if len(held) == len(parts) and all(
            h == p or h.startswith("<") for h, p in zip(held, parts, strict=True)
        ):
            return line
    return None


def faults(
    data: dict[str, object], file: str | tuple[str, ...], skipped: tuple[str, ...] = ()
) -> list[str]:
    """Return every fault of a file's tables against the table: each section, line and type.

    Outcomes: an unknown section or line, a section that is no table, and a value of the wrong
    type, each named by its dotted key, in the file's order; none for a section in `skipped`,
    which another reader checks, nor for the `format` line.
    """
    found: list[str] = []
    files = (file,) if isinstance(file, str) else file
    sections = {line.section for line in LINES if set(files) & set(line.files)}
    for section, lines in data.items():
        if section == "format" or section in skipped:
            continue
        if section not in sections:
            found.append(f"Settings file has no section {section}")
            continue
        whole = _line(section)
        if whole is None and not isinstance(lines, dict):
            found.append(f"Settings file {section} has to be a section of lines")
            continue
        if not isinstance(lines, dict) or (whole is not None and whole.type == FREE):
            continue
        named = any(
            line.name.startswith(f"{section}.<") and line.name.count(".") == 2 for line in LINES
        )
        for key, value in lines.items():
            line = _line(f"{section}.{key}")
            if named and isinstance(value, dict):
                # a section of named tables, such as one table for each design database
                found += _table_faults(section, {key: value})
            elif line is None:
                found.append(f"Settings file has no line {section}.{key}")
            elif line.type == FREE:
                continue
            elif not _fits(line.type, value):
                found.append(f"Settings file {section}.{key} has to be {_said(line.type)}")
            elif isinstance(value, dict) and any(isinstance(v, dict) for v in value.values()):
                found += _table_faults(f"{section}.{key}", value)
    return found


def _table_faults(name: str, tables: dict[str, object]) -> list[str]:
    """Return the faults of a table of tables, such as one table for each repository."""
    found = []
    for member, lines in tables.items():
        if not isinstance(lines, dict):
            continue
        for key, value in lines.items():
            line = _line(f"{name}.{member}.{key}")
            if line is None:
                found.append(f"Settings file has no line {name}.{member}.{key}")
            elif line.type != FREE and not _fits(line.type, value):
                found.append(f"Settings file {name}.{member}.{key} has to be {_said(line.type)}")
    return found


_BY_NAME = {line.name: line for line in LINES}


def home_of(name: str, file: str) -> str | None:
    """Return where a line written in a file belongs, or None for a line of the file or none.

    Outcomes: None where the file is the line's own, or the table has no such line (the fault
    check names that); else the file it belongs in, or the part of the app's file a joined
    line comes from: a repository's entry, or this computer's clones.
    """
    line = _line(name)
    if line is None or file in line.files:
        return None
    if name == "code.clone" or name.startswith("code.repositories.") and name.endswith(".clone"):
        return f"the clones section of {LOCAL}"
    for home in (REPOSITORY, LOCAL, APP):
        if home in line.files:
            return home
    return f"the repositories section of {APP}, one table per repository"


def line_of(name: str) -> Line | None:
    """Return the table's line of a dotted name, a placeholder's where the name fills one."""
    return _line(name)
