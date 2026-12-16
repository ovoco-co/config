"""The record of transfers: request, approve, receive, list, and show."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import output
from cmkit import settings as settings_module
from cmkit.database import records
from cmkit.database.transfers import Transfer, TransferItem
from cmkit.errors import Failure
from cmkit.transfer import manifest

COLUMNS = [
    "Transfer",
    "Direction",
    "Requester",
    "Reviewer",
    "Agent",
    "Media",
    "Classification",
    "Items",
    "State",
    "Result",
    "Requested at",
]
FACTS = ("direction", "requester", "reviewer", "media", "classification")
APPROVAL = ("approved_by", "approved_at")
ACCOUNTS = ("requested_account", "approved_account")


class Refused(Failure):
    """The transfer command cannot go on; the message says why."""


@dataclass
class Requested:
    """A transfer as requested: its reference, its items, and its manifest file."""

    reference: str
    items: list[dict[str, Any]]
    manifest: Path


@dataclass
class Received:
    """A transfer as checked on arrival: its reference, its rows, and its result."""

    reference: str
    rows: list[dict[str, Any]]
    result: str


@dataclass
class Shown:
    """One transfer's facts and its items."""

    facts: dict[str, Any]
    items: list[dict[str, Any]] = field(default_factory=list)


def _same(first: str, second: str) -> bool:
    return first.strip().casefold() == second.strip().casefold()


def request(
    settings: settings_module.Settings,
    folder: Path,
    facts: dict[str, str],
    at: str,
    dry_run: bool,
) -> Requested:
    """Record a transfer of the folder's files and write its manifest.

    Outcomes: recorded as requested with the next reference of this network, with the account
    that ran the command; Refused when the reviewer is the requester; NoItems for a missing or
    empty folder.
    """
    if _same(facts["reviewer"], facts["requester"]):
        raise Refused("The reviewer cannot be the requester")
    requested_account = account.signed_in()
    found = manifest.items(folder)
    session = records.current()
    reference = f"{settings.network}-{session.transfers.count_on(settings.network) + 1}"
    path = settings.output_folder / "transfers" / f"transfer-{reference}.json"
    if path.exists():
        raise Refused(
            f"{path} is there already; the CM database is older than its files, so restore"
            " it or move the file away"
        )
    if dry_run:
        return Requested(reference, found, path)
    session.transfers.put(
        Transfer(
            reference,
            "requested",
            network=settings.network,
            **{name: facts[name] for name in FACTS},
            requested_at=at,
            manifest=output.shown(path, settings.folder),
            requested_account=requested_account,
            items=[TransferItem(i["path"], i["size"], i["sha256"]) for i in found],
        )
    )
    body = {
        "reference": reference,
        "workspace": settings.name,
        "network": settings.network,
        **{name: facts[name] for name in FACTS},
        "requested_at": at,
        "requested_account": requested_account,
        "approved_by": None,
        "approved_at": None,
        "approved_account": None,
        "items": found,
    }
    output.folder(path.parent)
    path.write_text(json.dumps(body, indent=2), encoding="utf-8", newline="\n")
    session.commit()
    return Requested(reference, found, path)


def _read(path: Path) -> dict[str, Any]:
    """Return the manifest in the file; Refused for a file that is not a whole manifest."""
    if not path.is_file():
        raise Refused(f"No file: {path}")
    try:
        body = json.loads(path.read_text())
    except ValueError:
        body = None
    if not isinstance(body, dict) or not _whole(body):
        raise Refused(f"{path} is not a transfer manifest")
    return body


def _whole(body: dict[str, Any]) -> bool:
    texts = ("reference", "network", *FACTS, "requested_at")
    if not all(isinstance(body.get(name), str) and body[name].strip() for name in texts):
        return False
    if not all(
        body.get(name) is None or isinstance(body[name], str) for name in (*APPROVAL, *ACCOUNTS)
    ):
        return False
    items = body.get("items")
    if not isinstance(items, list):
        return False
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            return False
        size = item.get("size")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            return False
        if not isinstance(item.get("sha256"), str):
            return False
    paths = [item["path"] for item in items]
    return len(paths) == len(set(paths))


