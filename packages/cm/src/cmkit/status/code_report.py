"""The monthly and release pages of a workspace's lines of code entries.

The pages are worked out from the entries' rows alone, so they read the warehouse only through
`warehouse`'s query, and print as plain text with a CSV file for each page.
"""

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from itertools import groupby
from pathlib import Path
from typing import Any

from kitcore import sqlserver as database

from cmkit import table
from cmkit.api import csvfile
from cmkit.warehouse import code_counts

WINDOW = 3
MONTH_COLUMNS = [
    "Repository",
    "Branch",
    "Month",
    "Release",
    "Commit",
    "Added",
    "Removed",
    "Net",
    "Size",
    "Generated",
    "3-month average",
]
RELEASE_COLUMNS = [
    "Repository",
    "Branch",
    "Release",
    "Commit",
    "From",
    "Added",
    "Removed",
    "Net",
    "Size",
    "Generated",
]
STATEMENT = (
    "Net is the source lines added less those removed since the line's entry before. Size is the"
    " source lines at the commit; generated files are counted apart. The average is of the last"
    " three months' Net."
)


def _net(row: dict[str, Any]) -> int | None:
    added, removed = row["lines_added"], row["lines_removed"]
    return None if added is None or removed is None else int(added) - int(removed)


def _entries(found: list[dict[str, Any]], kind: str) -> list[tuple[dict[str, Any], int]]:
    """Return each entry of a kind as its source total row and its generated lines, in order."""
    generated: dict[tuple[str, str, str], int] = {}
    totals = []
    for row in found:
        if row["entry_kind"] != kind:
            continue
        key = (row["repository"], row["branch"], row["entry_name"])
        if row["class"] == "generated":
            generated[key] = generated.get(key, 0) + int(row["lines"])
        elif row["language"] == "Total":
            totals.append(row)
    return [
        (row, generated.get((row["repository"], row["branch"], row["entry_name"]), 0))
        for row in sorted(totals, key=lambda r: (r["repository"], r["branch"], r["entry_name"]))
    ]


def months(found: list[dict[str, Any]], last: int) -> list[dict[str, Any]]:
    """Return the monthly page's rows: each line's months in order, the last `last` of them.

    Outcomes: Net for each month after the line's first; the average of the Net of the month
    and the two before it, rounded, blank until the line has three months with a Net.
    """
    made: list[dict[str, Any]] = []
    for _, held in groupby(
        _entries(found, "month"), key=lambda e: (e[0]["repository"], e[0]["branch"])
    ):
        nets: list[int | None] = []
        of_line = []
        for row, generated in held:
            nets.append(_net(row))
            window = nets[-WINDOW:]
            whole = len(window) == WINDOW and all(n is not None for n in window)
            of_line.append(
                {
                    "Repository": row["repository"],
                    "Branch": row["branch"],
                    "Month": row["entry_name"],
                    "Release": row["release_name"],
                    "Commit": str(row["commit_id"])[:8],
                    "Added": row["lines_added"],
                    "Removed": row["lines_removed"],
                    "Net": nets[-1],
                    "Size": row["lines"],
                    "Generated": generated,
                    "3-month average": (
                        round(sum(n or 0 for n in window) / WINDOW) if whole else None
                    ),
                }
            )
        made += of_line[-last:]
    return made


def against(rows: list[dict[str, Any]]) -> list[str]:
    """Return a line for each line of code: its last month's Net against the month before."""
    said = []
    by_line: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        by_line.setdefault((row["Repository"], row["Branch"]), []).append(row)
    for (repository, branch), held in by_line.items():
        if len(held) < 2 or held[-1]["Net"] is None or held[-2]["Net"] is None:
            continue
        now, before = held[-1], held[-2]
        moved = now["Net"] - before["Net"]
        way = "up" if moved > 0 else "down" if moved < 0 else "unchanged"
        said.append(
            f"{repository} {branch}: {now['Month']} net {now['Net']}, {before['Month']} net"
            f" {before['Net']}, {way}" + (f" {abs(moved)}" if moved else "")
        )
    return said


def releases(found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the release page's rows: each release entry's size and its net change."""
    return [
        {
            "Repository": row["repository"],
            "Branch": row["branch"],
            "Release": row["entry_name"],
            "Commit": str(row["commit_id"])[:8],
            "From": str(row["from_commit"] or "")[:8],
            "Added": row["lines_added"],
            "Removed": row["lines_removed"],
            "Net": _net(row),
            "Size": row["lines"],
            "Generated": generated,
        }
        for row, generated in _entries(found, "release")
    ]


def _printed(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the rows with each blank as an empty cell, for the printed page."""
    return [{key: "" if value is None else value for key, value in row.items()} for row in rows]


def page(found: list[dict[str, Any]], last: int, out: Path, at: str) -> tuple[str, list[Path]]:
    """Return the two pages as text, and write their CSV files under the output folder."""
    month_rows = months(found, last)
    release_rows = releases(found)
    files = [
        csvfile.write(out, "code-months", MONTH_COLUMNS, month_rows, at, csvfile.stamp(at)),
        csvfile.write(out, "code-releases", RELEASE_COLUMNS, release_rows, at, csvfile.stamp(at)),
    ]
    text = [
        "Lines of code by month",
        table.render(_printed(month_rows)) if month_rows else "No month entries",
        *against(month_rows),
        "",
        "Lines of code by release",
        table.render(_printed(release_rows)) if release_rows else "No release entries",
        "",
        STATEMENT,
        *(f"File: {path}" for path in files),
    ]
    return "\n".join(text), files


def command(
    settings: Any,
    last: int,
    repository: str | None,
    branch: str | None,
    as_json: bool,
    environ: Mapping[str, str],
) -> tuple[int, str]:
    """Print the pages from the warehouse's entries, and write their CSV files."""
    settings.require_warehouse()
    with database.connect(
        settings.warehouse_place, settings.warehouse_database, environ
    ) as connection:
        found = code_counts.entries(
            connection,
            settings.warehouse_schema,
            settings.network,
            settings.name,
            repository,
            branch,
        )
    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    text, files = page(found, last, settings.output_folder, at)
    if as_json:
        body = {
            "months": months(found, last),
            "releases": releases(found),
            "files": [str(f) for f in files],
        }
        return 0, json.dumps(body, indent=2, default=str)
    return 0, text
