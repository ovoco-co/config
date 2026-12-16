"""The shared services the CMDB keeps: list them, and report support ends."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from cmkit import sheet
from cmkit.api import Report, moment
from cmkit.database import cmdb, records

LOADER = "services"
COLUMNS = ["Service", "Owner", "Host", "Version", "Support end", "Criticality", "Depends on"]
SUPPORT_COLUMNS = ["Service", "Owner", "Version", "Support end", "Days left", "Support"]


@dataclass(frozen=True)
class Service:
    """A shared service as the CMDB keeps it, by its key: its name in any capitals."""

    key: str
    name: str
    owner: str
    host: str
    version: str
    support_end: str
    depends_on: str
    criticality: str


def now() -> str:
    """Return the time as the kit writes it."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def held() -> list[Service]:
    """Return the services the CMDB keeps, by key.

    Outcomes: a row with no name or owner, or a support end that is no day, is left out, and a
    name met again in other capitals keeps its first row; each dependency in the CMDB's order.
    """
    found: dict[str, Service] = {}
    for cells in records.current().cmdb.sheet(cmdb.SERVICES):
        name, owner, end = cells["Service"], cells["Owner"], cells["Support End"]
        key = sheet.key(name)
        if not name or not owner or (end and sheet.bad_day(end)) or key in found:
            continue
        found[key] = Service(
            key,
            name,
            owner,
            cells["Host"],
            cells["Version"],
            end,
            ";".join(sheet.updates(cells["Depends On"])),
            cells["Criticality"],
        )
    return [found[key] for key in sorted(found)]


def rows() -> list[dict[str, Any]]:
    """Return the services by name."""
    return [
        dict(
            zip(
                COLUMNS,
                (s.name, s.owner, s.host, s.version, s.support_end, s.criticality, s.depends_on),
                strict=True,
            )
        )
        for s in held()
    ]


def support(end: str, today: str, days: int) -> tuple[str, int | str]:
    """Return a service's support state on a day and the days left.

    Outcomes: ended, when the end is before the day; ends soon, when it is within the days;
    blank otherwise, and for a service with no end.
    """
    if not end:
        return "", ""
    left = (date.fromisoformat(end) - date.fromisoformat(today)).days
    if left < 0:
        return "ended", left
    return ("ends soon" if left <= days else ""), left


def ending(days: int) -> Report:
    """Return the services whose support ended or ends within the days, soonest first.

    Outcomes: as of now, since the CMDB's services are read when asked.
    """
    as_of = now()
    report = Report(as_of, LOADER)
    for s in held():
        state, left = support(s.support_end, moment.day(as_of), days)
        if state:
            values = (s.name, s.owner, s.version, s.support_end, left, state)
            report.rows.append(dict(zip(SUPPORT_COLUMNS, values, strict=True)))
    report.rows.sort(key=lambda r: (r["Days left"], r["Service"]))
    return report
