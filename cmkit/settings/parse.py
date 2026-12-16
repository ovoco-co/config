"""Reading one settings file into Settings: the file, its format, and each section."""

import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from kitcore.sqlserver import NO_CERTIFICATE, Place

from cmkit import extensions as packages
from cmkit import layout
from cmkit.settings.files import _toml
from cmkit.settings.model import (
    DESIGN_LINES,
    KNOWN,
    MERGE_LINES,
    PLACEHOLDER,
    POLICY_FLAGS,
    REPOSITORY_FILE,
    REPOSITORY_LINES,
    SETTINGS_FILE,
    UNSAFE,
    BadSettingsFile,
    BranchingLines,
    DesignDatabase,
    NoSettingsFile,
    Policies,
    RepositoryLines,
    RequiredReviewer,
    SettingMissing,
    Settings,
    ShownLine,
    TrackedFiles,
    _required,
    _web,
    folded,
    under_workspace,
    unique,
)
from cmkit.settings.placement import _cmdb_database, _formatted, is_app_file
from cmkit.settings.show import _flat, _shown_value


def load(folder: Path) -> Settings:
    """Read settings.toml into Settings; raises NoSettingsFile, BadSettingsFile, SettingMissing."""
    path = layout.settings_file(folder)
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
    atc = table("atc")
    branching = table("branching")
    warehouse = table("warehouse")
    document = table("document")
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
    if out and not under_workspace(out):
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
        output_folder=layout.output(folder, out),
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
    if not given or given.strip() == NO_CERTIFICATE:
        return given.strip()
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
