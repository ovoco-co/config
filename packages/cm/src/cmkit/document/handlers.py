"""Run the document verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse

from cmkit import api
from cmkit.document import run as document_run


def register(args: argparse.Namespace) -> tuple[int, str]:
    """Register approved revisions from a sheet."""
    return document_run.registers(api.settings_of(args), args.file, args.dry_run, args.json)


def reviews(args: argparse.Namespace) -> tuple[int, str]:
    """Load reviews from a sheet."""
    return document_run.reviewed(api.settings_of(args), args.file, args.dry_run, args.json)


def cdrls(args: argparse.Namespace) -> tuple[int, str]:
    """Load the CDRL list."""
    return document_run.listed(api.settings_of(args), args.file, args.dry_run, args.json)


def submissions(args: argparse.Namespace) -> tuple[int, str]:
    """Load the submissions sheet."""
    return document_run.submitted(api.settings_of(args), args.file, args.dry_run, args.json)


def verify(args: argparse.Namespace) -> tuple[int, str]:
    """Check the registered files."""
    return document_run.verifies(api.settings_of(args), args.json)


def list_documents(args: argparse.Namespace) -> tuple[int, str]:
    """List the revisions."""
    return document_run.lists(api.settings_of(args), args.latest, args.json)


def deliveries(args: argparse.Namespace) -> tuple[int, str]:
    """Report the delivery status."""
    return document_run.delivers(api.settings_of(args), args.contract, args.json)


def bundle(args: argparse.Namespace) -> tuple[int, str]:
    """Build a Git bundle of a release tag."""
    return document_run.bundles(api.settings_of(args), args.tag, args.repository, args.dry_run)


def bundles(args: argparse.Namespace) -> tuple[int, str]:
    """List the bundles."""
    return document_run.bundled(api.settings_of(args), args.json)
