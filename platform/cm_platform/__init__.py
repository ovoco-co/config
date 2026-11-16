"""The platform team's configuration management, as the module `platform` of cm."""

from typing import Any

from cm_platform import baselines, sections

__version__ = "0.1.0"

NAME = "platform"
HELP = "the platform team's baselines, fielded and lab"
CM_KIT = ">=0.9.2,<1.0"
APP_SECTIONS = {"platform": (sections.APP_LINES, sections.check_app)}
SECTIONS = {"platform": (sections.REPOSITORY_LINES, sections.check_repository)}


def add_verbs(verbs: Any) -> dict[str, Any]:
    """Add the module's verbs, and return each verb's handler."""
    listed = verbs.add_parser("list", help="list the platform baselines with their kind and state")
    listed.add_argument("--from", dest="source", required=True, help="the folder of the records")
    listed.add_argument("--kind", choices=("fielded", "lab"), help="one kind alone")
    shown = verbs.add_parser("show", help="show one platform baseline")
    shown.add_argument("baseline", help="the baseline's Name")
    shown.add_argument("--from", dest="source", required=True, help="the folder of the records")
    return {"list": baselines.list_command, "show": baselines.show_command}
