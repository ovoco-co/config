"""The record module's verbs: the record store, its loaders, and the walk of the manual."""

from typing import Any

from cmkit import __version__

NAME = "record"
HELP = "the record store and its loaders"
CM_KIT = f"=={__version__}"
LAYER = 1
COMMANDS = [
    ("record start", "write the settings file from its values and create the store"),
    ("record resume [--run]", "list the steps done and name the next, or run it"),
    ("record restart [--yes] [--dry-run]", "empty the store's rows and the output folder"),
    ("record create", "create the record store in the workspace folder"),
    ("record status", "count the rows of each record type"),
    ("record join <project-workspace> [--dry-run]", "copy a project workspace's records in"),
    ("record types", "list the record types and their fields"),
    ("record find <file-or-sha256>", "name the records a file or its checksum is"),
    ("record fields <work-item-type>", "list a work item type's fields on the server"),
    ("record model", "write the kit's modules and record types for a modeling tool"),
    ("record manual <docs>", "write the manual with your values beside each command"),
    ("record export", "write the records as CSV files for the warehouse"),
    ("record load work-items", "load the work items from the work tracking server"),
    (
        "record load code",
        "load the commits and pull requests of each repository's integration branch",
    ),
    ("record load tags", "load each repository's tags and the commits each tag reaches"),
    (
        "record load files",
        "load the files each commit on the code section's integration branch changed",
    ),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the record verbs, and return each verb's handler by name."""
    started = verbs.add_parser(
        "start", help="write the settings file from its values and create the store"
    )
    started.add_argument("--name", help="the workspace's name, by default the folder's")
    started.add_argument("--network", help="the network this folder is on, by default local")
    started.add_argument(
        "--clone",
        action="append",
        default=[],
        help="a clone of a repository to read the server from; once for each repository",
    )
    started.add_argument("--collection", help="the collection's address on the server")
    started.add_argument("--project", help="the project the work items are in")
    started.add_argument("--token-variable", help="the variable the token is in")
    started.add_argument(
        "--repository",
        action="append",
        default=[],
        help="a repository with no clone, as <name>=<integration-branch>, once for each;"
        " or one repository's name, with --integration-branch",
    )
    started.add_argument("--integration-branch", help="the branch pull requests complete into")
    started.add_argument("--dry-run", action="store_true", help="print what it would make")
    resumed = verbs.add_parser("resume", help="list the steps done and name the next")
    resumed.add_argument("--run", action="store_true", help="run the next step's command")
    restarted = verbs.add_parser("restart", help="empty the store's rows and the output folder")
    restarted.add_argument("--yes", action="store_true", help="empty without the question")
    restarted.add_argument("--dry-run", action="store_true", help="print the list alone")
    verbs.add_parser("create", help="create the record store in the workspace folder")
    verbs.add_parser("status", help="count the rows of each record type")
    joining = verbs.add_parser("join", help="copy a project workspace's records into the store")
    joining.add_argument(
        "project_workspace", metavar="project-workspace", help="the project workspace's folder"
    )
    joining.add_argument("--dry-run", action="store_true", help="name the counts, write nothing")
    kinds = verbs.add_parser("types", help="list the record types and their fields")
    kinds.add_argument("--markdown", action="store_true", help="print the records reference page")
    looked = verbs.add_parser("find", help="name the records a file or a checksum is")
    looked.add_argument("value", metavar="<file-or-sha256>", help="a file, or its SHA-256")
    named = verbs.add_parser("fields", help="list a work item type's fields on the server")
    named.add_argument("type", metavar="<work-item-type>", help="the type, such as Feature")
    verbs.add_parser("model", help="write the model files for a modeling tool")
    filled = verbs.add_parser("manual", help="write the manual with your values")
    filled.add_argument("docs", metavar="<docs-folder>", help="the kit's docs folder")
    filled.add_argument(
        "--with",
        dest="others",
        action="append",
        default=[],
        metavar="<docs-folder>",
        help="another kit's docs folder to add to the manual, such as atcv1's",
    )
    exported = verbs.add_parser(
        "export", help="write the records as CSV files for the warehouse, in the output folder"
    )
    exported.add_argument(
        "--type", action="append", default=[], help="a record type to write; default every one"
    )
    load = verbs.add_parser("load", help="load records from a system the team uses")
    load.add_argument(
        "loader",
        choices=["work-items", "code", "tags", "files", "objectives", "people"],
        help="which loader to run",
    )
    load.add_argument("sheet", nargs="?", help="objectives only: the release train's sheet")
    load.add_argument(
        "--repository", help="files only: a repository the settings file lists; default its default"
    )
    load.add_argument(
        "--dry-run", action="store_true", help="print what would be written and write nothing"
    )
    load.add_argument(
        "--reload",
        action="store_true",
        help="work-items only: read each revision again and fill the values the store lacks",
    )
    return {
        "start": "cmkit.record.handlers:start",
        "resume": "cmkit.record.handlers:resume",
        "restart": "cmkit.record.handlers:restart",
        "create": "cmkit.record.handlers:create",
        "status": "cmkit.record.handlers:status",
        "join": "cmkit.record.handlers:join",
        "types": "cmkit.record.handlers:types",
        "find": "cmkit.record.handlers:find",
        "fields": "cmkit.record.handlers:fields",
        "model": "cmkit.record.handlers:model",
        "manual": "cmkit.record.handlers:manual",
        "export": "cmkit.record.handlers:export",
        "load": "cmkit.record.handlers:load",
    }
