"""The settings module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "settings"
HELP = "the settings files"
CM_KIT = f"=={__version__}"
LAYER = 0


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the settings verbs, and return each verb's handler by name."""
    verbs.add_parser("check", help="audit each repository's settings against the app's")
    showing = verbs.add_parser("show", help="show a repository's settings and their files")
    showing.add_argument("--repository", required=True, help="the repository to show")
    adding = verbs.add_parser("repository", help="add a repository to the app's settings file")
    adding.add_argument("name", help="the repository's name on the server")
    adding.add_argument(
        "--integration-branch", required=True, help="the branch its pull requests complete into"
    )
    adding.add_argument("--project", help="the project it's in; default the first repository's")
    return {
        "show": "cmkit.configuration.handlers:show",
        "check": "cmkit.configuration.handlers:check",
        "repository": "cmkit.configuration.handlers:repository",
    }
