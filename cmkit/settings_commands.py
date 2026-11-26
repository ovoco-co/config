"""The settings module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "settings"
HELP = "the settings files"
CM_KIT = f"=={__version__}"
LAYER = 0
COMMANDS = [
    ("settings show --repository <name>", "show a repository's settings and their files"),
    ("settings check", "audit each repository's settings against the app's"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the settings verbs, and return each verb's handler by name."""
    verbs.add_parser("check", help="audit each repository's settings against the app's")
    showing = verbs.add_parser("show", help="show a repository's settings")
    showing.add_argument("--repository", required=True, help="the repository to show")
    return {
        "show": "cmkit.settings_handlers:show",
        "check": "cmkit.settings_handlers:check",
    }
