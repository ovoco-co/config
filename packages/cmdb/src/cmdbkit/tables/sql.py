"""The text of each statement the Tables module runs or writes into a script.

The text is kit-core's one copy, shared with cm-kit's warehouse.
"""

from kitcore import sqlserver_tables
from kitcore.sqlserver_tables import add_column as add_column
from kitcore.sqlserver_tables import add_key as add_key
from kitcore.sqlserver_tables import create_index as create_index
from kitcore.sqlserver_tables import create_schema as create_schema
from kitcore.sqlserver_tables import create_table as create_table
from kitcore.sqlserver_tables import definition as definition
from kitcore.sqlserver_tables import describe as describe
from kitcore.sqlserver_tables import literal as literal
from kitcore.sqlserver_tables import qualified as qualified

READY = "-- The database is ready. It has every table, key, index, and description the plan states."


def script(statements: list[str]) -> str:
    """Return the statements as a script, each batch ended with GO, or the ready line for none."""
    text: str = sqlserver_tables.script(statements, READY)
    return text
