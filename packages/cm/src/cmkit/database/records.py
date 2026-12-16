"""The records session: the repositories a command reads and writes, chosen by the composition root.

Code that needs records asks `current()` for the session and takes a repository from it, such
as `current().acceptances`. It never opens a connection. Which records it gets is the
composition root's choice, made once per command:
- `cli.main` sets a `SqlServerRecords` for the workspace, which opens the CM database on first
  use, so a command that reads no records never connects;
- a build's gate sets the decisions file's records (`governance/decisions_file.py`);
- tests set fakes (`tests/fakes/records.py`).

Code that changes records calls `commit()` when its work is whole. Whatever isn't committed is
rolled back when the session ends. This is the unit-of-work pattern, held in a context variable
the way SQLAlchemy's scoped session is commonly used, so the dozen functions between the
command and the repository don't each pass it along.
"""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit import scope as scope_module
from cmkit.database.acceptances import Acceptances, SqlServerAcceptances
from cmkit.database.closed_releases import ClosedReleases, SqlServerClosedReleases
from cmkit.database.cmdb import Cmdb, SqlServerCmdb
from cmkit.database.code import Code, CollectionsCode, ScopedCode
from cmkit.database.code_sqlserver import SqlServerCode
from cmkit.database.commit_flags import CommitFlags, SqlServerCommitFlags
from cmkit.database.controls import Controls, SqlServerControls
from cmkit.database.document_checksums import DocumentChecksums, SqlServerDocumentChecksums
from cmkit.database.excerpt_marks import ExcerptMarks, SqlServerExcerptMarks, collection_of
from cmkit.database.fact_rows import FactRows, ScopedFactRows, SqlServerFactRows
from cmkit.database.findings import Findings, SqlServerFindings
from cmkit.database.load_runs import LoadRuns, SqlServerLoadRuns
from cmkit.database.problem_declarations import (
    ProblemDeclarations,
    SqlServerProblemDeclarations,
)
from cmkit.database.release_decisions import ReleaseDecisions, SqlServerReleaseDecisions
from cmkit.database.tags import Tags
from cmkit.database.tags_sqlserver import SqlServerTags
from cmkit.database.transfers import Receipts, SqlServerReceipts, SqlServerTransfers, Transfers
from cmkit.database.unit import SqlServerUnitOfWork
from cmkit.database.work_items import CollectionsWorkItems, ScopedWorkItems, WorkItems
from cmkit.database.work_items_sqlserver import SqlServerWorkItems
from cmkit.errors import Failure


class Records(Protocol):
    """The repositories of one command, and the commit of its changes."""

    @property
    def acceptances(self) -> Acceptances:
        """Return the acceptances."""
        ...

    @property
    def controls(self) -> Controls:
        """Return the control days."""
        ...

    @property
    def closed_releases(self) -> ClosedReleases:
        """Return the closed releases."""
        ...

    @property
    def findings(self) -> Findings:
        """Return the findings of release audits."""
        ...

    @property
    def commit_flags(self) -> CommitFlags:
        """Return the commit flags."""
        ...

    @property
    def release_decisions(self) -> ReleaseDecisions:
        """Return the release decisions."""
        ...

    @property
    def problem_declarations(self) -> ProblemDeclarations:
        """Return the releases' problem declarations."""
        ...

    @property
    def transfers(self) -> Transfers:
        """Return the transfers between networks."""
        ...

    @property
    def receipts(self) -> Receipts:
        """Return the receipts of software."""
        ...

    @property
    def excerpt_marks(self) -> ExcerptMarks:
        """Return the components marked as not affected by a change."""
        ...

    @property
    def cmdb(self) -> Cmdb:
        """Return the CMDB's sheets, read from its records."""
        ...

    @property
    def document_checksums(self) -> DocumentChecksums:
        """Return the checksums of the registered document revisions."""
        ...

    @property
    def work_items(self) -> WorkItems:
        """Return the work item facts of the settings' collection."""
        ...

    @property
    def load_runs(self) -> LoadRuns:
        """Return the runs of the loaders whose facts are in the CM database."""
        ...

    @property
    def code(self) -> Code:
        """Return the code facts of the settings' collection."""
        ...

    @property
    def tags(self) -> Tags:
        """Return the tag facts of the settings' collection and repositories."""
        ...

    def code_in(self, collection: str) -> Code:
        """Return the code facts of one collection, which a load of its repositories writes."""
        ...

    def work_items_in(self, collection: str) -> WorkItems:
        """Return the work item facts of one collection, which a load of its project writes."""
        ...

    @property
    def facts(self) -> FactRows:
        """Return the workspace's other facts, by record type."""
        ...

    def commit(self) -> None:
        """Keep every change made through the repositories so far."""
        ...

    def rollback(self) -> None:
        """Undo every change made since the last commit, where the records can.

        A dry run writes, counts, then rolls back. Memory can't undo: a build's dry run keeps
        what it wrote for the rest of its run.
        """
        ...


