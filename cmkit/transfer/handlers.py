"""Run the transfer verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse

from cmkit import api
from cmkit.transfer import command as transfer_command


def request(args: argparse.Namespace) -> tuple[int, str]:
    """Request a transfer of a folder's files."""
    facts = {
        name: getattr(args, name)
        for name in ("direction", "requester", "reviewer", "media", "classification")
    }
    return transfer_command.requests(
        api.settings_of(args), args.folder, facts, args.dry_run, args.json
    )


def approve(args: argparse.Namespace) -> tuple[int, str]:
    """Approve a requested transfer."""
    return transfer_command.approves(
        api.settings_of(args), args.reference, args.agent, args.dry_run
    )


def receive(args: argparse.Namespace) -> tuple[int, str]:
    """Check the items on arrival."""
    return transfer_command.receives(
        api.settings_of(args), args.manifest, args.folder, args.dry_run, args.json, args.received_by
    )


def list_transfers(args: argparse.Namespace) -> tuple[int, str]:
    """List the transfers."""
    return transfer_command.lists(api.settings_of(args), args.json)


def receipt(args: argparse.Namespace) -> tuple[int, str]:
    """Record a receipt of software."""
    facts = {
        "sender": args.sender,
        "received_by": args.received_by,
        "accepted_against": args.accepted_against,
        "checks": args.check,
        "exception": args.exception,
        "authorized_by": args.authorized_by,
    }
    return transfer_command.receipt(
        api.settings_of(args), args.folder, facts, args.dry_run, args.json
    )


def receipts(args: argparse.Namespace) -> tuple[int, str]:
    """List the receipts."""
    return transfer_command.received(api.settings_of(args), args.reference, args.json)


def show(args: argparse.Namespace) -> tuple[int, str]:
    """Show one transfer."""
    return transfer_command.shows(api.settings_of(args), args.reference, args.json)
