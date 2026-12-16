"""The CMDB's reads of the CM database, behind one protocol: the repository for its writes' plans.

A write's plan (`records.run.prepare`) and the backup guard read four things from the database:
what the `cm` schema has, the rows it holds, its cutover, and its times. `Reads` names them, so
the plan is computed and unit-tested against `MemoryReads` with no server, and `SqlServerReads`
reads them with kit-core's statements, as before (Phase 10, step 10.4b).
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

from cmdbkit.records import held
from cmdbkit.sets import guard
from cmdbkit.tables import listing
from cmdbkit.tables.plan import Plan


class Reads(Protocol):
    """What a write's plan reads from the CM database."""

    def listed(self, schema: str) -> listing.Listing:
        """Return what the database has in one schema."""
        ...

    def held(self, found: Plan) -> held.Held:
        """Return the rows the database holds for the plan's tables."""
        ...

    def cutover(self) -> guard.Cutover | None:
        """Return the database's cutover, or None where none is recorded."""
        ...

    def times(self, found: Plan, database_name: str) -> guard.Times:
        """Return the server's UTC now, the last write, and the last full backup."""
        ...


class SqlServerReads:
    """The reads, on one connection to the CM database."""

    def __init__(self, connection: Any) -> None:
        self.connection = connection

    def listed(self, schema: str) -> listing.Listing:
        """Return what the database has in one schema, from its catalog."""
        found: listing.Listing = listing.read(self.connection, schema)
        return found

    def held(self, found: Plan) -> held.Held:
        """Return the rows the database holds for the plan's tables."""
        return held.read(self.connection, found)

    def cutover(self) -> guard.Cutover | None:
        """Return the database's cutover, from its extended property."""
        return guard.read_cutover(self.connection)

    def times(self, found: Plan, database_name: str) -> guard.Times:
        """Return the server's times, from the tables, the stamp and msdb's backups."""
        return guard.times(self.connection, found, database_name)


@dataclass
class MemoryReads:
    """The reads, from values a test states: the fake for unit tests."""

    listings: dict[str, listing.Listing] = field(default_factory=dict)
    rows: held.Held = field(default_factory=held.Held)
    stated_cutover: guard.Cutover | None = None
    stated_times: guard.Times = field(
        default_factory=lambda: guard.Times(datetime(2026, 1, 1, tzinfo=UTC), None, None)
    )

    def listed(self, schema: str) -> listing.Listing:
        """Return the listing stated for the schema."""
        return self.listings[schema]

    def held(self, found: Plan) -> held.Held:
        """Return the rows stated, whatever the plan."""
        return self.rows

    def cutover(self) -> guard.Cutover | None:
        """Return the cutover stated."""
        return self.stated_cutover

    def times(self, found: Plan, database_name: str) -> guard.Times:
        """Return the times stated."""
        return self.stated_times
