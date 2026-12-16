"""The cutover, the last write, the backup, and why an amend cannot run."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from kitcore.errors import Failure

from cmdbkit import database
from cmdbkit.names import quote
from cmdbkit.sets.manifest import Manifest
from cmdbkit.settings import Settings
from cmdbkit.tables.plan import Plan
from cmdbkit.tables.sql import literal

PROPERTY = "cm_cutover"
LAST_WRITE = "cm_last_write"
ROUTE = (
    "Export the database with cm cmdb sets export, make the change in the working set, and "
    "amend from it."
)


@dataclass(frozen=True)
class Cutover:
    """The day a database became the master record, who recorded it, a note, and its UTC time.

    The account is the one signed in to the operating system where the cutover was recorded.
    """

    date: str
    by: str | None
    note: str | None
    at: str | None = None
    account: str | None = None

    def __str__(self) -> str:
        by = f", recorded by {self.by}" if self.by else ""
        return f"cutover on {self.date}{by}"


@dataclass(frozen=True)
class Times:
    """The server's UTC now, the latest `updated_at`, and the latest full backup's finish."""

    now: datetime
    last_write: datetime | None
    last_backup: datetime | None


def cutover_of(text: str) -> Cutover:
    """Return a cutover from the property's value; text that is not JSON is the date."""
    try:
        stated = json.loads(text)
    except json.JSONDecodeError:
        return Cutover(text, None, None)
    if not isinstance(stated, dict):
        return Cutover(text, None, None)
    return Cutover(
        str(stated.get("date")),
        stated.get("by"),
        stated.get("note"),
        stated.get("at"),
        stated.get("account"),
    )


def record_statement(cutover: Cutover) -> str:
    """Return the statement that records a cutover."""
    value = json.dumps(
        {
            "date": cutover.date,
            "by": cutover.by,
            "note": cutover.note,
            "at": cutover.at,
            "account": cutover.account,
        }
    )
    return f"EXEC sp_addextendedproperty @name = N'{PROPERTY}', @value = {literal(value)};"


def clear_statement() -> str:
    """Return the statement that removes a recorded cutover."""
    return f"EXEC sp_dropextendedproperty @name = N'{PROPERTY}';"


def stamp_statement() -> str:
    """Return the statement that sets the database's last write to the server's UTC now."""
    exists = f"SELECT 1 FROM sys.extended_properties WHERE class = 0 AND name = N'{LAST_WRITE}'"
    return (
        "DECLARE @at sql_variant = CONVERT(nvarchar(33), SYSUTCDATETIME(), 126);\n"
        f"IF EXISTS ({exists})\n"
        f"  EXEC sp_updateextendedproperty @name = N'{LAST_WRITE}', @value = @at;\n"
        f"ELSE\n  EXEC sp_addextendedproperty @name = N'{LAST_WRITE}', @value = @at;"
    )


def latest(rows: datetime | None, stamped: datetime | None) -> datetime | None:
    """Return the later of the rows' last change and the stamped last write, or None for neither."""
    found = [t for t in (rows, stamped) if t is not None]
    return max(found) if found else None


def before(taken_at: str, cutover: Cutover) -> bool:
    """Return whether a working set was taken before the cutover's time, or its day with no time."""
    if cutover.at:
        return datetime.fromisoformat(taken_at) < datetime.fromisoformat(cutover.at)
    return taken_at[:10] < cutover.date


def read_cutover(connection: Any) -> Cutover | None:
    """Return the database's cutover, or None where none is recorded."""
    found = database.query(
        connection,
        "SELECT CAST(value AS nvarchar(4000)) FROM "
        "sys.extended_properties WHERE class = 0 AND name = %s;",
        (PROPERTY,),
    )
    return cutover_of(found[0][0]) if found and found[0][0] else None


