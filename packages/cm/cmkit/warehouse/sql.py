"""The text of each statement the warehouse's tables are made with, and of the script.

The text is kit-core's one copy, shared with the CMDB.
"""

from kitcore.sqlserver_tables import (
    HEADER,
    READY,
    add_check,
    add_column,
    add_key,
    create_index,
    create_schema,
    create_table,
    describe,
    drop_index,
    drop_table,
    literal,
    qualified,
    quote,
    script,
)

__all__ = [
    "HEADER",
    "READY",
    "add_check",
    "add_column",
    "add_key",
    "create_index",
    "create_schema",
    "create_table",
    "describe",
    "drop_index",
    "drop_table",
    "literal",
    "qualified",
    "quote",
    "script",
]
