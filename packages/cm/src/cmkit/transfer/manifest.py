"""The items of a folder with their hashes, and the comparison on arrival."""

from pathlib import Path
from typing import Any

from cmkit import checksum
from cmkit.errors import Failure

COLUMNS = ["Item", "Size", "Hash before", "Hash after", "Result"]


class NoItems(Failure):
    """The folder is missing or has no file."""


def _files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file())


def items(folder: Path) -> list[dict[str, Any]]:
    """Return each file under the folder with its path, size, and SHA-256, in path order."""
    if not folder.is_dir():
        raise NoItems(f"No folder: {folder}")
    found = [
        {
            "path": path.relative_to(folder).as_posix(),
            "size": path.stat().st_size,
            "sha256": checksum.of(path),
        }
        for path in _files(folder)
    ]
    if not found:
        raise NoItems(f"No file in {folder}")
    return found


def compare(
    sent: list[dict[str, Any]], folder: Path, ignore: set[str] | None = None
) -> list[dict[str, Any]]:
    """Return one row per item sent and per file arrived that was not sent.

    Outcomes per row: intact; altered, when the bytes differ; missing, when the item did not
    arrive; not listed, for a file that arrived and is not an item.
    """
    arrived = (
        {path.relative_to(folder).as_posix(): path for path in _files(folder)}
        if folder.is_dir()
        else {}
    )
    rows = []
    for item in sent:
        path = arrived.pop(item["path"], None)
        after = checksum.of(path) if path else ""
        result = "missing" if not path else "intact" if after == item["sha256"] else "altered"
        rows.append(
            dict(
                zip(
                    COLUMNS,
                    (item["path"], item["size"], item["sha256"], after, result),
                    strict=True,
                )
            )
        )
    for name, path in sorted(arrived.items()):
        if name in (ignore or set()):
            continue
        row = (name, path.stat().st_size, "", checksum.of(path), "not listed")
        rows.append(dict(zip(COLUMNS, row, strict=True)))
    return rows