# The newest full backup that can be restored, in UTC: by the offset msdb kept for the time the
# backup ran (in 15-minute steps; 127 where unknown, then the server's offset now), and leaving
# out a backup to the NUL device, which keeps nothing. A copy-only backup on disk is whole.
LAST_BACKUP = (
    "SELECT MAX(CASE WHEN b.time_zone = 127 "
    "THEN DATEADD(minute, DATEDIFF(minute, GETDATE(), GETUTCDATE()), b.backup_finish_date) "
    "ELSE DATEADD(minute, -15 * b.time_zone, b.backup_finish_date) END) "
    "FROM msdb.dbo.backupset AS b "
    "WHERE b.database_name = %s AND b.type = 'D' AND NOT EXISTS ("
    "SELECT 1 FROM msdb.dbo.backupmediafamily AS f WHERE f.media_set_id = b.media_set_id "
    "AND UPPER(f.physical_device_name) IN (N'NUL', N'NUL:'));"
)


def times(connection: Any, found: Plan, database_name: str) -> Times:
    """Return the server's UTC now, the last write to the `cm` tables or stamp, and last backup."""
    changed = " UNION ALL ".join(
        f"SELECT MAX([updated_at]) AS t FROM {quote(t.schema)}.{quote(t.name)}"
        for t in found.tables
        if t.kind == "type"
    )
    now = database.query(connection, "SELECT SYSUTCDATETIME();")[0][0]
    rows = database.query(connection, f"SELECT MAX(t) FROM ({changed}) AS w;")[0][0]
    stamped = database.query(
        connection,
        "SELECT CAST(CAST(value AS nvarchar(33)) AS datetime2) FROM sys.extended_properties "
        "WHERE class = 0 AND name = %s;",
        (LAST_WRITE,),
    )
    last_write = latest(rows, stamped[0][0] if stamped else None)
    last_backup = database.query(connection, LAST_BACKUP, (database_name,))[0][0]
    return Times(now, last_write, last_backup)


def amend_refusal(
    database_name: str,
    cutover: Cutover | None,
    manifest: Manifest | None,
    found: Times,
    changing: bool,
    backup_check: bool,
) -> str | None:
    """Return the first reason an amend cannot run, or None."""
    if manifest and manifest.database != database_name:
        return (
            f"The working set was taken from {manifest.database}, and the settings file names "
            f"{database_name}"
        )
    if cutover and manifest is None:
        return (
            f"{database_name} passed {cutover}. The database is the master record, and an "
            f"amend from the data files would remove every record entered in it. {ROUTE}"
        )
    if cutover and manifest:
        if before(manifest.taken_at, cutover):
            return (
                f"{database_name} passed {cutover}. The working set was taken "
                f"{manifest.taken_at}, before the cutover. {ROUTE}"
            )
        if found.last_write and datetime.fromisoformat(manifest.taken_at) < found.last_write:
            return (
                f"{database_name} passed {cutover}. The working set was taken "
                f"{manifest.taken_at}, and {database_name} was written after it, at "
                f"{found.last_write.isoformat(timespec='seconds')}. {ROUTE}"
            )
    return backup_refusal(database_name, found, changing, backup_check)


def backup_refusal(
    database_name: str, found: Times, changing: bool, backup_check: bool
) -> str | None:
    """Return why a write cannot run for want of a backup, or None.

    Outcomes: refused where the command changes the database, the check is on, and the database
    was written after its last full backup or has none; None otherwise.
    """
    if (
        changing
        and backup_check
        and found.last_write
        and (found.last_backup is None or found.last_backup < found.last_write)
    ):
        return (
            f"{database_name} has no full backup since its last write, at "
            f"{found.last_write.isoformat(timespec='seconds')}; back up the database first, "
            "or give --no-backup-check"
        )
    return None


def stale_refusal(
    database_name: str, cutover: object | None, source: Path | None, option: str = "--from"
) -> str | None:
    """Return why a command cannot read the data files, or None.

    Outcomes: refused where the database passed its cutover and no working set is given, since
    the data files are no longer the record; None otherwise. `option` is the command's option
    that takes the working set.
    """
    if cutover and source is None:
        return (
            f"{database_name} passed {cutover}; the data files are no longer the record. Export a "
            f"working set with cm cmdb sets export --out <folder>, then give it with {option} "
            "<folder>"
        )
    return None


def cutover_if_read(found: Settings, environ: Mapping[str, str]) -> tuple[Cutover | None, bool]:
    """Return the database's cutover, and whether the database could be read."""
    try:
        with database.connect(found, found.database, environ) as connection:
            return read_cutover(connection), True
    except Failure:
        return None, False
