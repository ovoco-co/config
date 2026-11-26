"""A report's rows, with the moment they describe and the load that set it."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Report:
    """A report's rows with the moment they describe and the load that set it."""

    as_of: str
    load: str
    rows: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
