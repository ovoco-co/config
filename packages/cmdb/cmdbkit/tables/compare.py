"""What a database lacks of the model's plan, and where it differs from it.

The comparison is kit-core's one copy, shared with cm-kit's warehouse. The CMDB's schema is
`cm`, and its tables are the ones the model states.
"""

from kitcore import sqlserver_tables
from kitcore.sqlserver_tables import Listing
from kitcore.sqlserver_tables import base as base
from kitcore.sqlserver_tables import phrase as phrase

from cmdbkit.tables.plan import SCHEMA, Plan


def lacking(plan: Plan, listing: Listing) -> list[str]:
    """Return the statements a database lacks, in the order they can run."""
    found: list[str] = sqlserver_tables.statements(plan.tables, listing)
    return found


def differences(plan: Plan, listing: Listing) -> list[str]:
    """Return the columns a database types otherwise, and the tables the model does not state."""
    found: list[str] = sqlserver_tables.differences(plan.tables, listing, SCHEMA, "model")
    return found
