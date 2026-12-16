"""The database module's verbs: the records schema in the CM database."""

from typing import Any

from cmkit import __version__

NAME = "database"
HELP = "the CM database: its settings and the kit's records schema"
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
    placed = verbs.add_parser(
        "settings", help="add the database section: the CM database's server and name"
    )
    placed.add_argument("--server", required=True, help="the SQL Server's name or address")
    placed.add_argument("--cm-database", required=True, help="the CM database's name")
    placed.add_argument("--port", type=int, help="the SQL Server's port, 1433 when left out")
    placed.add_argument("--authentication", choices=("sql", "windows"), help="the way to sign in")
    placed.add_argument("--user", help="the SQL login, for a sql sign-in")
    placed.add_argument("--password-variable", help="the variable that holds the password")
    placed.add_argument(
        "--certificate", help="the file of the authority's certificate that signed the server's"
    )
    return {
        "settings": "cmkit.database.handlers:settings",
        "status": "cmkit.database.handlers:status",
        "upgrade": "cmkit.database.handlers:upgrade",
    }
