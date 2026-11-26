"""The intake module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "intake"
HELP = "change requests from the export to approved Features"
CM_KIT = f"=={__version__}"
LAYER = 3
COMMANDS = [
    ("intake convert <export>", "record the change requests of an export"),
    ("intake create", "create a Feature and its branch for each change request"),
    ("intake list", "list the change requests with their approval"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the intake verbs, and return each verb's handler by name."""
    convert_parser = verbs.add_parser("convert", help="record the change requests of an export")
    convert_parser.add_argument("export", help="the export folder, one document per change request")
    convert_parser.add_argument(
        "--dry-run", action="store_true", help="print the report and write nothing"
    )
    convert_parser.add_argument(
        "--repository",
        help="the repository the change requests are work on; default the one whose clone"
        " the export folder is in",
    )
    create_parser = verbs.add_parser("create", help="create Features and branches")
    create_parser.add_argument(
        "--dry-run", action="store_true", help="print the plan and send no create"
    )
    create_parser.add_argument(
        "--repository", help="the repository to branch in; default the settings file's default"
    )
    verbs.add_parser("list", help="list the change requests with their approval")
    return {
        "convert": "cmkit.intake.handlers:convert",
        "create": "cmkit.intake.handlers:create",
        "list": "cmkit.intake.handlers:list_requests",
    }
