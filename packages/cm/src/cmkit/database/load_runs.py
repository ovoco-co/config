"""Load runs: the port, the SQL Server adapter, and the in-memory one.

Each load that writes facts keeps a run: its loader, when it started and finished, and what it
counted. A report reads the latest run's finish as the moment its figures describe. A run is
kept in the same unit of work as the facts it loaded, since the run is what says they're whole,
so a loader's runs are kept where its facts are. The runs are the workspace's own: two teams'
loads of the same kind don't read as one.
"""

import json
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


class LoadRuns(Protocol):
    """The runs of the loaders whose facts are in the CM database."""

    def record(self, loader: str, started: str, finished: str, counts: dict[str, Any]) -> None:
        """Keep a run that wrote."""
        ...

    def latest(self, loader: str) -> str | None:
        """Return the finish of the loader's latest run, or None where it has none."""
        ...

    def counts(self, loader: str) -> dict[str, Any] | None:
        """Return what the loader's latest run counted, or None where it has none."""
        ...


class MemoryLoadRuns:
    """The runs of one command: a build's, and the unit tests'."""

    def __init__(self) -> None:
        """Hold no run yet."""
        self.held: list[tuple[str, str, str, dict[str, Any]]] = []

    def record(self, loader: str, started: str, finished: str, counts: dict[str, Any]) -> None:
        """Keep a run that wrote."""
        self.held.append((loader, started, finished, dict(counts)))

    def latest(self, loader: str) -> str | None:
        """Return the finish of the loader's latest run, or None where it has none."""
        return max((r[2] for r in self.held if r[0] == loader), default=None)

    def counts(self, loader: str) -> dict[str, Any] | None:
        """Return what the loader's latest run counted, or None where it has none."""
        runs = sorted((r for r in self.held if r[0] == loader), key=lambda r: r[2])
        return dict(runs[-1][3]) if runs else None


class SqlServerLoadRuns:
    """The workspace's runs in the CM database's facts schema, over a unit of work's connection."""

    def __init__(self, connection: Any, workspace: str) -> None:
        """Keep the connection and the workspace whose runs these are."""
        self._connection = connection
        self._workspace = workspace

    def record(self, loader: str, started: str, finished: str, counts: dict[str, Any]) -> None:
        """Keep a run that wrote."""
        sqlserver.execute(
            self._connection,
            "INSERT INTO [facts].[load_run] ([workspace], [loader], [started], [finished],"
            " [counts], [dry_run]) VALUES (%s, %s, %s, %s, %s, 0);",
            (
                self._workspace,
                loader,
                convert.to_time(started),
                convert.to_time(finished),
                json.dumps(counts),
            ),
        )

    def _last(self, loader: str) -> tuple[Any, ...] | None:
        rows = sqlserver.query(
            self._connection,
            "SELECT TOP 1 [finished], [counts] FROM [facts].[load_run] WHERE [workspace] = %s"
            " AND [loader] = %s AND [dry_run] = 0 ORDER BY [finished] DESC, [id] DESC;",
            (self._workspace, loader),
        )
        return rows[0] if rows else None

    def latest(self, loader: str) -> str | None:
        """Return the finish of the loader's latest run, or None where it has none."""
        found = self._last(loader)
        return convert.from_instant(found[0]) if found else None

    def counts(self, loader: str) -> dict[str, Any] | None:
        """Return what the loader's latest run counted, or None where it has none."""
        found = self._last(loader)
        return json.loads(found[1]) if found and found[1] else None
