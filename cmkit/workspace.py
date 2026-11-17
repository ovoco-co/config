"""cm-kit's workspace layout and file formats: the one place its workspace paths are joined."""

from pathlib import Path

from kitcore.formats import Formats
from kitcore.workspace import Layout, Workspace

from cmkit import __version__

STORE_FILE = "record.db"
SETTINGS_FILE = "settings.toml"
LOCAL_FILE = "cm-local.toml"
LOCK_FILE = "cm.lock"
WORKSPACE_FILE = "workspace.toml"
ENVS = "envs"
LAYOUT = Layout(
    files={
        "store": STORE_FILE,
        "settings": SETTINGS_FILE,
        "local": LOCAL_FILE,
        "lock": LOCK_FILE,
        "workspace": WORKSPACE_FILE,
    }
)
FORMATS = Formats(
    "cm-kit",
    __version__,
    {"settings": 2, "local": 1, "repository": 1, "manifest": 1, "workspace": 1},
)


def of(folder: Path, output: Path | None = None) -> Workspace:
    """Return a workspace folder read through cm-kit's layout."""
    return Workspace(LAYOUT, folder, output)


def store(folder: Path) -> Path:
    """Return the record store's path in a workspace folder."""
    return of(folder).path("store")


def settings_file(folder: Path) -> Path:
    """Return the settings file's path in a workspace folder."""
    return of(folder).path("settings")


def local_file(folder: Path) -> Path:
    """Return the local file's path in a workspace folder."""
    return of(folder).path("local")


def output(folder: Path, configured: str = "") -> Path:
    """Return the output folder: the configured one, relative to the workspace, else `output`."""
    return folder / configured if configured else of(folder).output


def lock_file(folder: Path) -> Path:
    """Return the workspace lock's file in a workspace folder."""
    return of(folder).path("lock")


def backups(folder: Path) -> Path:
    """Return the folder a workspace's backups are made in."""
    return of(folder).backups


def workspace_file(folder: Path) -> Path:
    """Return the path of the workspace's pin, the file that names the kit version it runs."""
    return of(folder).path("workspace")


def envs(folder: Path) -> Path:
    """Return the folder of the workspace's environments, one for each kit version."""
    return folder / ENVS
