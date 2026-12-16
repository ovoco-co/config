"""The SHA-256 checksum of a file."""

import hashlib
from pathlib import Path

PIECE = 1 << 16


def of(path: Path) -> str:
    """Return the SHA-256 of the file's bytes, read in pieces."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while piece := handle.read(PIECE):
            digest.update(piece)
    return digest.hexdigest()
