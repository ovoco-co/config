"""Acceptances: the port, its records, the rule of which are in effect, and the SQL Server adapter.

An acceptance is a person's decision to let commits the gate flags pass, for a reason, with an
owner and a corrective action due on a day; or to let the gate report without stopping until a
day (a period). Governance proposes, decides, reschedules, closes and withdraws them, and the
change listing and the gate read which commits they cover.

The port is here, in the lowest layer, because both `change` and `governance` read it.
Its adapters:
- `SqlServerAcceptances`, below, over a unit of work's connection;
- a fake in `tests/fakes/acceptances.py`, held to the same contract tests;
- in a build, an adapter over the decisions file (Phase 9, step 2a-iii).
"""

from collections.abc import Iterable
from dataclasses import dataclass, field, fields
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert

APPROVED, CLOSED = "approved", "closed"
IN_EFFECT = (APPROVED, CLOSED)
TIMES = ("proposed_at", "decided_at", "withdrawn_at", "closed_at")
DAYS = ("until", "due")


@dataclass
class Covered:
    """One commit an acceptance covers: its id, its status when proposed, and its approval."""

    commit_id: str
    status: str = ""
    reason: str = ""
    accepted_by: str | None = None
    accepted_at: str | None = None
    accepted_account: str | None = None


@dataclass
class Acceptance:
    """One acceptance on a repository's branch, with every field the record keeps."""

    repository: str
    branch: str
    acceptance_id: str
    classification: str = ""
    description: str = ""
    justification: str = ""
    effectivity: str = ""
    until: str | None = None
    limitations: str = ""
    cause: str = ""
    action: str = ""
    owner: str = ""
    due: str | None = None
    closure: str = ""
    proposed_by: str | None = None
    proposed_at: str | None = None
    evidence: str = ""
    disposition: str = ""
    decided_by: str | None = None
    decided_at: str | None = None
    decision_reason: str | None = None
    withdrawn_by: str | None = None
    withdrawn_at: str | None = None
    closed_by: str | None = None
    closed_at: str | None = None
    closed_reason: str | None = None
    due_note: str | None = None
    proposed_account: str | None = None
    decided_account: str | None = None
    withdrawn_account: str | None = None
    closed_account: str | None = None
    commits: list[Covered] = field(default_factory=list)


COLUMNS = tuple(f.name for f in fields(Acceptance) if f.name != "commits")
COVERED = tuple(f.name for f in fields(Covered))


class Acceptances(Protocol):
    """What governance and the change listing need of the acceptances."""

    def next_id(self) -> str:
        """Return the identifier the next acceptance takes: A- and one more than the highest."""
        ...

    def on_branch(self, repository: str, branch: str) -> list[Acceptance]:
        """Return the branch's acceptances, each with its commits, by identifier."""
        ...

    def get(self, repository: str, branch: str, acceptance_id: str) -> Acceptance | None:
        """Return one acceptance with its commits, or None."""
        ...

    def add(self, acceptance: Acceptance) -> None:
        """Keep a new acceptance and its commits."""
        ...

    def update(self, acceptance: Acceptance) -> None:
        """Keep an acceptance's changed fields and its commits' approvals."""
        ...


def number(acceptance_id: str) -> int:
    """Return the number of an identifier such as A-12."""
    return int(acceptance_id[2:])


def in_effect(acceptances: Iterable[Acceptance]) -> dict[str, str]:
    """Return each commit an acceptance in effect covers, with that acceptance's identifier.

    In effect means approved or closed, and not withdrawn. This is the rule the gate and the
    change listing read, kept here once, as plain Python.
    """
    found: dict[str, str] = {}
    for held in sorted(acceptances, key=lambda a: number(a.acceptance_id)):
        if held.disposition in IN_EFFECT and not held.withdrawn_at:
            found |= {c.commit_id: held.acceptance_id for c in held.commits}
    return found


def _to_row(acceptance: Acceptance) -> tuple[Any, ...]:
    values = []
    for name in COLUMNS:
        value = getattr(acceptance, name)
        if name in TIMES:
            value = convert.to_time(value)
        elif name in DAYS:
            value = convert.to_day(value)
        values.append(value)
    return tuple(values)


def _from_row(row: tuple[Any, ...]) -> Acceptance:
    values: dict[str, Any] = dict(zip(COLUMNS, row, strict=True))
    for name in TIMES:
        values[name] = convert.from_time(values[name])
    for name in DAYS:
        values[name] = convert.from_day(values[name])
    kept: dict[str, Any] = {k: ("" if v is None and _is_text(k) else v) for k, v in values.items()}
    return Acceptance(**kept)