def approve(
    settings: settings_module.Settings, reference: str, agent: str, at: str, dry_run: bool
) -> Path:
    """Approve a requested transfer's batch and write the approval into its manifest.

    Outcomes: approved, with the account that ran the command; Refused when that account is
    the one that requested the transfer, whatever names were typed.
    """
    approved_account = account.signed_in()
    session = records.current()
    held = session.transfers.get(reference)
    if held is None:
        raise Refused(f"Transfer {reference} is not in the CM database")
    if held.state != "requested":
        raise Refused(f"Transfer {reference} is {held.state}, not requested")
    if held.requested_account and _same(held.requested_account, approved_account):
        raise Refused(
            f"Account {approved_account} requested transfer {reference}; another account"
            " approves it"
        )
    path = settings.folder / str(held.manifest)
    body = _read(path)
    if dry_run:
        return path
    held.agent, held.approved_at, held.approved_account = agent, at, approved_account
    held.state = "approved"
    session.transfers.put(held)
    approval = {"approved_by": agent, "approved_at": at, "approved_account": approved_account}
    path.write_text(
        json.dumps(dict(body, **approval), indent=2),
        encoding="utf-8",
        newline="\n",
    )
    session.commit()
    return path


def receive(
    settings: settings_module.Settings,
    manifest_file: Path,
    folder: Path,
    at: str,
    dry_run: bool,
    received_by: str = "",
) -> Received:
    """Check the arrived items against the manifest and record the transfer with both hashes.

    Outcomes: intact, when each item arrived with its hash and no other file did; differs
    otherwise; Refused for a file that is no manifest or a manifest with no approval.
    """
    body = _read(manifest_file)
    reference = str(body["reference"])
    if not body.get("approved_by"):
        raise Refused(f"Transfer {reference} has no approval")
    if not folder.is_dir():
        raise Refused(f"No folder: {folder}")
    rows = manifest.compare(body["items"], folder, ignore={manifest_file.name})
    result = "intact" if all(r["Result"] == "intact" for r in rows) else "differs"
    if dry_run:
        return Received(reference, rows, result)
    session = records.current()
    session.transfers.put(
        Transfer(
            reference,
            "received",
            network=body.get("network"),
            **{name: body.get(name) for name in FACTS},
            requested_at=body.get("requested_at"),
            agent=body.get("approved_by"),
            approved_at=body.get("approved_at"),
            received_at=at,
            result=result,
            manifest=str(manifest_file.resolve()),
            received_by=received_by or None,
            requested_account=body.get("requested_account"),
            approved_account=body.get("approved_account"),
            received_account=account.signed_in(),
            items=[
                TransferItem(r["Item"], r["Size"], r["Hash before"], r["Hash after"], r["Result"])
                for r in rows
            ],
        )
    )
    session.commit()
    return Received(reference, rows, result)


def rows() -> list[dict[str, Any]]:
    """Return the transfers, newest request first."""
    found = [
        (
            t.reference,
            t.direction,
            t.requester,
            t.reviewer,
            t.agent,
            t.media,
            t.classification,
            sum(1 for i in t.items if i.sha256),
            t.state,
            t.result,
            t.requested_at,
        )
        for t in records.current().transfers.listed()
    ]
    return [
        dict(zip(COLUMNS, (v if v is not None else "" for v in row), strict=True)) for row in found
    ]


def show(reference: str) -> Shown:
    """Return one transfer's facts and its items with their hashes; Refused when unknown."""
    held = records.current().transfers.get(reference)
    if held is None:
        raise Refused(f"Transfer {reference} is not in the CM database")
    row = tuple(
        getattr(held, name)
        for name in (
            "reference",
            "network",
            "direction",
            "requester",
            "reviewer",
            "media",
            "classification",
            "requested_at",
            "agent",
            "approved_at",
            "received_at",
            "received_by",
            "state",
            "result",
            "manifest",
            "requested_account",
            "approved_account",
            "received_account",
        )
    )
    # the items listed in the manifest first, then any that arrived unlisted, each by path
    items = [
        (i.path, i.size, i.sha256, i.arrived_sha256, i.result)
        for i in sorted(held.items, key=lambda i: (not i.sha256, i.path))
    ]
    names = (
        "Transfer",
        "Network",
        "Direction",
        "Requester",
        "Reviewer",
        "Media",
        "Classification",
        "Requested at",
        "Agent",
        "Approved at",
        "Received at",
        "Received by",
        "State",
        "Result",
        "Manifest",
        "Requested account",
        "Approved account",
        "Received account",
    )
    facts = dict(zip(names, (v if v is not None else "" for v in row), strict=True))
    return Shown(
        facts,
        [
            dict(zip(manifest.COLUMNS, (v if v is not None else "" for v in item), strict=True))
            for item in items
        ],
    )
