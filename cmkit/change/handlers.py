"""Run the change verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import json

from cmkit import api, settings, table
from cmkit.change import flags as change_flags
from cmkit.change import listing as change_listing
from cmkit.change import show as change_show
from cmkit.store import store


def _change_list_each(s: settings.Settings, as_json: bool) -> tuple[int, str]:
    """List each repository's integration branch, and exit 1 where any has a flagged commit."""
    listed = change_listing.each(s, s.folder)
    code = 1 if any(change_listing.flagged(rows) for _, _, rows in listed) else 0
    with store.connect(s.folder) as db:
        for name, branch, rows in listed:
            line = change_listing.Line(name, branch)
            change_flags.note(db, line, rows, api.now())
    if as_json:
        body = [
            {"Repository": name, "Branch": branch, **row}
            for name, branch, rows in listed
            for row in (change_listing.beside(s, s.folder, rows, name) if rows else [])
        ]
        return code, json.dumps(body, indent=2)
    shown = [
        f"{name} ({branch})\n"
        + (table.render(rows, limits={"Title": 32}) if rows else f"No commits on {branch}")
        for name, branch, rows in listed
    ]
    return code, "\n\n".join(shown)


def list_changes(args: argparse.Namespace) -> tuple[int, str]:
    """List the branch's commits with their status."""
    s = api.settings_of(args)
    if not args.repository and len(s.repositories()) > 1:
        return _change_list_each(s, args.json)
    rows = change_listing.rows(s, s.folder, args.repository)
    code = 1 if change_listing.flagged(rows) else 0
    line = change_listing.line_of(s.as_code(args.repository))
    with store.connect(s.folder) as db:
        change_flags.note(db, line, rows, api.now())
    if args.json:
        return code, json.dumps(change_listing.beside(s, s.folder, rows, args.repository), indent=2)
    return code, table.render(rows, limits={"Title": 32})


def show(args: argparse.Namespace) -> tuple[int, str]:
    """Show one change."""
    s = api.settings_of(args)
    try:
        result = change_show.change(s, s.folder, args.id)
    except change_show.NotAChange as error:
        return 1, str(error)
    if args.json:
        return 0, json.dumps(
            {
                "id": result.id,
                "type": result.kind,
                "title": result.title,
                "state": result.state,
                "pull_requests": [vars(p) for p in result.pull_requests],
                "files": [vars(f) for f in result.files],
                "unread": result.unread,
            },
            indent=2,
        )
    return 0, change_show.text(result)
