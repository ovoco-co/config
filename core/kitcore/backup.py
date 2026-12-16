"""A workspace backup: the store copied with SQLite's backup API, and the files beside it."""

import shutil
import sqlite3
from collections.abc import Iterable
from contextlib import closing
from datetime import datetime
from pathlib import Path


def _new_folder(into: Path, at: datetime) -> Path:
    """Make and return a folder named by the time, never one an earlier backup has."""
    into.mkdir(parents=True, exist_ok=True)
    stamp = at.strftime("%Y%m%d-%H%M%S")
    number = 1
    while True:
        folder = into / (stamp if number == 1 else f"{stamp}-{number}")
        try:
            folder.mkdir()
        except FileExistsError:
            number += 1
            continue
        return folder


def backup(store: Path, others: Iterable[Path], into: Path, at: datetime) -> Path:
    """Copy the store and each of the other files that exists into a new folder; return it.

    Outcomes: the folder, whole; where a copy fails, the error, with the folder removed, so the
    newest folder in the backups folder is always a whole backup.
    """
    folder = _new_folder(into, at)
    try:
        with (
            closing(sqlite3.connect(store)) as source,
            closing(sqlite3.connect(folder / store.name)) as copy,
        ):
            source.backup(copy)
        for other in others:
            if other.is_file():
                shutil.copy2(other, folder / other.name)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return folder
