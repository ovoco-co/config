"""The services a change to one service reaches through dependencies."""

from pathlib import Path
from typing import Any

from cmkit import sheet
from cmkit.errors import Failure
from cmkit.store import store

COLUMNS = ["Service", "Criticality", "Through"]


class NoService(Failure):
    """The service is not in the register."""


def reached(start: str, needs: dict[str, list[str]]) -> dict[str, list[str]]:
    """Return each service that depends on the start, directly or through others, with its path.

    A path runs from the dependent service to the start. A service is visited once, so a ring
    of dependencies ends.
    """
    found: dict[str, list[str]] = {}
    front = [start]
    while front:
        following = []
        for target in front:
            tail = found.get(target, [start])
            for name, wanted in needs.items():
                if name != start and name not in found and target in wanted:
                    found[name] = [name, *tail]
                    following.append(name)
        front = following
    return found


def rows(folder: Path, service: str) -> list[dict[str, Any]]:
    """Return the services a change to the service reaches; raises NoService when unknown."""
    with store.connect(folder) as db:
        known = {
            str(key): (str(name), str(criticality or ""), str(depends or ""))
            for key, name, criticality, depends in db.execute(
                "SELECT service_key, name, criticality, depends_on FROM service"
                " ORDER BY service_key"
            )
        }
    start = sheet.key(service)
    if start not in known:
        raise NoService(f"Service {service.strip()} is not in the register")
    needs = {
        key: [sheet.key(n) for n in depends.split(";") if n]
        for key, (_, _, depends) in known.items()
    }
    return [
        dict(
            zip(
                COLUMNS,
                (known[key][0], known[key][1], " > ".join(known[k][0] for k in path)),
                strict=True,
            )
        )
        for key, path in reached(start, needs).items()
    ]
