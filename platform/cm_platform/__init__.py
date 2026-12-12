"""The platform team's configuration management, as the module `platform` of cm."""

import argparse
from typing import Any

from cm_platform import baselines, media_log, sections, software_list

__version__ = "0.25.15"

NAME = "platform"
HELP = "the platform team's baselines, fielded and lab"
CM_KIT = "==0.25.15"
APP_SECTIONS = {"platform": (sections.APP_LINES, sections.check_app)}
SECTIONS: dict[str, object] = {}


def add_verbs(verbs: Any) -> dict[str, Any]:
    """Add the module's verbs, and return each verb's handler."""
    listed = verbs.add_parser("list", help="list the platform baselines with their kind and state")
    listed.add_argument("--kind", choices=("fielded", "lab"), help="one kind alone")
    shown = verbs.add_parser("show", help="show one platform baseline")
    shown.add_argument("baseline", help="the baseline's Name")
    read = verbs.add_parser(
        "read", help="read the platform team's software list or media log into decision files"
    )
    read.add_argument("source", choices=tuple(READERS), help="what to read")
    read.add_argument("workbook", help="the workbook to read")
    read.add_argument("--dated", help="the software list's date, as YYYY-MM-DD")
    read.add_argument("--out", required=True, help="an empty folder for the decision files")
    return {
        "list": baselines.list_command,
        "show": baselines.show_command,
        "read": read_command,
    }


READERS = {"software-list": software_list.read_command, "media-log": media_log.read_command}


def read_command(args: argparse.Namespace) -> tuple[int, str]:
    """Read the source the arguments name into decision files, and show what was written."""
    return READERS[args.source](args)
