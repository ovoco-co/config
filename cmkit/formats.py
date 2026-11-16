"""Format numbers of the files the kit reads and writes."""

from typing import Any

from cmkit import __version__

FIRST = 1
LATEST = {"settings": 2, "local": 1, "repository": 1, "manifest": 1}


class FormatFault(Exception):
    """A file's format line cannot be read; the message names the file and the fault."""


class BadFormat(FormatFault):
    """A file's format line is not a whole number of 1 or more."""


class LaterFormat(FormatFault):
    """A file is of a later format than this kit reads."""


def span(kind: str) -> str:
    """Return the formats of a kind of file this kit reads, as a person reads them."""
    latest = LATEST[kind]
    return f"format {latest}" if latest == FIRST else f"formats {FIRST} to {latest}"


def take(data: Any, where: str, kind: str) -> int | None:
    """Return a file's stated format and remove its format line from the tables.

    Outcomes: None where the file has no format line or is no table; the stated format;
    BadFormat for a line that is not a whole number of 1 or more; LaterFormat for a format
    later than this kit reads.
    """
    if not isinstance(data, dict) or "format" not in data:
        return None
    value = data.pop("format")
    if isinstance(value, bool) or not isinstance(value, int) or value < FIRST:
        raise BadFormat(f"{where} format has to be a whole number, 1 or more")
    if value > LATEST[kind]:
        raise LaterFormat(
            f"{where} is format {value}; cm-kit {__version__} reads {span(kind)} of it."
            " Install the cm-kit release that wrote it"
        )
    return int(value)
