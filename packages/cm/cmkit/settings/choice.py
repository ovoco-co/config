"""Which workspace a command reads: the option, the variable, or the folder."""

import configparser
import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from urllib.parse import unquote

from cmkit import layout
from cmkit.settings.model import BadSettingsFile, NoSettingsFile, SettingMissing
from cmkit.settings.parse import load
from cmkit.settings.split import read_app


def workspace_folder(option: str | None) -> Path:
    """Return the workspace folder from the option, else CM_WORKSPACE, else the current folder."""
    return Path(option or os.environ.get("CM_WORKSPACE") or Path.cwd()).absolute()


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
        if layout.settings_file(candidate).is_file():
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
    """Return the repositories the folder's settings file lists, by project and name folded.

    Outcomes: the one-file layout's repositories; the split layout's, from the app's file's
    repositories section; none for a folder with no settings file or one the kit cannot read.
    """
    try:
        found = load(folder)
    except (SettingMissing, BadSettingsFile):
        try:
            entries = read_app(folder).get("repositories", {})
        except (NoSettingsFile, SettingMissing, BadSettingsFile, OSError):
            return {}
        return {
            (str(entry.get("project", "")).strip().casefold(), str(name).casefold()): str(name)
            for name, entry in entries.items()
            if isinstance(entry, dict)
        }
    except (NoSettingsFile, OSError):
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
