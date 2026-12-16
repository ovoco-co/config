"""The values a repository converts at the boundary between the kit and SQL Server.

The kit's code writes times as text, `2026-12-15T21:04:05Z`, and days as `2026-12-15`. The
records schema keeps them as datetime2 and date, so the database refuses what isn't one. Each
repository converts with these functions, and nothing past the repository sees the difference.
"""

from datetime import UTC, date, datetime


def to_time(text: str | None) -> datetime | None:
    """Return a time the kit wrote as text, in UTC without a zone, as SQL Server keeps it."""
    if not text:
        return None
    found = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    return found.astimezone(UTC).replace(tzinfo=None) if found.tzinfo else found


def from_time(value: datetime | None) -> str | None:
    """Return a time SQL Server gave, as the kit writes it."""
    return value.strftime("%Y-%m-%dT%H:%M:%SZ") if value is not None else None


def to_day(text: str | None) -> date | None:
    """Return a day the kit wrote as text."""
    return date.fromisoformat(str(text)) if text else None


def from_day(value: date | None) -> str | None:
    """Return a day SQL Server gave, as the kit writes it."""
    return value.isoformat() if value is not None else None


def from_instant(value: datetime | None) -> str | None:
    """Return a time SQL Server gave, keeping its milliseconds where it has any.

    Azure DevOps gives times to the millisecond, and the facts keep them so:
    `2026-12-15T21:04:05.123Z`.
    """
    if value is None:
        return None
    if value.microsecond:
        return value.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")
