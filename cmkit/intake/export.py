"""Read a change request export: one document per change request."""

import re
from dataclasses import dataclass, field
from pathlib import Path

from cmkit.errors import Failure


class NoExport(Failure):
    """The export folder is missing or has no documents."""


@dataclass
class Document:
    """One export document: its file, key, title, and field table."""

    file: str
    key: str
    title: str
    fields: dict[str, str] = field(default_factory=dict)
    unreadable: bool = False
    description: str = ""


TITLE = re.compile(r"^#\s*\[#([^\]]+)\]\s*(.*)$", re.MULTILINE)
ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$", re.MULTILINE)
DESCRIPTION = re.compile(r"^##\s*Description\s*$(.*?)(?=^#|\Z)", re.MULTILINE | re.DOTALL)


def parse(text: str, file: str) -> Document:
    """Read the title line and the field table of one document."""
    title = TITLE.search(text)
    fields: dict[str, str] = {}
    for match in ROW.finditer(text):
        name = match.group(1).strip()
        if name == "Field" or re.fullmatch(r"[-:\s]+", name):
            continue
        fields.setdefault(name, match.group(2).strip())
    described = DESCRIPTION.search(text)
    return Document(
        file=file,
        key=title.group(1).strip() if title else "",
        title=title.group(2).strip() if title else Path(file).stem,
        fields=fields,
        description=described.group(1).strip() if described else "",
    )


def read(folder: Path) -> list[Document]:
    """Read every document in the folder, in file name order."""
    if not folder.is_dir():
        raise NoExport(f"No export documents in {folder}")
    files = sorted(p for p in folder.iterdir() if p.suffix == ".md" and p.is_file())
    if not files:
        raise NoExport(f"No export documents in {folder}")
    documents = []
    for path in files:
        try:
            documents.append(parse(path.read_bytes().decode("utf-8-sig"), path.name))
        except UnicodeDecodeError:
            documents.append(Document(path.name, "", "", unreadable=True))
    return documents