class NoRecords(Failure):
    """A command reached for records where the composition root set none."""


_CURRENT: ContextVar[Records | None] = ContextVar("cm_records", default=None)


def current() -> Records:
    """Return the records the composition root set for this command."""
    found = _CURRENT.get()
    if found is None:
        raise NoRecords("This command has no records; it reads none from the CM database")
    return found


@contextmanager
def using(records: Records) -> Iterator[Records]:
    """Make the records the current ones for the block, and close them after it, if they close."""
    token = _CURRENT.set(records)
    try:
        yield records
    finally:
        _CURRENT.reset(token)
        close = getattr(records, "close", None)
        if callable(close):
            close()


def instead(records: Records) -> None:
    """Make other records the current ones for the rest of the command.

    Only the composition root's own steps call this, such as a build's gate once it has read
    the decisions file. The composition root's `using` restores the earlier records when the
    command ends.
    """
    _CURRENT.set(records)


class Place(Protocol):
    """The settings a SQL Server session needs: the CM database's name and its server."""

    @property
    def cm_database_place(self) -> sqlserver.Place:
        """Return the CM database's server and sign-in."""
        ...

    def require_cm_database(self) -> str:
        """Return the CM database's name, or raise naming the missing setting."""
        ...

    @property
    def folder(self) -> Path:
        """Return the workspace folder, whose cmdb section names the CMDB's model."""
        ...

    @property
    def name(self) -> str:
        """Return the workspace's name, whose load runs these are."""
        ...

    def require_work_tracking(self) -> tuple[str, str]:
        """Return the collection and the project, or raise naming the missing setting."""
        ...

    def repositories(self) -> list[tuple[str, str]]:
        """Return each repository the workspace reads, with its integration branch."""
        ...

    def server_of(self, repository: str | None = None) -> tuple[str, str]:
        """Return a repository's collection and token variable, the app's where it has none."""
        ...


