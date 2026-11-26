"""The workspace module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "workspace"
HELP = "the workspace folder and its upgrade"
CM_KIT = f"=={__version__}"
LAYER = 0
COMMANDS = [
    (
        "workspace upgrade [--kit <version>] [--dry-run]",
        "back up, move the store to the latest format, and pin the kit",
    ),
    ("workspace environment", "build the environment of the kit the workspace pins"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the workspace verbs, and return each verb's handler by name."""
    upgrading = verbs.add_parser(
        "upgrade", help="back up, move the store to the latest format, and pin the kit"
    )
    upgrading.add_argument(
        "--dry-run", action="store_true", help="list each change and leave the workspace as it is"
    )
    upgrading.add_argument("--kit", help="the cm-kit version to upgrade to, from the wheel folder")
    upgrading.add_argument("--wheels", help="the wheel folder; default the local file's kit.wheels")
    building = verbs.add_parser(
        "environment", help="build the environment of the kit the workspace pins"
    )
    building.add_argument("--wheels", help="the wheel folder; default the local file's kit.wheels")
    cleaning = verbs.add_parser(
        "wheels", help="list the wheels that no pin uses, and delete them with --delete"
    )
    cleaning.add_argument("--delete", action="store_true", help="delete the unused wheels")
    cleaning.add_argument("--wheels", help="the wheel folder; default the local file's kit.wheels")
    cleaning.add_argument(
        "--folder",
        action="append",
        default=[],
        help="another wheel folder, of which the newest of each package is kept",
    )
    return {
        "upgrade": "cmkit.workspace_handlers:upgrade",
        "environment": "cmkit.workspace_handlers:environment",
        "wheels": "cmkit.workspace_handlers:wheels",
    }
