"""The manual with the settings file's values beside each command, and the report."""

from kitcore import manual as kitmanual

# The page fill is kit-core's; the names the CMDB's callers use are named here too
from kitcore.manual import FOLDER as FOLDER
from kitcore.manual import HOME as HOME
from kitcore.manual import Report as Report
from kitcore.manual import Values
from kitcore.manual import blocks as blocks
from kitcore.manual import generic as generic
from kitcore.manual import lines_of as lines_of
from kitcore.manual import page as page
from kitcore.manual import posix as posix

from cmdbkit.settings import Refused, Settings

SECRETS = ("password", "token")
# The manual's default folder layout, which fills a folder no line gives.
LAYOUT: Values = {
    "kit-folder": "C:\\cm\\kits\\cm-kit\\cmdb",
    "docs-folder": "C:\\cm\\kits\\cm-kit\\cmdb\\docs",
    "cm-kit-folder": "C:\\cm\\projects\\cm-workspace",
    "kit-env": "C:\\cm\\env\\kit-env",
}
# The lines of the kit's own environment and wheel folder, which it has no longer since it ships
# in cm-kit's release. A manual section that keeps one has it named unused no more.
RETIRED = frozenset({"cmdb-env", "cmdb-wheel-folder"})
# The settings line that gives each placeholder the settings file can fill.
FILLABLE = {
    "workspace-name": "workspace.name",
    "network": "workspace.network",
    "sql-server": "database.server",
    "sql-port": "database.port",
    "sql-user": "database.user",
    "database": "database.name",
    "model-folder": "model.folder",
    "variable": "database.password_variable",
}


def values(found: Settings) -> tuple[Values, Values]:
    """Return each placeholder's value, and the values for Bash blocks.

    Refuses a password or token line, and a value with a quotation mark.
    """
    for secret in SECRETS:
        if secret in found.manual or secret in found.manual_bash:
            raise Refused(
                f"Settings file manual.{secret}: a {secret} does not go in the settings file"
            )
    for name, value in {**found.manual, **found.manual_bash}.items():
        if '"' in value:
            raise Refused(
                f"Settings file manual.{name}: leave the quotation marks out of the value"
            )
    stated = {
        "workspace-folder": str(found.folder),
        "workspace-name": found.name,
        "network": found.network,
        "sql-server": found.server,
        "sql-port": str(found.port),
        "sql-user": found.user,
        "database": found.database,
        "model-folder": str(found.model_folder),
        "variable": found.password_variable,
    }
    common = dict(LAYOUT)
    common.update({name: value for name, value in stated.items() if value})
    common.update(found.manual)
    bash = {name: posix(value) for name, value in common.items() if "\\" in value}
    bash.update(found.manual_bash)
    return common, bash


def powershell_values(found: Settings, common: Values) -> Values:
    """Return the values for PowerShell blocks: no Linux path, and the manual.powershell lines."""
    return kitmanual.powershell_values(common, found.manual_powershell)


def left_over(
    found: Settings, common: Values, left: set[str], used: set[str]
) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """Return what a fill left: those a settings line would fill, those for PowerShell, the rest."""
    unfilled = left - used
    fillable = {n: FILLABLE[n] for n in sorted(unfilled) if n in FILLABLE and n not in common}
    powershell_left = kitmanual.powershell_left(common, found.manual_powershell, left, used)
    return fillable, powershell_left, sorted(n for n in unfilled if n not in fillable)
