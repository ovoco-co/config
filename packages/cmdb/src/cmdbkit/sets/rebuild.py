"""The backup a rebuild takes, its verify, and the drop of the `cm` tables."""

from cmdbkit.names import quote
from cmdbkit.tables.listing import Listing
from cmdbkit.tables.plan import SCHEMA
from cmdbkit.tables.sql import literal


def backup_statements(
    database_name: str, folder: str, stamp: str, separator: str
) -> tuple[str, str, str]:
    """Return the backup file's path, the backup, and the verify that reads it back."""
    path = f"{folder.rstrip(separator)}{separator}{database_name}_{stamp}.bak"
    return (
        path,
        f"BACKUP DATABASE {quote(database_name)} TO DISK = {literal(path)} WITH INIT, CHECKSUM;",
        f"RESTORE VERIFYONLY FROM DISK = {literal(path)} WITH CHECKSUM;",
    )


def drop_statements(listing: Listing) -> list[str]:
    """Return the statements that drop every key of the `cm` schema, then every table."""
    schema = quote(SCHEMA)
    keys = [
        f"ALTER TABLE {schema}.{quote(table)} DROP CONSTRAINT {quote(key)};"
        for table, listed in listing.tables.items()
        for key in sorted(listed.keys)
    ]
    return keys + [f"DROP TABLE {schema}.{quote(table)};" for table in listing.tables]
