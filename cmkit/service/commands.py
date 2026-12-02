"""The service module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "service"
HELP = "the shared services and their requests"
CM_KIT = f"=={__version__}"
LAYER = 4


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the service verbs, and return each verb's handler by name."""
    serviced = verbs.add_parser("register", help="load the register of shared services")
    serviced.add_argument("file", help="the CSV file")
    serviced.add_argument("--dry-run", action="store_true", help="print the report, write nothing")
    verbs.add_parser("list", help="list the shared services")
    supported = verbs.add_parser(
        "support", help="list the services whose support ended or ends soon"
    )
    supported.add_argument("--days", type=int, default=90, help="how many days ahead to look")
    reached = verbs.add_parser("impact", help="list the services a change to one service reaches")
    reached.add_argument("service", help="the service's name")
    verbs.add_parser(
        "requests", help="check the service requests and changes the work item load stored"
    )
    return {
        "register": "cmkit.service.handlers:register",
        "list": "cmkit.service.handlers:list_services",
        "support": "cmkit.service.handlers:support",
        "impact": "cmkit.service.handlers:impact",
        "requests": "cmkit.service.handlers:requests",
    }
