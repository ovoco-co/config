"""The transfer module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "transfer"
HELP = "transfers between the networks"
CM_KIT = f"=={__version__}"
LAYER = 3
COMMANDS = [
    ("transfer request <folder>", "list a folder's files with their hashes and ask to move them"),
    ("transfer approve <reference>", "approve a requested transfer's batch"),
    ("transfer receive <manifest> <folder>", "check the arrived items against the manifest"),
    ("transfer list", "list the transfers"),
    ("transfer receipt <folder>", "record software received from another organization"),
    ("transfer receipts", "list the receipts"),
    ("transfer show <reference>", "show a transfer's items with their hashes"),
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the transfer verbs, and return each verb's handler by name."""
    asked = verbs.add_parser("request", help="request a transfer of a folder's files")
    asked.add_argument("folder", help="the folder with the items to move")
    for option, text in (
        ("--direction", "the direction of the move, in your own words"),
        ("--requester", "who asks for the transfer"),
        ("--reviewer", "who read the material; never the requester"),
        ("--media", "the media the items move on"),
        ("--classification", "the classification of the batch"),
    ):
        asked.add_argument(option, required=True, help=text)
    asked.add_argument("--dry-run", action="store_true", help="print the items, write nothing")
    approved = verbs.add_parser("approve", help="approve a requested transfer")
    approved.add_argument("reference", help="the transfer's reference")
    approved.add_argument("--agent", required=True, help="the data transfer agent")
    approved.add_argument("--dry-run", action="store_true", help="check, write nothing")
    arrived = verbs.add_parser("receive", help="check the items on arrival")
    arrived.add_argument("manifest", help="the manifest file that came with the items")
    arrived.add_argument("folder", help="the folder the items arrived in")
    arrived.add_argument("--received-by", required=True, help="who checked the items")
    arrived.add_argument("--dry-run", action="store_true", help="print the check, write nothing")
    verbs.add_parser("list", help="list the transfers")
    taken = verbs.add_parser("receipt", help="record a receipt of software")
    taken.add_argument("folder", help="the folder with the received files")
    taken.add_argument("--sender", required=True, help="who sent the software")
    taken.add_argument("--received-by", required=True, help="who received it")
    taken.add_argument("--accepted-against", required=True, help="what it was accepted against")
    taken.add_argument("--check", action="append", default=[], help="an intake check made")
    taken.add_argument("--exception", default="", help="an exception to the checks")
    taken.add_argument("--authorized-by", default="", help="who authorized the exception")
    taken.add_argument("--dry-run", action="store_true", help="print the items, write nothing")
    receipted = verbs.add_parser("receipts", help="list the receipts")
    receipted.add_argument("--reference", help="list one receipt's files")
    transferred = verbs.add_parser("show", help="show one transfer")
    transferred.add_argument("reference", help="the transfer's reference")
    return {
        "request": "cmkit.transfer.handlers:request",
        "approve": "cmkit.transfer.handlers:approve",
        "receive": "cmkit.transfer.handlers:receive",
        "list": "cmkit.transfer.handlers:list_transfers",
        "receipt": "cmkit.transfer.handlers:receipt",
        "receipts": "cmkit.transfer.handlers:receipts",
        "show": "cmkit.transfer.handlers:show",
    }
