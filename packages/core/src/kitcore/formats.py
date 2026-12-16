"""Format numbers of the files a kit reads and writes."""

from typing import Any

from kitcore.errors import Failure

FIRST = 1


class FormatFault(Failure):
    """A file's format line cannot be read; the message names the file and the fault."""


class BadFormat(FormatFault):
    """A file's format line is not a whole number of 1 or more."""


class LaterFormat(FormatFault):
    """A file is of a later format than the kit reads."""


class Formats:
    """The formats a kit reads, with the kit's name and version for its messages."""

    def __init__(self, kit: str, version: str, latest: dict[str, int]) -> None:
        """Keep the kit's name, its version, and the latest format of each kind of file."""
        self.kit = kit
        self.version = version
        self._latest = dict(latest)

    def latest(self, kind: str) -> int:
        """Return the latest format of a kind of file the kit reads."""
        return self._latest[kind]

    def span(self, kind: str) -> str:
        """Return the formats of a kind of file the kit reads, as a person reads them."""
        latest = self._latest[kind]
        return f"format {latest}" if latest == FIRST else f"formats {FIRST} to {latest}"

    def take(self, data: Any, where: str, kind: str) -> int | None:
        """Return a file's stated format and remove its format line from the tables.

        Outcomes: None where the file has no format line or is no table; the stated format;
        BadFormat for a line that is not a whole number of 1 or more; LaterFormat for a format
        later than the kit reads.
        """
        if not isinstance(data, dict) or "format" not in data:
            return None
        value = data.pop("format")
        if isinstance(value, bool) or not isinstance(value, int) or value < FIRST:
            raise BadFormat(f"{where} format has to be a whole number, 1 or more")
        if value > self._latest[kind]:
            raise LaterFormat(
                f"{where} is format {value}; {self.kit} {self.version} reads {self.span(kind)}"
                f" of it. Install the {self.kit} release that wrote it"
            )
        return int(value)
