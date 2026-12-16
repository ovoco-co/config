"""The document module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "document"
HELP = "controlled documents and their deliveries"
CM_KIT = f"=={__version__}"
LAYER = 4


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the document verbs, and return each verb's handler by name."""
    registering = verbs.add_parser(
        "register", help="register the CMDB's approved revisions, each with its file's checksum"
    )
    registering.add_argument(
        "--dry-run", action="store_true", help="print the report, write nothing"
    )
    for verb, text in (
        ("reviews", "load reviews from a sheet"),
        ("cdrls", "load the CDRL list"),
        ("submissions", "load the submissions sheet"),
    ):
        sheeted = verbs.add_parser(verb, help=text)
        sheeted.add_argument("file", help="the CSV file")
        sheeted.add_argument(
            "--dry-run", action="store_true", help="print the report, write nothing"
        )
    verbs.add_parser("verify", help="check each registered file against its checksum")
    documents = verbs.add_parser("list", help="list the revisions with the state of their reviews")
    documents.add_argument(
        "--latest", action="store_true", help="list each document's latest revision"
    )
    delivered = verbs.add_parser("deliveries", help="report the status of each deliverable")
    delivered.add_argument(
        "--contract", help="list this contract's deliverables, or all; default the settings file's"
    )
    bundling = verbs.add_parser("bundle", help="build a Git bundle of a release tag for delivery")
    bundling.add_argument("tag", help="the release's tag")
    bundling.add_argument("--repository", required=True, help="the folder of a clone with the tag")
    bundling.add_argument("--dry-run", action="store_true", help="check, write nothing")
    verbs.add_parser("bundles", help="list the bundles and check each file")
    return {
        "register": "cmkit.document.handlers:register",
        "reviews": "cmkit.document.handlers:reviews",
        "cdrls": "cmkit.document.handlers:cdrls",
        "submissions": "cmkit.document.handlers:submissions",
        "verify": "cmkit.document.handlers:verify",
        "list": "cmkit.document.handlers:list_documents",
        "deliveries": "cmkit.document.handlers:deliveries",
        "bundle": "cmkit.document.handlers:bundle",
        "bundles": "cmkit.document.handlers:bundles",
    }
