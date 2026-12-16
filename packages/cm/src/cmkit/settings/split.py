"""The split layout: the app's file, each repository's file, the local file, joined."""

import subprocess
from collections.abc import Callable
from dataclasses import replace
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from cmkit import extensions as packages
from cmkit import layout
from cmkit.settings import lines as settings_lines
from cmkit.settings.files import _toml
from cmkit.settings.model import (
    LOCAL_FILE,
    REPOSITORY_FILE,
    SETTINGS_FILE,
    BadSettingsFile,
    BranchPolicy,
    NoSettingsFile,
    ServerUnreached,
    SettingMissing,
    Settings,
    folded,
    under_workspace,
)
from cmkit.settings.parse import parse_data
from cmkit.settings.placement import _app_faults, _formatted, _layout_faults, is_app_file
from cmkit.settings.show import shown_lines

DRAFT = "<to be written by the team>"


POLICY_LINES = ("work", "changes", "owner", "takes_from", "sends_to", "retires")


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
    "collection",
    "token_variable",
)


SETTINGS_LINES = (
    "repository",
    "branch",
    "project",
    "refuse_full_copy",
    "known_differences",
    "comment_limit",
)


Reader = Callable[[str, str, str], str | None]


APP_ALONE = ("workspace", "settings", "repositories", "projects", "database", "warehouse", "output")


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
        if not isinstance(lines, dict):
            raise BadSettingsFile(f"projects.{project} is no table; give the project's lines")
        for section, held in lines.items():
            if not isinstance(held, dict):
                raise BadSettingsFile(f"projects.{project}.{section} has to be a section of lines")
        if project not in listed:
            raise BadSettingsFile(
                f"projects.{project} names a project no repository of the repositories section"
                " is in"
            )
        for section, held in lines.items():
            for line in held:
                if section in APP_ALONE or (section, line) in SERVER_LINES:
                    raise BadSettingsFile(
                        f"projects.{project}.{section}.{line} is the app's alone; a project"
                        " table takes the lines of the project's process and rules"
                    )
        _app_placement({k: v for k, v in lines.items() if k != "projects"})
    return tables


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


def settings_branch(app: dict[str, Any]) -> str:
    """Return the branch every command reads the settings repository's files from.

    Outcomes: the settings section's branch line; else the settings repository's integration
    branch where the app lists it; else main.
    """
    name, line, _ = _settings_section(app)
    return branch_of_settings(app, name, line)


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
        if section == "cmdb":
            continue
        for line in list(lines) if isinstance(lines, dict) else [""]:
            name = f"{section}.{line}" if line else section
            home = settings_lines.home_of(name, LOCAL_FILE)
            if home is not None:
                found.append(f"{name} belongs in {home}, not {LOCAL_FILE}")
            elif lines_of(name) is None:
                found.append(f"{LOCAL_FILE} has no line {name}")
    if found:
        raise BadSettingsFile("\n".join(found))


def _read_local(folder: Path) -> dict[str, Any]:
    """Return the local file's tables, checked for lines that belong elsewhere; {} with no file."""
    path = layout.local_file(folder)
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


