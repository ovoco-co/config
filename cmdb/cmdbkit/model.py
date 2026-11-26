"""The record types and their attributes, read from the model folder."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

Definition = dict[str, Any]


@dataclass(frozen=True)
class Model:
    """The model's structure and attributes, and the folder they were read from."""

    folder: Path
    structure: list[Definition]
    attributes: dict[str, dict[str, Definition]]

    def types(self) -> list[str]:
        """Return the types that have attributes, in the order the structure lists them."""
        return [entry["name"] for entry in self.structure if entry["name"] in self.attributes]

    def known(self) -> set[str]:
        """Return every type the structure names, branches included."""
        return {entry["name"] for entry in self.structure}

    def description_of(self, type_name: str) -> str:
        """Return the description the structure gives a type."""
        return next(
            (str(e.get("description") or "") for e in self.structure if e["name"] == type_name), ""
        )


def load(folder: Path) -> Model:
    """Return the model in a folder, from its structure and attributes files."""
    structure = json.loads((folder / "schema-structure.json").read_text(encoding="utf-8"))
    attributes = json.loads((folder / "schema-attributes.json").read_text(encoding="utf-8"))
    return Model(folder, structure, attributes)
