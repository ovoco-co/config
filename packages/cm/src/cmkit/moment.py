"""The moment a report's figures describe: the latest load's finish time."""

from datetime import datetime

from cmkit.database import records
from cmkit.errors import Failure

LOADS = {
    "work-items": "cm record load work-items",
    "code": "cm record load code",
    "tags": "cm record load tags",
    "files": "cm record load files",
    "collect": "cm pipeline collect",
    "map": "cm excerpt map <file>",
    "installs": "cm install report <file>",
    "submissions": "cm document submissions <file>",
}


class NoLoad(Failure):
    """No run of the loader is in the store."""


def of(loader: str) -> str:
    """Return the finish time of the loader's latest run that wrote; raises NoLoad with none."""
    found = records.current().load_runs.latest(loader)
    if not found:
        raise NoLoad(f"No {loader} load has run; run {LOADS.get(loader, f'its {loader} load')}")
    return found


def _time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def days(since: str, moment: str) -> int | str:
    """Return the whole days from a time to the moment, or blank when the time is blank."""
    if not since:
        return ""
    return (_time(moment) - _time(since)).days


def day(moment: str) -> str:
    """Return the day of a stored time on this computer's own clock, as year-month-day."""
    try:
        return datetime.fromisoformat(moment.replace("Z", "+00:00")).astimezone().date().isoformat()
    except ValueError:
        return moment[:10]
