"""The manifest of a working set."""

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from cmdbkit.records.files import MANIFEST, Unreadable, parsed

FILE = MANIFEST


@dataclass(frozen=True)
class Manifest:
    """Which database a working set was taken from, when by the server's clock, and its counts."""

    workspace: str
    database: str
    server: str
    collation: str
    taken_at: str
    counts: dict[str, int]


def write(folder: Path, manifest: Manifest) -> None:
    """Write `manifest.json` into a working set's folder."""
    text = json.dumps(asdict(manifest), indent=2, ensure_ascii=False)
    (folder / FILE).write_text(text + "\n", encoding="utf-8", newline="\n")


def read(folder: Path) -> Manifest:
    """Return a working set's manifest, refusing one missing, unreadable, or lacking a line."""
    path = folder / FILE
    if not path.is_file():
        raise Unreadable(f"No manifest: {path}")
    content = parsed(path)
    names = [f.name for f in fields(Manifest)]
    if not isinstance(content, dict) or any(name not in content for name in names):
        raise Unreadable(f"{path}: states no {', '.join(names)}")
    return Manifest(**{name: content[name] for name in names})
