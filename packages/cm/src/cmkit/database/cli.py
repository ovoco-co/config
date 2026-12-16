"""The database module's verbs: the records schema in the CM database."""

from typing import Any

from cmkit import __version__

NAME = "database"
HELP = "the kit's records schema in the CM database"
CM_KIT = f"=={__version__}"
LAYER = 0


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the database verbs, and return each verb's handler by name."""
    shown = verbs.add_parser(
        "status", help="print the records schema's migration and the kit's latest"
    )
    shown.add_argument(
        "--counts", action="store_true", help="count each table's rows for the workspace"
    )
    upgraded = verbs.add_parser("upgrade", help="run the migrations the records schema lacks")
    upgraded.add_argument(
        "--dry-run", action="store_true", help="list the migrations it would run, run none"
    )
    return {
        "status": "cmkit.database.handlers:status",
        "upgrade": "cmkit.database.handlers:upgrade",
    }
