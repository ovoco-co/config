"""Run the governance verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
from dataclasses import fields

from cmkit import api
from cmkit.governance import command as governance_command


def _each(args: argparse.Namespace) -> bool:
    """Return whether a reading command reads each repository: no --repository, and several."""
    return not args.repository and len(api.settings_of(args).repositories()) > 1


def findings(args: argparse.Namespace) -> tuple[int, str]:
    """List a release's findings."""
    return governance_command.lists(api.settings_of(args), args.tag, args.since, args.json)


def assign(args: argparse.Namespace) -> tuple[int, str]:
    """Give a finding an owner and a due date."""
    return governance_command.assigns(
        api.settings_of(args), args.tag, args.since, args.commit, args.owner, args.due, args.dry_run
    )


def accept(args: argparse.Namespace) -> tuple[int, str]:
    """Record the acceptance of a finding."""
    return governance_command.accepts(
        api.settings_of(args),
        args.tag,
        args.since,
        args.commit,
        args.by,
        args.reason,
        args.withdraw,
        args.dry_run,
    )


def approvals(args: argparse.Namespace) -> tuple[int, str]:
    """List the approvals the record has."""
    return governance_command.approved(api.settings_of(args), args.kind, args.json)


def control(args: argparse.Namespace) -> tuple[int, str]:
    """Record or print the control change of a repository's integration branch."""
    recording = args.day is not None or args.commit is not None or args.tag is not None
    printing = not recording and not args.withdraw
    if printing and _each(args):
        return governance_command.each_repository(
            api.settings_of(args),
            lambda s: governance_command.controls(
                s, None, args.by, args.reason, args.dry_run, args.json
            ),
            args.json,
        )
    return governance_command.controls(
        api.settings_on(args),
        args.day,
        args.by,
        args.reason,
        args.dry_run,
        args.json,
        args.commit,
        args.tag,
        args.audit or "",
        args.plan or "",
        args.withdraw,
        args.repository,
    )


def settle(args: argparse.Namespace) -> tuple[int, str]:
    """Accept a commit the gate judges in a repository."""
    asked = governance_command.Settle(
        **{f.name: getattr(args, f.name) for f in fields(governance_command.Settle)}
    )
    return governance_command.settles(api.settings_on(args), asked)


def settled(args: argparse.Namespace) -> tuple[int, str]:
    """List the accepted commits on a repository's integration branch."""
    if _each(args):
        return governance_command.each_repository(
            api.settings_of(args), lambda s: governance_command.settled(s, args.json), args.json
        )
    return governance_command.settled(api.settings_on(args), args.json)


def decisions(args: argparse.Namespace) -> tuple[int, str]:
    """Write the decisions of a repository's integration branch to the file a build reads."""
    s = api.settings_on(args)
    return governance_command.decisions(
        s, (s.repository or "") if args.repository else "", args.replace
    )


def close(args: argparse.Namespace) -> tuple[int, str]:
    """Close an audited release as the team's internal baseline."""
    return governance_command.closes(
        api.settings_of(args),
        args.tag,
        args.by,
        args.reason,
        args.classification or "",
        args.withdraw,
        args.dry_run,
        args.repository,
    )


def measures(args: argparse.Namespace) -> tuple[int, str]:
    """Print a release's governance measures, or their trend."""
    return governance_command.measured(api.settings_on(args), args.tag, args.trend, args.json)
