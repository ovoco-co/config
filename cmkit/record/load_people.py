"""The people loader, which reads the accounts in the project's groups and what changed."""

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from kitcore import credentials

from cmkit import output
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.errors import Failure
from cmkit.store import store

__all__ = ["Client", "PeopleReader", "Report", "command", "differences", "load", "text"]

LOADER = "people"


class PeopleReader(Protocol):
    """What the people loader needs from the server."""

    def project_scope(self, project: str) -> tuple[str, str]:
        """Return the project's group scope and the identifier its groups start with."""
        ...

    def groups(self, scope: str) -> list[tuple[str, str, str, tuple[str, ...]]]:
        """Return each group of the scope: its id, descriptor, name, and its own groups."""
        ...

    def group_members(self, ids: list[str]) -> dict[str, tuple[str, ...]]:
        """Return each group's direct members' descriptors by the group's id."""
        ...

    def accounts(self, descriptors: list[str]) -> dict[str, tuple[str, str]]:
        """Return each account's display name and unique name by its descriptor."""
        ...


@dataclass
class Report:
    """What one people load read, and the accounts added, changed, and no longer on the server."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: dict[str, int] = field(default_factory=dict)
    added: list[dict[str, Any]] = field(default_factory=list)
    changed: list[dict[str, Any]] = field(default_factory=list)
    absent: list[dict[str, Any]] = field(default_factory=list)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ordered(names: Any) -> list[str]:
    return sorted(names, key=lambda name: (str(name).casefold(), str(name)))


def differences(
    held_names: dict[str, str],
    held_groups: dict[str, set[str]],
    read_names: dict[str, str],
    read_groups: dict[str, set[str]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the accounts added, changed, and absent, from the store's reading to the server's.

    Outcomes: an account the store lacks is added, with its groups; an account in both whose
    groups or display name differ is changed, with the groups it joined and left and its earlier
    display name where that differs; an account the server no longer gives is absent, with the
    groups the store had; an account that reads the same is in no list.
    """
    added = [
        {
            "unique_name": name,
            "display_name": read_names[name],
            "groups": _ordered(read_groups.get(name, set())),
        }
        for name in _ordered(set(read_names) - set(held_names))
    ]
    changed = []
    for name in _ordered(set(read_names) & set(held_names)):
        before, after = held_groups.get(name, set()), read_groups.get(name, set())
        renamed = held_names[name] != read_names[name]
        if before != after or renamed:
            changed.append(
                {
                    "unique_name": name,
                    "display_name": read_names[name],
                    "was_display_name": held_names[name] if renamed else None,
                    "joined": _ordered(after - before),
                    "left": _ordered(before - after),
                }
            )
    absent = [
        {
            "unique_name": name,
            "display_name": held_names[name],
            "groups": _ordered(held_groups.get(name, set())),
        }
        for name in _ordered(set(held_names) - set(read_names))
    ]
    return added, changed, absent


def _change(found: dict[str, Any]) -> str:
    parts = []
    if found["joined"]:
        parts.append("joined " + ", ".join(found["joined"]))
    if found["left"]:
        parts.append("left " + ", ".join(found["left"]))
    if found["was_display_name"]:
        parts.append(f"display name was {found['was_display_name']}")
    return "; ".join(parts)


def text(report: Report) -> str:
    """Render the report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    lines.append("Read: " + ", ".join(f"{k} {v}" for k, v in report.read.items()))

    def named(found: dict[str, Any], said: str) -> str:
        return f"  {found['unique_name']} ({found['display_name']}): {said}"

    lines.append(f"Added: {len(report.added)}")
    lines += [named(a, ", ".join(a["groups"])) for a in report.added]
    lines.append(f"Changed: {len(report.changed)}")
    lines += [named(c, _change(c)) for c in report.changed]
    lines.append(f"No longer on the server: {len(report.absent)}")
    lines += [named(a, "was in " + ", ".join(a["groups"])) for a in report.absent]
    return "\n".join(lines)


def read(reader: PeopleReader, project: str) -> tuple[int, dict[str, str], dict[str, set[str]]]:
    """Return the count of the project's groups, each account's name, and each account's groups."""
    scope, _ = reader.project_scope(project)
    groups = reader.groups(scope)
    members = reader.group_members([group_id for group_id, _, _, _ in groups])
    wanted = sorted({m for found in members.values() for m in found})
    accounts = reader.accounts(wanted)
    names = {unique: shown for shown, unique in accounts.values()}
    held: dict[str, set[str]] = {unique: set() for unique in names}
    for group_id, _, name, _ in groups:
        for member in members.get(group_id, ()):
            if member in accounts:
                held[accounts[member][1]].add(name)
    return len(groups), names, held


def load(
    settings: settings_module.Settings, reader: PeopleReader, folder: Path, dry_run: bool
) -> Report:
    """Read the accounts in the project's groups, and leave the store with that reading.

    Outcomes: an account the store lacks is written and named added; an account whose groups or
    display name differ is rewritten and named changed; an account in no group of the server is
    named and taken out of the store; a member that is a group is no account; a dry run names
    the same and writes nothing.
    """
    settings.require_work_tracking()
    started = _now()
    groups = 0
    names: dict[str, str] = {}
    held: dict[str, set[str]] = {}
    for project in settings.projects():
        many, found, members = read(reader, project)
        groups += many
        names |= found
        for unique, named in members.items():
            held.setdefault(unique, set()).update(named)
    memberships = sorted((group, unique) for unique, found in held.items() for group in found)
    counted = {"group": groups, "account": len(names), "membership": len(memberships)}
    result = Report(LOADER, started, started, dry_run, read=counted)
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        had_names = dict(db.execute("SELECT unique_name, display_name FROM account").fetchall())
        had_groups: dict[str, set[str]] = {}
        for group, unique in db.execute("SELECT group_name, unique_name FROM group_member"):
            had_groups.setdefault(unique, set()).add(group)
        result.added, result.changed, result.absent = differences(
            had_names, had_groups, names, held
        )
        result.finished = _now()
        if dry_run or not (result.added or result.changed or result.absent):
            db.rollback()
        if dry_run:
            return result
        if result.added or result.changed or result.absent:
            db.execute("DELETE FROM account")
            db.execute("DELETE FROM group_member")
            db.executemany("INSERT INTO account VALUES (?,?)", sorted(names.items()))
            db.executemany("INSERT INTO group_member VALUES (?,?)", memberships)
        counts = {
            "read": result.read,
            "added": len(result.added),
            "changed": len(result.changed),
            "absent": len(result.absent),
        }
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (LOADER, started, result.finished, json.dumps(counts)),
        )
        db.commit()
    return result


def command(settings: settings_module.Settings, dry_run: bool, as_json: bool) -> tuple[int, str]:
    """Run the people load from the command, and exit 0 whatever it names."""
    try:
        collection, _ = settings.require_work_tracking()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = credentials.secret(settings.token_variable)
    if not token:
        raise Failure(credentials.missing(settings.token_variable))
    try:
        if workspace_module.store(settings.folder).is_file():
            store.create(settings.folder)
        result = load(settings, Client(collection, token), settings.folder, dry_run)
    except (
        CredentialRefused,
        Unreachable,
        ServerError,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
    ) as error:
        raise Failure(str(error)) from error
    body = json.dumps(asdict(result), indent=2)
    note = ""
    if not dry_run:
        note = output.keep(settings.output_folder, LOADER, result.started, body)
    return 0, body if as_json else output.with_note(text(result), note)
