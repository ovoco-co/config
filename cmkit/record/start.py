"""Start a workspace folder: write the settings file and create the store."""

import json
import re
import sqlite3
import subprocess
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

from kitcore.messages import message_of

from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.store import store, types

OPTIONS = (
    "name",
    "network",
    "collection",
    "project",
    "token_variable",
    "repository",
    "integration_branch",
)
SECTION = {line: section for section, line in settings_module.START_LINES}
NETWORK = "local"
GIVEN = "given"
REMOTE = "the clone's remote"
DEFAULT_BRANCH = "the clone's default branch"
SERVER_PATH = re.compile(r"^(?P<collection>.*)/(?P<project>[^/]+)/_git/(?P<repository>[^/]+?)/?$")


class Refused(Failure):
    """Start cannot go on; the message names the value, the file, or the folder."""


@dataclass(frozen=True)
class Difference:
    """A start line the file states otherwise, or lacks."""

    line: str
    found: str | None
    given: str

    def __str__(self) -> str:
        """Return the line as start prints it."""
        has = "has no line" if self.found is None else f"has {self.found}"
        return (
            f"{SECTION.get(self.line, 'code')}.{self.line}: the file {has},"
            f" start was given {self.given}"
        )


@dataclass
class Planned:
    """What start makes and keeps in a folder, or how the file differs from the values."""

    folder: Path
    values: dict[str, str]
    dry_run: bool
    sources: dict[str, str] = field(default_factory=dict)
    repositories: list[tuple[str, str, str]] = field(default_factory=list)
    projects: dict[str, str] = field(default_factory=dict)
    made: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    differences: list[Difference] = field(default_factory=list)

    @property
    def already(self) -> bool:
        """Return whether the folder is started with these values and needs nothing."""
        return not self.made and not self.differences


def _option(line: str) -> str:
    return "--" + line.replace("_", "-")


def from_remote(remote: str) -> tuple[str, str, str]:
    """Return the collection, the project, and the repository an Azure DevOps Server address names.

    Outcomes: the three, with a sign-in name left out of the collection and escaped characters
    read; Refused for an address of another form.
    """
    parts = urlsplit(remote)
    found = SERVER_PATH.match(parts.path)
    if parts.scheme not in ("http", "https") or not parts.hostname or not found:
        raise Refused(f"{remote} is no Azure DevOps Server repository address")
    host = parts.hostname + (f":{parts.port}" if parts.port else "")
    collection = f"{parts.scheme}://{host}{found['collection']}"
    return collection, unquote(found["project"]), unquote(found["repository"])


def _git(clone: Path, *words: str) -> str | None:
    done = subprocess.run(
        ["git", "-C", str(clone), *words], capture_output=True, text=True, check=False
    )
    return done.stdout.strip() if done.returncode == 0 else None


