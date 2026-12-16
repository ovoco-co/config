"""The CMDB module's settings: the cmdb section of cm-kit's settings file, in cm-kit's workspace.

The section is in `cm-local.toml` where the workspace has one, since the CM database is kept on the
lead's computer alone, and in `settings.toml` otherwise. The workspace's name and network are
cm-kit's own, from its `workspace` section.
The module keeps its model, its trial, and its output in a folder of its own in the workspace,
`cmdb`.
"""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from kitcore import credentials
from kitcore.sqlserver import NO_CERTIFICATE

from cmdbkit.arguments import SECTION, SECTION_LINES, check_section

FILE = "settings.toml"
LOCAL_FILE = "cm-local.toml"
# The module's own folder in cm-kit's workspace, which its model, trial, and output are in.
FOLDER = "cmdb"
MODEL = "model"


class Refused(Exception):
    """A command refuses its input. The message names what was refused and why."""


@dataclass(frozen=True)
class Settings:
    """What the cmdb section states, with the module's folder in cm-kit's workspace."""

    folder: Path
    name: str
    network: str
    server: str
    port: int
    database: str
    authentication: str
    user: str
    password_variable: str
    rebuildable: bool
    backup_folder: str
    rebuild_user: str
    rebuild_password_variable: str
    model_folder: Path
    data_folder: Path
    library_folder: str | None = None
    certificate: str = ""


def workspace_folder(option: str | None, environ: Mapping[str, str], current: Path) -> Path:
    """Return cm-kit's workspace: the option, then `CM_WORKSPACE`, then the current folder."""
    chosen = option or environ.get("CM_WORKSPACE")
    return Path(chosen) if chosen else current


def module_folder(workspace: Path) -> Path:
    """Return the module's own folder in cm-kit's workspace."""
    return workspace / FOLDER


def read(path: Path) -> dict[str, Any]:
    """Return a settings file's sections, or none where it is missing; refuse one not TOML."""
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise Refused(f"Settings file {path}: {error}") from error


def section_file(workspace: Path) -> Path:
    """Return the file the cmdb section belongs in.

    Outcomes: the local file, where the workspace has one, or where its settings file is the app's,
    which the settings repository shares; else the settings file.
    """
    local = workspace / LOCAL_FILE
    shared = read(workspace / FILE)
    return (
        local
        if local.is_file() or isinstance(shared.get("repositories"), dict)
        else workspace / FILE
    )


def section_of(workspace: Path) -> dict[str, Any] | None:
    """Return the cmdb section of the workspace's settings, or None where neither file has one.

    Refused where both files have one, since the CM database is named once.
    """
    local = read(workspace / LOCAL_FILE).get(SECTION)
    shared = read(workspace / FILE).get(SECTION)
    if local is not None and shared is not None:
        raise Refused(
            f"Both {LOCAL_FILE} and {FILE} have a {SECTION} section; keep the one in {LOCAL_FILE}"
        )
    found = local if local is not None else shared
    if found is not None and not isinstance(found, dict):
        raise Refused(f"Settings file {SECTION}: not a section of lines")
    return found


def started(workspace: Path) -> bool:
    """Return whether the workspace's settings have the cmdb section."""
    return section_of(workspace) is not None


def checked(lines: dict[str, Any]) -> dict[str, Any]:
    """Return the cmdb section's lines, refusing a line the module does not know or a bad value."""
    for line in lines:
        if line not in SECTION_LINES:
            raise Refused(f"Settings file {SECTION}.{line}: not a line the module knows")
    faults = check_section(lines)
    if faults:
        raise Refused(f"Settings file {faults[0]}")
    return lines


def connection_of(workspace: Path) -> dict[str, Any]:
    """Return the workspace's database section as the cmdb section's connection lines.

    The CMDB's tables are in the CM database, beside the kit's, so it signs in as the workspace
    does: the app's file's server, port, sign-in and database name, and the local file's
    certificate. A cmdb section line of the same name is the CMDB's own, and takes their place.
    Outcomes: the lines the files state; none where neither has a database section.
    """
    app = read(workspace / FILE).get("database")
    local = read(workspace / LOCAL_FILE).get("database")
    app = app if isinstance(app, dict) else {}
    local = local if isinstance(local, dict) else {}
    named = {
        "server": app.get("server"),
        "port": app.get("port"),
        "database": app.get("cm_database"),
        "authentication": app.get("authentication"),
        "user": app.get("user"),
        "password_variable": app.get("password_variable"),
        "certificate": local.get("certificate"),
    }
    return {line: value for line, value in named.items() if value is not None}


def load(workspace: Path) -> Settings:
    """Return the settings the cmdb section of cm-kit's workspace states."""
    found = section_of(workspace)
    if found is None:
        raise Refused(
            f"{workspace} has no {SECTION} section in {LOCAL_FILE} or {FILE};"
            " start it with cm cmdb start"
        )
    lines = {**connection_of(workspace), **checked(found)}
    if "server" not in lines or "database" not in lines:
        raise Refused(
            f"{workspace} names no CM database: run cm database settings, or give the {SECTION}"
            " section a server and a database line"
        )
    shared = read(workspace / FILE)
    own = shared.get("workspace")
    own = own if isinstance(own, dict) else {}
    folder = module_folder(workspace)
    model = Path(lines.get("model", MODEL))
    model = model if model.is_absolute() else folder / model
    if not model.is_dir():
        raise Refused(f"No model folder: {model}")
    stated = lines.get("data")
    data = model / "data" if stated is None else Path(stated)
    data = data if stated is None or data.is_absolute() else folder / data
    return Settings(
        folder=folder,
        name=str(own.get("name", workspace.name)),
        network=str(own.get("network", "local")),
        server=lines["server"],
        port=lines.get("port", 1433),
        database=lines["database"],
        authentication=lines.get("authentication", "sql"),
        user=lines.get("user", ""),
        password_variable=lines.get("password_variable", "CMDB_PASSWORD"),
        rebuildable=lines.get("rebuildable", False),
        backup_folder=lines.get("backup_folder", ""),
        rebuild_user=lines.get("rebuild_user", ""),
        rebuild_password_variable=lines.get("rebuild_password_variable", "CMDB_REBUILD_PASSWORD"),
        model_folder=model,
        data_folder=data,
        library_folder=lines.get("library"),
        certificate=_certificate(folder, lines.get("certificate", "")),
    )


def _certificate(folder: Path, given: str) -> str:
    """Return the certificate file's path, from the module's folder where it is not absolute."""
    if not given or given.strip() == NO_CERTIFICATE:
        return given.strip()
    path = Path(given)
    return str(path if path.is_absolute() else folder / path)


def rebuilding(found: Settings) -> Settings:
    """Return the settings a backup and a rebuild sign in with: the rebuild login, where stated.

    Verifying a backup needs CREATE DATABASE in master, which the everyday login lacks.
    """
    if not found.rebuild_user:
        return found
    return replace(
        found, user=found.rebuild_user, password_variable=found.rebuild_password_variable
    )


def password(found: Settings, environ: Mapping[str, str]) -> str:
    """Return the settings file's password, from a build's variable or Credential Manager."""
    value: str | None = credentials.secret(found.password_variable, environ)
    if not value:
        raise Refused(credentials.missing(found.password_variable))
    return value
