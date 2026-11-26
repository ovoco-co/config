"""The excerpt module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "excerpt"
HELP = "the components a change touched"
CM_KIT = f"=={__version__}"
LAYER = 4
COMMANDS = [
    ("excerpt map <sheet>", "load the file to component map"),
    ("excerpt interfaces <sheet>", "load the interfaces with the component on each side"),
    ("excerpt components <id>", "list the components and interfaces a change touched"),
    ("excerpt mark <id> <component>", "mark a component or an interface as not affected"),
    ("excerpt check <tag>", "check each change of a release for its component list"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the excerpt verbs, and return each verb's handler by name."""
    for verb, text in (
        ("map", "load the file to component map"),
        ("interfaces", "load the interfaces"),
    ):
        mapped = verbs.add_parser(verb, help=text)
        mapped.add_argument("file", help="the CSV file")
        mapped.add_argument(
            "--dry-run", action="store_true", help="print the report, write nothing"
        )
    listed_parts = verbs.add_parser("components", help="list a change's components")
    listed_parts.add_argument("id", type=int, help="the change's work item id")
    marked = verbs.add_parser("mark", help="mark a component or an interface as not affected")
    marked.add_argument("id", type=int, help="the change's work item id")
    marked.add_argument("component", help="the component's or the interface's name")
    marked.add_argument("--reason", help="why the change does not affect it")
    marked.add_argument("--by", help="who marks it")
    marked.add_argument("--clear", action="store_true", help="remove the mark")
    checked = verbs.add_parser("check", help="check a release's changes")
    checked.add_argument("tag", help="the release's tag")
    checked.add_argument("--since", help="the earlier release's tag")
    return {
        "map": "cmkit.excerpt.handlers:map_components",
        "interfaces": "cmkit.excerpt.handlers:interfaces",
        "components": "cmkit.excerpt.handlers:components",
        "mark": "cmkit.excerpt.handlers:mark",
        "check": "cmkit.excerpt.handlers:check",
    }
