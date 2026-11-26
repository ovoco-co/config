"""The warehouse module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "warehouse"
HELP = "the warehouse's tables, dimensions, and facts"
CM_KIT = f"=={__version__}"
LAYER = 5
COMMANDS = [
    ("warehouse tables plan", "print the warehouse's tables, planned from the CM tables"),
    ("warehouse tables script", "write the script the warehouse database lacks"),
    ("warehouse tables check", "report what the warehouse database lacks or states otherwise"),
    ("warehouse tables apply", "create what the warehouse database lacks"),
    ("warehouse dimensions", "bring the dimensions to the CM tables, keeping their history"),
    ("warehouse facts --from <folder>", "load the changes and the installs from the record export"),
    ("warehouse control", "print each loader's last run in the warehouse"),
    ("warehouse settings --server <server> --cm-database <database>", "add the warehouse section"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the warehouse verbs, and return each verb's handler by name."""
    tabled = verbs.add_parser("tables", help="plan, script, check, or apply the tables")
    actions = tabled.add_subparsers(dest="action", metavar="<action>", required=True)
    actions.add_parser("plan", help="print the tables the warehouse needs")
    scripted = actions.add_parser("script", help="write the script the warehouse database lacks")
    scripted.add_argument(
        "--empty", action="store_true", help="for an empty warehouse database, left unread"
    )
    actions.add_parser("check", help="report what the warehouse lacks or states otherwise")
    applied = actions.add_parser("apply", help="create what the warehouse lacks")
    applied.add_argument("--dry-run", action="store_true", help="print the script, run none")
    emptied = actions.add_parser("drop", help="drop the warehouse's tables, to build them again")
    emptied.add_argument(
        "--confirm", required=True, help="the warehouse database's name, typed back"
    )
    emptied.add_argument("--dry-run", action="store_true", help="print the script, run none")
    dimensioned = verbs.add_parser("dimensions", help="bring the dimensions to the CM tables")
    dimensioned.add_argument("--dry-run", action="store_true", help="print the changes, make none")
    facted = verbs.add_parser("facts", help="load the facts from the record export")
    facted.add_argument("--from", dest="source", required=True, help="the export's folder")
    facted.add_argument("--dry-run", action="store_true", help="print the changes, make none")
    verbs.add_parser("control", help="print each loader's last run in the warehouse")
    placed = verbs.add_parser("settings", help="add the warehouse section to the settings file")
    placed.add_argument("--server", required=True, help="the SQL Server's name or address")
    placed.add_argument("--cm-database", required=True, help="the database of the CM tables")
    placed.add_argument("--port", type=int, help="the SQL Server's port, 1433 when left out")
    placed.add_argument("--authentication", choices=("sql", "windows"), help="the way to sign in")
    placed.add_argument("--user", help="the SQL login, for a sql sign-in")
    placed.add_argument("--password-variable", help="the variable that holds the password")
    placed.add_argument("--database", help="the warehouse database, the CM database when left out")
    placed.add_argument("--schema", help="the warehouse's schema, wh when left out")
    placed.add_argument(
        "--certificate", help="the file of the authority's certificate that signed the server's"
    )
    return {
        "tables": "cmkit.warehouse.handlers:tables",
        "dimensions": "cmkit.warehouse.handlers:dimensions",
        "facts": "cmkit.warehouse.handlers:facts",
        "control": "cmkit.warehouse.handlers:control",
        "settings": "cmkit.warehouse.handlers:settings",
    }
