"""The install module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "install"
HELP = "what the sites should run and what they run"
CM_KIT = f"=={__version__}"
LAYER = 4
COMMANDS = [
    ("install expect <file>", "load the sheet of what each site system should run"),
    ("install report <file>", "load a table of install reports"),
    ("install list", "list the installs, newest first"),
    ("install compare", "compare what each site system should run with what it runs"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the install verbs, and return each verb's handler by name."""
    for verb, text in (
        ("expect", "load the sheet of what each site system should run"),
        ("report", "load a table of install reports"),
    ):
        filed = verbs.add_parser(verb, help=text)
        filed.add_argument("file", help="the CSV file")
        filed.add_argument("--dry-run", action="store_true", help="print the report, write nothing")
    listed = verbs.add_parser("list", help="list the installs")
    listed.add_argument("--site", help="list the installs at this site")
    compared = verbs.add_parser("compare", help="compare expected with installed")
    compared.add_argument("--all", action="store_true", help="list the matching site systems too")
    return {
        "expect": "cmkit.install.handlers:expect",
        "report": "cmkit.install.handlers:report",
        "list": "cmkit.install.handlers:list_installs",
        "compare": "cmkit.install.handlers:compare",
    }