class SqlServerRecords:
    """The records in the CM database, opened on the first repository a command asks for."""

    def __init__(self, settings: Callable[[], Place]) -> None:
        """Keep the way to the settings; nothing is read or opened yet."""
        self._settings = settings
        self._unit: SqlServerUnitOfWork | None = None
        self._acceptances: SqlServerAcceptances | None = None
        self._controls: SqlServerControls | None = None
        self._closed: SqlServerClosedReleases | None = None
        self._findings: SqlServerFindings | None = None
        self._flags: SqlServerCommitFlags | None = None
        self._decisions: SqlServerReleaseDecisions | None = None
        self._declarations: SqlServerProblemDeclarations | None = None
        self._transfers: SqlServerTransfers | None = None
        self._receipts: SqlServerReceipts | None = None
        self._marks: SqlServerExcerptMarks | None = None
        self._cmdb: SqlServerCmdb | None = None
        self._checksums: SqlServerDocumentChecksums | None = None
        self._work_items: WorkItems | None = None
        self._load_runs: SqlServerLoadRuns | None = None
        self._code: Code | None = None

    def _connection(self) -> Any:
        if self._unit is None:
            found = self._settings()
            name = found.require_cm_database()
            place = found.cm_database_place

            def opener() -> Any:
                return sqlserver.connect(place, name, os.environ, autocommit=False)

            self._unit = SqlServerUnitOfWork(opener)
            self._unit.__enter__()
        return self._unit.connection

    @property
    def acceptances(self) -> SqlServerAcceptances:
        """Return the acceptances, opening the CM database if this is the first use."""
        if self._acceptances is None:
            self._acceptances = SqlServerAcceptances(self._connection())
        return self._acceptances

    @property
    def controls(self) -> SqlServerControls:
        """Return the control days, opening the CM database if this is the first use."""
        if self._controls is None:
            self._controls = SqlServerControls(self._connection())
        return self._controls

    @property
    def closed_releases(self) -> SqlServerClosedReleases:
        """Return the closed releases, opening the CM database if this is the first use."""
        if self._closed is None:
            self._closed = SqlServerClosedReleases(self._connection())
        return self._closed

    @property
    def findings(self) -> SqlServerFindings:
        """Return the findings, opening the CM database if this is the first use."""
        if self._findings is None:
            self._findings = SqlServerFindings(self._connection())
        return self._findings

    @property
    def commit_flags(self) -> SqlServerCommitFlags:
        """Return the commit flags, opening the CM database if this is the first use."""
        if self._flags is None:
            self._flags = SqlServerCommitFlags(self._connection())
        return self._flags

    @property
    def release_decisions(self) -> SqlServerReleaseDecisions:
        """Return the release decisions, opening the CM database if this is the first use."""
        if self._decisions is None:
            self._decisions = SqlServerReleaseDecisions(self._connection())
        return self._decisions

    @property
    def problem_declarations(self) -> SqlServerProblemDeclarations:
        """Return the problem declarations, opening the CM database if this is the first use."""
        if self._declarations is None:
            self._declarations = SqlServerProblemDeclarations(self._connection())
        return self._declarations

    @property
    def transfers(self) -> SqlServerTransfers:
        """Return the transfers, opening the CM database if this is the first use."""
        if self._transfers is None:
            self._transfers = SqlServerTransfers(self._connection())
        return self._transfers

    @property
    def receipts(self) -> SqlServerReceipts:
        """Return the receipts, opening the CM database if this is the first use."""
        if self._receipts is None:
            self._receipts = SqlServerReceipts(self._connection())
        return self._receipts

    @property
    def excerpt_marks(self) -> SqlServerExcerptMarks:
        """Return the excerpt marks, opening the CM database if this is the first use."""
        if self._marks is None:
            self._marks = SqlServerExcerptMarks(self._connection())
        return self._marks

    @property
    def cmdb(self) -> SqlServerCmdb:
        """Return the CMDB's sheets, opening the CM database if this is the first use."""
        if self._cmdb is None:
            self._cmdb = SqlServerCmdb(self._connection(), self._settings().folder)
        return self._cmdb

    @property
    def document_checksums(self) -> SqlServerDocumentChecksums:
        """Return the document checksums, opening the CM database if this is the first use."""
        if self._checksums is None:
            self._checksums = SqlServerDocumentChecksums(self._connection())
        return self._checksums

    @property
    def work_items(self) -> WorkItems:
        """Return the work item facts, opening the CM database if this is the first use.

        Outcomes: shown for the project a command's --project chose.
        """
        if self._work_items is None:
            found = self._settings()
            collections = dict.fromkeys(
                collection_of(found.server_of(name)[0]) for name, _ in found.repositories()
            ) or {collection_of(found.require_work_tracking()[0]): None}
            parts: list[WorkItems] = [
                SqlServerWorkItems(self._connection(), c) for c in collections
            ]
            self._work_items = parts[0] if len(parts) == 1 else CollectionsWorkItems(parts)
        scope = scope_module.chosen_scope()
        return ScopedWorkItems(self._work_items, scope.project) if scope else self._work_items

    @property
    def code(self) -> Code:
        """Return the code facts, opening the CM database if this is the first use.

        Outcomes: shown for the repositories a command's --project chose.
        """
        if self._code is None:
            found = self._settings()
            collections = dict.fromkeys(
                collection_of(found.server_of(name)[0]) for name, _ in found.repositories()
            ) or {collection_of(found.require_work_tracking()[0]): None}
            parts: list[Code] = [SqlServerCode(self._connection(), c) for c in collections]
            self._code = parts[0] if len(parts) == 1 else CollectionsCode(parts)
        scope = scope_module.chosen_scope()
        return ScopedCode(self._code, scope.repositories) if scope else self._code

    def code_in(self, collection: str) -> Code:
        """Return the code facts of one collection, which a load of its repositories writes."""
        return SqlServerCode(self._connection(), collection)

    def work_items_in(self, collection: str) -> WorkItems:
        """Return the work item facts of one collection, which a load of its project writes."""
        return SqlServerWorkItems(self._connection(), collection)

    @property
    def tags(self) -> Tags:
        """Return the tag facts, for the workspace's repositories or the project's chosen."""
        found = self._settings()
        scope = scope_module.chosen_scope()
        names = scope.repositories if scope else tuple(r for r, _ in found.repositories())
        collection = collection_of(found.require_work_tracking()[0])
        return SqlServerTags(self._connection(), collection, names)

    @property
    def facts(self) -> FactRows:
        """Return the workspace's other facts, opening the CM database if this is the first use.

        Outcomes: shown for the repositories a command's --project chose.
        """
        found = SqlServerFactRows(self._connection(), self._settings().name)
        scope = scope_module.chosen_scope()
        if scope is None:
            return found
        return ScopedFactRows(found, scope.repositories, lambda: {t.name for t in self.tags.tags()})

    @property
    def load_runs(self) -> SqlServerLoadRuns:
        """Return the load runs, opening the CM database if this is the first use."""
        if self._load_runs is None:
            self._load_runs = SqlServerLoadRuns(self._connection(), self._settings().name)
        return self._load_runs

    def commit(self) -> None:
        """Commit what the command changed, if it opened the database at all."""
        if self._unit is not None:
            self._unit.commit()

    def rollback(self) -> None:
        """Undo what the command changed since its last commit."""
        if self._unit is not None:
            self._unit.rollback()

    def close(self) -> None:
        """Roll back what wasn't committed, and close the connection."""
        if self._unit is not None:
            self._unit.__exit__(None, None, None)
            self._unit = None
            self._acceptances = None
            self._controls = None
            self._closed = None
            self._findings = None
            self._flags = None
            self._decisions = None
            self._declarations = None
            self._transfers = None
            self._receipts = None
            self._marks = None
            self._cmdb = None
            self._checksums = None
            self._work_items = None
            self._load_runs = None
            self._code = None
