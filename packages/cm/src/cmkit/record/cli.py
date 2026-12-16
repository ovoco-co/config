"""The record module's verbs: the workspace's start, and the loaders of the CM database's facts."""

from typing import Any

from cmkit import __version__

NAME = "record"
HELP = "the workspace's start, and the loaders of the CM database's facts"
CM_KIT = f"=={__version__}"
LAYER = 1


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the record verbs, and return each verb's handler by name."""
    started = verbs.add_parser("start", help="write the settings file from its values")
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
    kinds = verbs.add_parser("types", help="list the record types and their fields")
    kinds.add_argument("--markdown", action="store_true", help="print the records reference page")
    looked = verbs.add_parser("find", help="name the records a file or its checksum is")
    looked.add_argument("value", metavar="<file-or-sha256>", help="a file, or its SHA-256")
    named = verbs.add_parser("fields", help="list a work item type's fields on the server")
    named.add_argument("type", metavar="<work-item-type>", help="the type, such as Feature")
    verbs.add_parser("model", help="write the kit's modules and record types for a modeling tool")
    shared = verbs.add_parser(
        "accounts", help="write the accounts and memberships for cm cmdb exchange people"
    )
    shared.add_argument("--out", required=True, help="the folder to write the two files into")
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
        help="work-items only: read each revision again and fill the values the CM database lacks",
    )
    return {
        "start": "cmkit.record.handlers:start",
        "accounts": "cmkit.record.handlers:accounts",
        "types": "cmkit.record.handlers:types",
        "find": "cmkit.record.handlers:find",
        "fields": "cmkit.record.handlers:fields",
        "model": "cmkit.record.handlers:model",
        "load": "cmkit.record.handlers:load",
    }
