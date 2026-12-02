"""The record of transfers: request, approve, receive, list, and show."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import output
from cmkit import settings as settings_module
from cmkit.errors import Failure
from cmkit.store import store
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
    with store.connect(settings.folder) as db:
        db.execute("BEGIN IMMEDIATE")
        count = db.execute(
            "SELECT COUNT(*) FROM transfer WHERE network = ?", (settings.network,)
        ).fetchone()[0]
        reference = f"{settings.network}-{count + 1}"
        path = settings.output_folder / "transfers" / f"transfer-{reference}.json"
        if path.exists():
            db.rollback()
            raise Refused(
                f"{path} is there already; the store is older than its files, so restore"
                " the store or move the file away"
            )
        if dry_run:
            db.rollback()
            return Requested(reference, found, path)
        db.execute(
            "INSERT INTO transfer VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                reference,
                settings.network,
                *(facts[name] for name in FACTS),
                at,
                None,
                None,
                None,
                "requested",
                None,
                output.shown(path, settings.folder),
                None,
                requested_account,
                None,
                None,
            ),
        )
        db.executemany(
            "INSERT INTO transfer_item VALUES (?,?,?,?,?,?)",
            [(reference, i["path"], i["size"], i["sha256"], None, None) for i in found],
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
        db.commit()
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
    with store.connect(settings.folder) as db:
        row = db.execute(
            "SELECT state, manifest, requested_account FROM transfer WHERE reference = ?",
            (reference,),
        ).fetchone()
        if row is None:
            raise Refused(f"Transfer {reference} is not in the store")
        if row[0] != "requested":
            raise Refused(f"Transfer {reference} is {row[0]}, not requested")
        if row[2] and _same(str(row[2]), approved_account):
            raise Refused(
                f"Account {approved_account} requested transfer {reference}; another account"
                " approves it"
            )
        path = settings.folder / str(row[1])
        body = _read(path)
        if dry_run:
            return path
        db.execute(
            "UPDATE transfer SET agent = ?, approved_at = ?, approved_account = ?,"
            " state = 'approved' WHERE reference = ?",
            (agent, at, approved_account, reference),
        )
        approval = {"approved_by": agent, "approved_at": at, "approved_account": approved_account}
        path.write_text(
            json.dumps(dict(body, **approval), indent=2),
            encoding="utf-8",
            newline="\n",
        )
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
    with store.connect(settings.folder) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM transfer WHERE reference = ?", (reference,))
        db.execute("DELETE FROM transfer_item WHERE reference = ?", (reference,))
        db.execute(
            "INSERT INTO transfer VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                reference,
                body.get("network"),
                *(body.get(name) for name in FACTS),
                body.get("requested_at"),
                body.get("approved_by"),
                body.get("approved_at"),
                at,
                "received",
                result,
                str(manifest_file.resolve()),
                received_by or None,
                body.get("requested_account"),
                body.get("approved_account"),
                account.signed_in(),
            ),
        )
        db.executemany(
            "INSERT INTO transfer_item VALUES (?,?,?,?,?,?)",
            [
                (reference, r["Item"], r["Size"], r["Hash before"], r["Hash after"], r["Result"])
                for r in rows
            ],
        )
        db.commit()
    return Received(reference, rows, result)


def rows(folder: Path) -> list[dict[str, Any]]:
    """Return the transfers, newest request first."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT t.reference, t.direction, t.requester, t.reviewer, t.agent, t.media,"
            " t.classification, (SELECT COUNT(*) FROM transfer_item i"
            " WHERE i.reference = t.reference AND i.sha256 != ''), t.state, t.result,"
            " t.requested_at FROM transfer t ORDER BY t.requested_at DESC, t.rowid DESC"
        ).fetchall()
    return [
        dict(zip(COLUMNS, (v if v is not None else "" for v in row), strict=True)) for row in found
    ]


def show(folder: Path, reference: str) -> Shown:
    """Return one transfer's facts and its items with their hashes; Refused when unknown."""
    with store.connect(folder) as db:
        row = db.execute(
            "SELECT reference, network, direction, requester, reviewer, media, classification,"
            " requested_at, agent, approved_at, received_at, received_by, state, result, manifest,"
            " requested_account, approved_account, received_account"
            " FROM transfer WHERE reference = ?",
            (reference,),
        ).fetchone()
        if row is None:
            raise Refused(f"Transfer {reference} is not in the store")
        items = db.execute(
            "SELECT path, size, sha256, arrived_sha256, result FROM transfer_item"
            " WHERE reference = ? ORDER BY sha256 = '', path",
            (reference,),
        ).fetchall()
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
