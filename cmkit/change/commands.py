"""The change module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "change"
HELP = "what each commit on the integration branch is tied to"
CM_KIT = f"=={__version__}"
LAYER = 2
COMMANDS = [
    ("change list", "list the integration branch's commits with their status"),
    ("change show <id>", "show a change's pull requests, votes, and commits"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the change verbs, and return each verb's handler by name."""
    change_list = verbs.add_parser("list", help="list the branch's commits with their status")
    change_list.add_argument(
        "--repository",
        help="list this repository's integration branch in place of the code section's",
    )
    show_parser = verbs.add_parser("show", help="show one change")
    show_parser.add_argument("id", type=int, help="the change's work item id")
    return {
        "list": "cmkit.change.handlers:list_changes",
        "show": "cmkit.change.handlers:show",
    }
