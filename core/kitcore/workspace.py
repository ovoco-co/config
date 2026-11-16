"""The layout of a workspace folder: the one place a kit's file paths are joined."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType

OUTPUT = "output"
BACKUPS = "backups"


class UnknownFile(Exception):
    """A name the workspace layout does not have; the message names it."""


@dataclass(frozen=True, eq=False)
class Layout:
    """A kit's workspace files: each a name and a path in the folder or in its output folder."""

    files: Mapping[str, str] = field(default_factory=dict)
    output_files: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Keep copies of the two lists that cannot change, refusing a name given in both."""
        for name in set(self.files) & set(self.output_files):
            raise ValueError(f"{name} is named twice in the workspace layout")
        object.__setattr__(self, "files", MappingProxyType(dict(self.files)))
        object.__setattr__(self, "output_files", MappingProxyType(dict(self.output_files)))

    def __eq__(self, other: object) -> bool:
        """Return whether another layout has the same files at the same paths."""
        if not isinstance(other, Layout):
            return NotImplemented
        return dict(self.files) == dict(other.files) and dict(self.output_files) == dict(
            other.output_files
        )

    def __hash__(self) -> int:
        """Return a hash of the two lists' names and paths."""
        return hash((tuple(sorted(self.files.items())), tuple(sorted(self.output_files.items()))))


class Workspace:
    """A workspace folder read through its kit's layout."""

    def __init__(self, layout: Layout, folder: Path, output: Path | None = None) -> None:
        """Keep the layout, the folder, and the output folder, `output` in the folder by default."""
        self.layout = layout
        self.folder = folder
        self.output = output if output is not None else folder / OUTPUT

    @property
    def backups(self) -> Path:
        """Return the folder the workspace's backups are made in."""
        return self.folder / BACKUPS

    def path(self, name: str) -> Path:
        """Return the path of a workspace file; raise UnknownFile for a name the layout lacks."""
        if name in self.layout.files:
            return self.folder / self.layout.files[name]
        if name in self.layout.output_files:
            return self.output / self.layout.output_files[name]
        raise UnknownFile(f"The workspace layout has no file named {name}")
