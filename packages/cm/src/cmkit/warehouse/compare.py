"""What a database lacks of the warehouse's plan, and where it differs from it.

The comparison is kit-core's one copy, shared with the CMDB. The warehouse's schema is `wh`.
"""

from kitcore import sqlserver_tables
from kitcore.sqlserver_tables import (
    Listing,
    Table,
    base,
    described,
    lacking,
    phrase,
    replaced,
    statements,
)

SCHEMA = "wh"

__all__ = ["base", "described", "differences", "lacking", "phrase", "replaced", "statements"]


def differences(tables: list[Table], listing: Listing) -> list[str]:
    """Return the columns a database types otherwise, and the tables the plan does not state."""
    return sqlserver_tables.differences(tables, listing, SCHEMA)