def _is_text(name: str) -> bool:
    """Return whether a field's default is text, so a NULL from the database reads as ''."""
    return next(f for f in fields(Acceptance) if f.name == name).default == ""


class SqlServerAcceptances:
    """The acceptances in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def next_id(self) -> str:
        """Return the identifier the next acceptance takes."""
        held = sqlserver.query(
            self._connection, "SELECT [acceptance_id] FROM [records].[acceptance];"
        )
        return f"A-{max((number(str(r[0])) for r in held), default=0) + 1}"

    def _commits(self, repository: str, branch: str, acceptance_id: str) -> list[Covered]:
        listed = ", ".join(f"[{c}]" for c in COVERED)
        rows = sqlserver.query(
            self._connection,
            f"SELECT {listed} FROM [records].[commit_acceptance] WHERE [repository] = %s"
            " AND [branch] = %s AND [acceptance_id] = %s ORDER BY [commit_id];",
            (repository, branch, acceptance_id),
        )
        found = []
        for row in rows:
            values = dict(zip(COVERED, row, strict=True))
            values["accepted_at"] = convert.from_time(values["accepted_at"])
            values["status"] = values["status"] or ""
            values["reason"] = values["reason"] or ""
            found.append(Covered(**values))
        return found

    def _read(self, where: str, values: tuple[Any, ...]) -> list[Acceptance]:
        listed = ", ".join(f"[{c}]" for c in COLUMNS)
        found = [
            _from_row(row)
            for row in sqlserver.query(
                self._connection,
                f"SELECT {listed} FROM [records].[acceptance] WHERE {where};",
                values,
            )
        ]
        for held in found:
            held.commits = self._commits(held.repository, held.branch, held.acceptance_id)
        return sorted(found, key=lambda a: number(a.acceptance_id))

    def on_branch(self, repository: str, branch: str) -> list[Acceptance]:
        """Return the branch's acceptances, each with its commits, by identifier."""
        return self._read("[repository] = %s AND [branch] = %s", (repository, branch))

    def get(self, repository: str, branch: str, acceptance_id: str) -> Acceptance | None:
        """Return one acceptance with its commits, or None."""
        found = self._read(
            "[repository] = %s AND [branch] = %s AND [acceptance_id] = %s",
            (repository, branch, acceptance_id),
        )
        return found[0] if found else None

    def add(self, acceptance: Acceptance) -> None:
        """Keep a new acceptance and its commits."""
        listed = ", ".join(f"[{c}]" for c in COLUMNS)
        sqlserver.execute(
            self._connection,
            f"INSERT INTO [records].[acceptance] ({listed})"
            f" VALUES ({', '.join(['%s'] * len(COLUMNS))});",
            _to_row(acceptance),
        )
        for covered in acceptance.commits:
            sqlserver.execute(
                self._connection,
                "INSERT INTO [records].[commit_acceptance] ([repository], [branch],"
                " [acceptance_id], [commit_id], [status], [reason], [accepted_by],"
                " [accepted_at], [accepted_account]) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);",
                (
                    acceptance.repository,
                    acceptance.branch,
                    acceptance.acceptance_id,
                    covered.commit_id,
                    covered.status,
                    covered.reason,
                    covered.accepted_by,
                    convert.to_time(covered.accepted_at),
                    covered.accepted_account,
                ),
            )

    def update(self, acceptance: Acceptance) -> None:
        """Keep an acceptance's changed fields and its commits' approvals."""
        keys = ("repository", "branch", "acceptance_id")
        changed = [c for c in COLUMNS if c not in keys]
        row = dict(zip(COLUMNS, _to_row(acceptance), strict=True))
        sqlserver.execute(
            self._connection,
            f"UPDATE [records].[acceptance] SET {', '.join(f'[{c}] = %s' for c in changed)}"
            " WHERE [repository] = %s AND [branch] = %s AND [acceptance_id] = %s;",
            (*(row[c] for c in changed), *(row[k] for k in keys)),
        )
        for covered in acceptance.commits:
            sqlserver.execute(
                self._connection,
                "UPDATE [records].[commit_acceptance] SET [accepted_by] = %s, [accepted_at] = %s,"
                " [accepted_account] = %s WHERE [repository] = %s AND [branch] = %s"
                " AND [acceptance_id] = %s AND [commit_id] = %s;",
                (
                    covered.accepted_by,
                    convert.to_time(covered.accepted_at),
                    covered.accepted_account,
                    acceptance.repository,
                    acceptance.branch,
                    acceptance.acceptance_id,
                    covered.commit_id,
                ),
            )