def from_clone(clone: Path) -> dict[str, tuple[str, str]]:
    """Return the server values a clone's origin and default branch give, each with its source.

    Outcomes: the collection, the project, and the repository from the remote, and the
    integration branch where the clone records origin's default branch; Refused for a folder
    with no origin, or an origin that is no server address.
    """
    remote = _git(clone, "remote", "get-url", "origin")
    if not remote:
        raise Refused(f"{clone} is no clone with an origin")
    collection, project, repository = from_remote(remote)
    found = {
        "collection": (collection, REMOTE),
        "project": (project, REMOTE),
        "repository": (repository, REMOTE),
    }
    head = _git(clone, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if head and head.startswith("origin/"):
        found["integration_branch"] = (head.removeprefix("origin/"), DEFAULT_BRANCH)
    return found


def defaults(folder: Path) -> dict[str, tuple[str, str]]:
    """Return the name and network a new settings file takes where they are not given."""
    return {"name": (folder.name, "the folder's name"), "network": (NETWORK, "the default")}


def chosen_values(
    given: dict[str, str | None], *found: dict[str, tuple[str, str]]
) -> tuple[dict[str, str], dict[str, str]]:
    """Return the start values and each one's source: an option given, then each set found."""
    sources = {line: GIVEN for line, value in given.items() if value}
    picked = {line: str(value) for line, value in given.items() if value}
    for values_found in found:
        for line, (value, source) in values_found.items():
            if line not in picked:
                picked[line], sources[line] = value, source
    return picked, sources


def values(given: dict[str, str | None]) -> dict[str, str]:
    """Return the start values given, or raise Refused naming an option given without its pair.

    Outcomes: the values; Refused for a collection or project given alone, a repository or
    integration branch given alone, and a repository or token variable given without a
    collection.
    """
    chosen = {line: str(value) for line, value in given.items() if value}
    for first, second in (("collection", "project"), ("repository", "integration_branch")):
        if (first in chosen) != (second in chosen):
            raise Refused(f"Give {_option(first)} and {_option(second)} together")
    for line in ("repository", "token_variable"):
        if line in chosen and "collection" not in chosen:
            raise Refused(f"{_option(line)} needs --collection")
    return chosen


def clones(
    found: list[dict[str, tuple[str, str]]],
    paths: list[Path],
    branches: dict[str, str] | None = None,
) -> list[tuple[str, str, str]]:
    """Return each clone's repository, integration branch, and folder, the first clone's first.

    Outcomes: the repositories, each with the branch named for it where one is, else its
    clone's default branch; Refused for a second clone of a repository, or a clone with
    neither branch. A clone may be of a repository in another project than the first clone's.
    """
    named = {settings_module.folded(r): b for r, b in (branches or {}).items()}
    listed: list[tuple[str, str, str]] = []
    for values_found, path in zip(found, paths, strict=True):
        name = values_found["repository"][0]
        if any(settings_module.folded(name) == settings_module.folded(r) for r, _, _ in listed):
            raise Refused(f"{path} is a second clone of {name}; give each repository one clone")
        branch = (
            named.get(settings_module.folded(name))
            or values_found.get("integration_branch", ("", ""))[0]
        )
        if not branch:
            raise Refused(no_default(path, name))
        listed.append((name, branch, str(path.resolve())))
    return listed


def clone_projects(found: list[dict[str, tuple[str, str]]]) -> dict[str, str]:
    """Return the project of each clone's repository that is in another than the first clone's."""
    first = found[0]["project"][0] if found else ""
    return {
        values_found["repository"][0]: values_found["project"][0]
        for values_found in found
        if values_found["project"][0] != first
    }


def no_default(path: Path, repository: str) -> str:
    """Return the message for a clone that records no default branch, naming the option."""
    return f"{path} records no default branch; give --repository {repository}=<integration-branch>"


def differences(chosen: dict[str, str], found: settings_module.Settings) -> list[Difference]:
    """Return each start line given whose value the file, as the kit reads it, states otherwise.

    Outcomes: none where each matches; a difference with the file's value; a difference with no
    value where the file lacks the line. A line start was not given is not compared.
    """
    result = []
    for line in OPTIONS:
        if line not in chosen:
            continue
        have = getattr(found, line) or None
        if have != chosen[line]:
            lacking = line == "token_variable" and have == "CM_TOKEN"
            result.append(Difference(line, None if lacking else have, chosen[line]))
    return result


def _store_state(folder: Path) -> str:
    """Return absent, whole, or lacking for the folder's store; raise Refused where it cannot."""
    path = workspace_module.store(folder)
    if not path.exists():
        return "absent"
    try:
        with closing(store.connect(folder, timeout=0.2)) as db:
            present = {
                r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            }
            db.execute("BEGIN IMMEDIATE")
            db.rollback()
    except (store.NotAStore, store.StoreBusy) as error:
        raise Refused(str(error)) from error
    return "whole" if all(t.name in present for t in types.RECORD_TYPES) else "lacking"


def named(given: list[str]) -> list[tuple[str, str, str]]:
    """Return each repository given as <name>=<integration-branch>, with no clone.

    Outcomes: the repositories in the order given; Refused for a value with no name or no
    branch.
    """
    listed = []
    for value in given:
        name, _, branch = value.partition("=")
        if not name.strip() or not branch.strip():
            raise Refused(
                f"--repository {value}: give the repository as <name>=<integration-branch>"
            )
        listed.append((name.strip(), branch.strip(), ""))
    return listed


def _in_project(planned: Planned, repository: str) -> str:
    """Return the words that name a repository's project, for one in another than the first's."""
    project = planned.projects.get(repository)
    return f" in the project {project}," if project else ""


def once(repositories: list[tuple[str, str, str]]) -> None:
    """Refuse a repository given twice, its name matched as the settings file matches it."""
    for index, (name, _, _) in enumerate(repositories):
        if any(
            settings_module.folded(name) == settings_module.folded(r)
            for r, _, _ in repositories[:index]
        ):
            raise Refused(f"{name} is given twice; give each repository once")


def more_differences(
    repositories: list[tuple[str, str, str]], found: settings_module.Settings
) -> list[Difference]:
    """Return each repository after the first whose branch the file states otherwise, or lacks."""
    result = []
    for repository, branch, _ in repositories[1:]:
        have = found.branch_of(repository)
        if have != branch:
            result.append(Difference(f"repositories.{repository}.integration_branch", have, branch))
    return result


def plan(
    folder: Path,
    chosen: dict[str, str],
    dry_run: bool,
    sources: dict[str, str] | None = None,
    repositories: list[tuple[str, str, str]] | None = None,
    projects: dict[str, str] | None = None,
) -> Planned:
    """Check the values, the file, the store, and the folder, and return what start would make.

    Outcomes: the parts to make and keep; the differences with the file; Refused for a parent
    folder that does not exist, a value the Settings rules refuse, a file the kit cannot read,
    and a store that is a folder, no store, or in use.
    """
    if not folder.parent.is_dir():
        raise Refused(f"No folder {folder.parent}; make it first")
    if folder.exists() and not folder.is_dir():
        raise Refused(f"{folder} is a file, not a folder")
    path = workspace_module.settings_file(folder)
    errors = (settings_module.BadSettingsFile, settings_module.SettingMissing)
    found = None
    if path.exists():
        try:
            found = settings_module.load(folder)
        except errors as error:
            raise Refused(str(error)) from error
    # The values are checked as the file they would make; a started folder lends its own name
    # and network where start was given none.
    checked = dict(chosen)
    if found is not None:
        checked.setdefault("name", found.name)
        checked.setdefault("network", found.network)
    try:
        settings_module.parse(settings_module.start_text(checked, repositories, projects), path)
    except errors as error:
        raise Refused(str(error)) from error
    planned = Planned(
        folder,
        chosen,
        dry_run,
        dict(sources or {}),
        list(repositories or []),
        dict(projects or {}),
    )
    if not folder.exists():
        planned.made.append("folder")
    if found is not None:
        planned.differences = differences(chosen, found) + more_differences(
            planned.repositories, found
        )
        planned.kept.append(settings_module.SETTINGS_FILE)
    else:
        planned.made.append(settings_module.SETTINGS_FILE)
    state = _store_state(folder) if folder.is_dir() else "absent"
    if state == "whole":
        planned.kept.append(store.STORE_FILE)
    else:
        planned.made.append(store.STORE_FILE)
    return planned


def make(folder: Path, planned: Planned) -> store.Created | store.Existed | None:
    """Make the planned parts and return what creating the store did, or None where it was kept.

    Outcomes: the store's result; None where the store was kept; Refused, with the settings file
    it wrote removed, where creating the store fails.
    """
    folder.mkdir(exist_ok=True)
    wrote = None
    if settings_module.SETTINGS_FILE in planned.made:
        text_of = settings_module.start_text(planned.values, planned.repositories, planned.projects)
        wrote = settings_module.write_start(folder, text_of)
    if store.STORE_FILE not in planned.made:
        return None
    try:
        return store.create(folder)
    except (OSError, sqlite3.Error, store.NotAStore, store.StoreBusy) as error:
        if wrote is not None:
            wrote.unlink()
        raise Refused(f"Could not create {store.STORE_FILE}: {message_of(error)}") from error


def text(planned: Planned, created: store.Created | store.Existed | None, as_json: bool) -> str:
    """Return what start prints: each part made or kept and the next command, or the dry run."""
    if as_json:
        body = {
            "folder": str(planned.folder),
            "made": planned.made,
            "kept": planned.kept,
            "dry_run": planned.dry_run,
        }
        return json.dumps(body, indent=2)
    if planned.already:
        return f"{planned.folder} is already started; nothing changed"
    would = planned.dry_run
    lines = []
    count = len(types.RECORD_TYPES)
    for part in planned.made:
        if part == "folder":
            lines.append(f"{'Would make' if would else 'Made'} {planned.folder}")
        elif part == settings_module.SETTINGS_FILE:
            lines.append(f"{'Would write' if would else 'Wrote'} {part}")
            for line in OPTIONS:
                if line in planned.values:
                    source = planned.sources.get(line, GIVEN)
                    lines.append(f"  {line}: {planned.values[line]}, {source}")
            lines += [
                f"  repository: {name},{_in_project(planned, name)} integration_branch {branch},"
                f" {'from its clone' if clone else GIVEN}"
                for name, branch, clone in planned.repositories[1:]
            ]
        elif would:
            lines.append(f"Would create {part} with {count} record types")
        elif isinstance(created, store.Existed):
            lines.append(f"Added {created.added} record types to {part}")
        else:
            lines.append(f"Created {part} with {count} record types")
    if would:
        return "\n".join([*lines, "Dry run: nothing written"])
    lines += [f"{part} kept" for part in planned.kept]
    return "\n".join([*lines, *_next_steps(planned)])


def _next_steps(planned: Planned) -> list[str]:
    """Return what to do after start: put the token where the kit reads it, then load."""
    variable = planned.values.get("token_variable")
    if not variable:
        return ["Next: add the server to settings.toml, then run cm record load work-items"]
    return [
        f"Next: set {variable} to a personal access token, or store it in Credential Manager"
        f" as cm-kit/{variable}",
        "Then: cm record load work-items, cm record load code, cm record load tags",
    ]


def refusal(planned: Planned) -> str:
    """Return the message for a file that differs from the values given, a line per difference."""
    head = f"{settings_module.SETTINGS_FILE} differs from the values given; nothing changed"
    return "\n".join([head, *(str(d) for d in planned.differences)])
