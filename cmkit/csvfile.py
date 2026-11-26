"""Write a report's rows as a CSV file under the output folder."""

import csv
from pathlib import Path
from typing import Any

AS_OF = "As of"


def stamp(time: str) -> str:
    """Return a time as it appears in a file name."""
    return time.replace("-", "").replace(":", "").replace("T", "-").rstrip("Z")


def write(
    out: Path,
    report: str,
    columns: list[str],
    rows: list[dict[str, Any]],
    as_of: str,
    time: str,
    kind: str = "status",
) -> Path:
    """Write reports/<kind>-<report>-<time>.csv, numbered when the name is taken."""
    folder = out / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{kind}-{report}-{time}.csv"
    count = 1
    while path.exists():
        count += 1
        path = folder / f"{kind}-{report}-{time}-{count}.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([*columns, AS_OF])
        for row in rows:
            writer.writerow([*(row.get(c, "") for c in columns), as_of])
    return path
