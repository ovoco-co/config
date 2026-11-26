"""Each repository's gate step reading, kept in the store's gate_step table and read back."""

import sqlite3
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from cmkit.store import store


def keep(folder: Path, readings: Iterable[tuple[str, str, str]], read_at: str) -> None:
    """Keep each repository's reading and detail in the store, in place of the one before."""
    store.create(folder)
    with store.connect(folder) as db:
        db.executemany(
            "INSERT OR REPLACE INTO gate_step (repository, reading, detail, read_at)"
            " VALUES (?,?,?,?)",
            [(repository, reading, detail, read_at) for repository, reading, detail in readings],
        )


def reading(db: Any, repository: str) -> tuple[str, str, str] | None:
    """Return the repository's newest gate step reading, its detail, and when, or None."""
    try:
        found = db.execute(
            "SELECT reading, detail, read_at FROM gate_step WHERE repository = ? COLLATE NOCASE",
            (repository,),
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    return (str(found[0]), str(found[1] or ""), str(found[2])) if found else None
