"""The project module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "project"
HELP = "the project's process on the server"
CM_KIT = f"=={__version__}"
LAYER = 3
COMMANDS = [
    ("project setup", "add the states, fields, types, and rule the settings file needs"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the project verbs, and return each verb's handler by name."""
    set_up = verbs.add_parser("setup", help="add what the process lacks")
    set_up.add_argument("--write", action="store_true", help="add the absent items")
    return {
        "setup": "cmkit.project.handlers:setup",
    }