def repository_placement(name: str, data: dict[str, Any]) -> list[tuple[str, str]]:
    """Return each line of a repository's file that is not one of its own, with its message.

    Outcomes: an app line names settings.toml as its file; a line no file has is named as such;
    a section that is no table is named; an empty list for a file of its own lines alone.
    """
    where = f"{REPOSITORY_FILE} of {name}"
    found: list[tuple[str, str]] = []
    for section, lines in data.items():
        if section in packages.SECTIONS and isinstance(lines, dict):
            known, check = packages.SECTIONS[section]
            unknown = [line for line in lines if line not in known]
            found += [(f"{section}.{u}", f"{where} has no line {section}.{u}") for u in unknown]
            if not unknown:
                found += [(section, f"{where}: {fault}") for fault in check(lines)]
            continue
        own = {line.section for line in settings_lines.LINES if REPOSITORY_FILE in line.files}
        if section in own and not isinstance(lines, dict):
            found.append((section, f"{where}: {section} has to be a section of lines"))
            continue
        for line in list(lines) if isinstance(lines, dict) else [""]:
            named = f"{section}.{line}"
            home = settings_lines.home_of(named, REPOSITORY_FILE)
            if home is not None:
                found.append((named, f"{named} belongs in {home}, not {where}"))
            elif lines_of(named) is None:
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
    pattern; the local file's certificate; a default where the app names none.
    """
    entries = app["repositories"]
    data = {k: dict(v) if isinstance(v, dict) else v for k, v in app.items()}
    data.pop("format", None)
    data.pop("settings", None)
    data.pop("repositories", None)
    projects = data.pop("projects", {})
    code = data.setdefault("code", {})
    # a clone is matched to its repository in any capitals, as from_clone matches it
    clones = {folded(str(k)): v for k, v in local.get("clones", {}).items()}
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
        # the server's lines are the app's entry's alone: a repository's file can't change them
        for key in ("collection", "token_variable"):
            if key in entry:
                table[key] = entry[key]
        if folded(name) in clones:
            table["clone"] = clones[folded(name)]
        tables[name] = table
    code["repositories"] = tables
    names = list(entries)
    if len(names) > 1 and "default" not in code:
        code["default"] = names[0]
    chosen_name = next(
        (n for n in names if focus and folded(n) == folded(focus)),
        next((n for n in names if folded(n) == folded(code.get("default", names[0]))), names[0]),
    )
    project = str(entries[chosen_name]["project"]).strip()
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
    certificate = local.get("database", {}).get("certificate")
    if certificate is not None:
        data.setdefault("database", {})["certificate"] = certificate
    return data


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
    path = layout.settings_file(folder)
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


def app_server(folder: Path) -> tuple[str, str] | None:
    """Return the app's file's collection and token variable, or None for no app's file.

    Outcomes: None with no settings file or a single settings file; SettingMissing for an
    app's file that names no collection.
    """
    path = layout.settings_file(folder)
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
    if not isinstance(token, str) or not token.strip():
        raise BadSettingsFile(
            "Settings file work_tracking.token_variable has to be a variable name"
        )
    return collection.strip(), token.strip()


def output_line(data: dict[str, Any]) -> str:
    """Return a settings file's output folder line, or "" where it names none."""
    lines = data.get("output", {})
    found = lines.get("folder", "") if isinstance(lines, dict) else ""
    found = found.strip() if isinstance(found, str) else ""
    if found and not under_workspace(found):
        raise BadSettingsFile(
            "Settings file output.folder has to be a folder under the workspace folder"
        )
    return found


def read_app(folder: Path) -> dict[str, Any]:
    """Return the app's file's tables, checked for lines in the wrong file and for its list.

    Outcomes: the tables; SettingMissing for a folder whose settings file is not the app's;
    BadSettingsFile for a line that belongs in another file or an entry that cannot be used.
    """
    path = layout.settings_file(folder)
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


def _no_file(project: str, name: str, branch: str) -> str | None:
    return None


def load_app(folder: Path) -> Settings:
    """Read the app's file and this computer's, as if no repository had a file of its own.

    For what the app's file alone says, such as start's check of a folder already started,
    with no server and no clone read.
    """
    return load_joined(folder, _no_file)


def parse_app(text: str, path: Path) -> Settings:
    """Read an app's file's text into Settings, as if no repository had a file of its own."""
    app = _formatted(_toml(text, path), str(path), "settings")
    if not isinstance(app.get("repositories"), dict):
        raise BadSettingsFile(f"{path} lists no repositories, so it is not the app's file")
    _app_layout(app)
    entries = _entries(app)
    return parse_data(joined(app, {}, dict.fromkeys(entries)), path)


def lines_of(name: str) -> "settings_lines.Line | None":
    """Return the table's line of a dotted name, or None for a line no file has."""
    return settings_lines.line_of(name)


def entry_server(app: dict[str, Any], default: tuple[str, str]) -> Callable[[str], tuple[str, str]]:
    """Return how to find a listed repository's collection and token variable in the app's file.

    Outcomes: the repository's entry's `collection` and `token_variable`, each the default's
    where the entry names none; the default for a repository the list doesn't have.
    """
    entries = {folded(str(n)): e for n, e in app.get("repositories", {}).items()}

    def server(name: str) -> tuple[str, str]:
        entry = entries.get(folded(name), {})
        return (
            str(entry.get("collection") or default[0]),
            str(entry.get("token_variable") or default[1]),
        )

    return server
