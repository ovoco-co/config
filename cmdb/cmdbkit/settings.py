"""The settings file: the database, the sign-in, the model, and the manual's values."""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

FILE = "settings.toml"
SIGN_INS = ("sql", "windows")
KNOWN: dict[str, dict[str, type]] = {
    "workspace": {"name": str, "network": str},
    "database": {
        "server": str,
        "port": int,
        "name": str,
        "authentication": str,
        "user": str,
        "password_variable": str,
        "rebuildable": bool,
        "backup_folder": str,
        "rebuild_user": str,
        "rebuild_password_variable": str,
        "certificate": str,
    },
    "model": {"folder": str, "data": str, "familiar": str},
    "library": {"folder": str},
}
KIND_WORDS: dict[type, str] = {str: "text", int: "a whole number", bool: "true or false"}
REQUIRED = (
    ("workspace", "name"),
    ("workspace", "network"),
    ("database", "server"),
    ("database", "name"),
    ("model", "folder"),
)


class Refused(Exception):
    """A command refuses its input. The message names what was refused and why."""


@dataclass(frozen=True)
class Settings:
    """What the settings file states, with the folder it is in."""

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
    familiar_folder: Path | None
    library_folder: str | None = None
    manual: dict[str, str] = field(default_factory=dict)
    manual_bash: dict[str, str] = field(default_factory=dict)
    manual_powershell: dict[str, str] = field(default_factory=dict)
    certificate: str = ""


def workspace_folder(option: str | None, environ: Mapping[str, str], current: Path) -> Path:
    """Return the workspace: the option, then `CMDB_WORKSPACE`, then the current folder."""
    chosen = option or environ.get("CMDB_WORKSPACE")
    return Path(chosen) if chosen else current


def read(path: Path) -> dict[str, Any]:
    """Return the settings file's sections, refusing a file that is missing or not TOML."""
    if not path.is_file():
        raise Refused(f"No settings file: {path}")
    try:
        return tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise Refused(f"Settings file {path}: {error}") from error


def manual_lines(
    raw: dict[str, Any],
) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """Return the manual section's lines and its bash and powershell parts', each value text."""
    section = raw.get("manual", {})
    bash = section.get("bash", {}) if isinstance(section, dict) else {}
    powershell = section.get("powershell", {}) if isinstance(section, dict) else {}
    found: list[dict[str, str]] = []
    parts = (("manual", section), ("manual.bash", bash), ("manual.powershell", powershell))
    for name, lines in parts:
        if not isinstance(lines, dict):
            raise Refused(f"Settings file {name}: not a section the kit knows")
        own = lines is bash or lines is powershell
        kept = {k: v for k, v in lines.items() if own or k not in ("bash", "powershell")}
        for line, value in kept.items():
            if not isinstance(value, str):
                raise Refused(f"Settings file {name}.{line}: must be text")
        found.append(kept)
    return found[0], found[1], found[2]


def checked(raw: dict[str, Any]) -> dict[str, Any]:
    """Return the sections, refusing one the kit does not know or of the wrong kind."""
    for section, lines in raw.items():
        if section == "manual":
            continue
        if section not in KNOWN or not isinstance(lines, dict):
            raise Refused(f"Settings file {section}: not a section the kit knows")
        for line, value in lines.items():
            kind = KNOWN[section].get(line)
            if kind is None:
                raise Refused(f"Settings file {section}.{line}: not a line the kit knows")
            if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool):
                raise Refused(f"Settings file {section}.{line}: must be {KIND_WORDS[kind]}")
            if isinstance(value, str) and not value.strip():
                raise Refused(f"Settings file {section}.{line}: is blank")
    for section, line in REQUIRED:
        if line not in raw.get(section, {}):
            raise Refused(f"Settings file {section}.{line}: is required")
    return raw


def unstarted(folder: Path, manual: dict[str, str]) -> Settings:
    """Return the settings of a folder with no settings file: the folder, the model folder a
    start makes in it, and the manual lines."""
    return Settings(
        folder=folder,
        name="",
        network="",
        server="",
        port=1433,
        database="",
        authentication="sql",
        user="",
        password_variable="CMDB_PASSWORD",
        rebuildable=False,
        backup_folder="",
        rebuild_user="",
        rebuild_password_variable="CMDB_REBUILD_PASSWORD",
        model_folder=folder / "model",
        data_folder=folder / "model" / "data",
        familiar_folder=None,
        manual=manual,
    )


def load(folder: Path) -> Settings:
    """Return the settings the settings file in the folder states."""
    raw = checked(read(folder / FILE))
    manual, manual_bash, manual_powershell = manual_lines(raw)
    database = raw["database"]
    sign_in = database.get("authentication", "sql")
    if sign_in not in SIGN_INS:
        raise Refused(
            f"Settings file database.authentication: must be sql or windows, not {sign_in}"
        )
    model = Path(raw["model"]["folder"])
    model = model if model.is_absolute() else folder / model
    if not model.is_dir():
        raise Refused(f"No model folder: {model}")
    stated = raw["model"].get("data")
    data = model / "data" if stated is None else Path(stated)
    data = data if stated is None or data.is_absolute() else folder / data
    earlier = raw["model"].get("familiar")
    familiar = None if earlier is None else Path(earlier)
    familiar = familiar if familiar is None or familiar.is_absolute() else folder / familiar
    return Settings(
        folder=folder,
        name=raw["workspace"]["name"],
        network=raw["workspace"]["network"],
        server=database["server"],
        port=database.get("port", 1433),
        database=database["name"],
        authentication=sign_in,
        user=database.get("user", ""),
        password_variable=database.get("password_variable", "CMDB_PASSWORD"),
        rebuildable=database.get("rebuildable", False),
        backup_folder=database.get("backup_folder", ""),
        rebuild_user=database.get("rebuild_user", ""),
        rebuild_password_variable=database.get(
            "rebuild_password_variable", "CMDB_REBUILD_PASSWORD"
        ),
        model_folder=model,
        data_folder=data,
        familiar_folder=familiar,
        library_folder=raw.get("library", {}).get("folder"),
        certificate=_certificate(folder, database.get("certificate", "")),
        manual=manual,
        manual_powershell=manual_powershell,
        manual_bash=manual_bash,
    )


def _certificate(folder: Path, given: str) -> str:
    """Return the certificate file's path, from the workspace folder where it is not absolute."""
    if not given:
        return ""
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
    """Return the password from the variable the settings file names, refusing an unset one."""
    value = environ.get(found.password_variable, "")
    if not value:
        raise Refused(f"{found.password_variable} is not set")
    return value
