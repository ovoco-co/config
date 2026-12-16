"""The team that keeps each type, and which types are lookups."""

import json
from dataclasses import dataclass, field
from typing import Any

from cmdbkit.model import Model

FILE = "collection-owners.json"
DEFAULT = "Configuration Management"


@dataclass(frozen=True)
class Teams:
    """The team of each type with attributes, and the types filed under a lookup branch."""

    teams_by_type: dict[str, str]
    lookups: frozenset[str] = field(default_factory=frozenset)

    def team_of(self, type_name: str) -> str:
        """Return the team that keeps a type."""
        return self.teams_by_type[type_name]

    def is_lookup(self, type_name: str) -> bool:
        """Return whether a type is a lookup list other records choose from."""
        return type_name in self.lookups

    def teams(self) -> list[str]:
        """Return the teams, in the order their first type comes."""
        return list(dict.fromkeys(self.teams_by_type.values()))

    def types_of(self, team: str) -> list[str]:
        """Return the types a team keeps, in the model's order."""
        return [t for t, kept_by in self.teams_by_type.items() if kept_by == team]


def branch_of(structure: list[dict[str, Any]], type_name: str) -> str:
    """Return the top branch a type is filed under."""
    parents = {str(entry["name"]): entry.get("parent") for entry in structure}
    name = type_name
    while isinstance(parents.get(name), str) and parents[name]:
        name = str(parents[name])
    return name


def load(model: Model) -> Teams:
    """Return the team of every type, from `collection-owners.json` in the model folder."""
    path = model.folder / FILE
    owners = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    default = owners.get("default", DEFAULT)
    by_branch, by_type = owners.get("byBranch", {}), owners.get("byType", {})
    found = {}
    lookups = set()
    for type_name in model.types():
        branch = branch_of(model.structure, type_name)
        found[type_name] = by_type.get(type_name) or by_branch.get(branch) or default
        if "Lookup" in branch:
            lookups.add(type_name)
    return Teams(found, frozenset(lookups))
