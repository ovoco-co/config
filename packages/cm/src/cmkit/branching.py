"""The branching scheme of a repository.

It says which branches are release branches, which are protected, and how a branch names its
work item. Each other module asks here, so another scheme changes this file and the settings
file's branching section alone.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import NamedTuple

from cmkit import settings as settings_module

__all__ = ["Scheme", "fits", "of"]


def fits(item: str, branch: str) -> bool:
    """Say whether a branch is the one an item of a branch list names.

    Outcomes: an item that ends in a star fits each branch that starts with the text before
    it; another item fits the branch of that name alone. Capitals matter, as they do in Git.
    """
    if item.endswith("*"):
        return branch.startswith(item[:-1])
    return branch == item


@dataclass(frozen=True)
class Scheme:
    """One repository's branching scheme, as the settings file states it."""

    release: tuple[str, ...]
    protected: tuple[str, ...]
    work_item: str
    integration: str = ""

    def is_release(self, branch: str) -> bool:
        """Say whether the branch is one a release item names, the integration branch aside."""
        return branch != self.integration and any(fits(item, branch) for item in self.release)

    def release_branches(self, known: Iterable[str]) -> list[str]:
        """Return the known branches the release items name, each once.

        Outcomes: the branches in the items' order, and by name under an item that ends in a
        star; an item with no star is its own branch, known or not; the integration branch is
        no release branch, also where an item names it or fits it.
        """
        listed = sorted(set(known))
        found: list[str] = []
        for item in self.release:
            fitting = [b for b in listed if fits(item, b)] if item.endswith("*") else [item]
            found += [b for b in fitting if b not in found and b != self.integration]
        return found

    def is_gated(self, branch: str) -> bool:
        """Say whether a release item or a protected item names the branch, integration aside."""
        return branch != self.integration and any(fits(item, branch) for item in self.protected)

    def gated_branches(self, known: Iterable[str]) -> list[str]:
        """Return the known branches a release item or a protected item names, by name."""
        return [branch for branch in sorted(set(known)) if self.is_gated(branch)]

    def protected_alone(self, known: Iterable[str]) -> list[str]:
        """Return the branches the protected items name that no release item names, each once.

        Outcomes: the known branches under an item that ends in a star, and an item with no
        star as its own branch, known or not; no release branch and no integration branch.
        """
        listed = sorted(set(known))
        found: list[str] = []
        for item in self.protected:
            fitting = [b for b in listed if fits(item, b)] if item.endswith("*") else [item]
            found += [
                b
                for b in fitting
                if b not in found and b != self.integration and not self.is_release(b)
            ]
        return found

    def kind_of(self, branch: str) -> str:
        """Return what the scheme reads a branch as.

        Outcomes: integration branch; release branch; protected branch, for one a protected
        item names that no release item does; blank for another branch.
        """
        if branch == self.integration:
            return "integration branch"
        if self.is_release(branch):
            return "release branch"
        return "protected branch" if self.is_gated(branch) else ""

    def unfitted(self, known: Iterable[str]) -> list[str]:
        """Return the release items that end in a star and fit no known release branch."""
        listed = set(known) - {self.integration}
        return [
            item
            for item in self.release
            if item.endswith("*") and not any(fits(item, b) for b in listed)
        ]

    def work_item_of(self, branch: str) -> int | None:
        """Return the work item a branch's name gives, or None where it gives none.

        Outcomes: a name of digits alone is the work item; else the digits the scheme's
        pattern finds in the name; None with no pattern, and where the pattern finds none.
        """
        if branch.isdigit():
            return int(branch)
        if not self.work_item:
            return None
        found = re.search(self.work_item, branch)
        digits = (found.group(1) if found else "") or ""
        return int(digits) if digits.isdigit() else None


def of(settings: settings_module.Settings, repository: str) -> Scheme:
    """Return a repository's scheme.

    Outcomes: the release branches its own table names, as a list or as the one
    release_branch line, else the branching section's; the protected branches its own table
    names, else the branching section's, then each release branch item they lack; the
    branching section's pattern for a work item; its integration branch, which is no release
    branch; no branch for a name the file lacks.
    """
    wanted = settings_module.folded(repository)
    own = next(
        (
            lines
            for name, lines in settings.repository_lines.items()
            if settings_module.folded(name) == wanted
        ),
        None,
    )
    shared = settings.branching
    if own is None:
        return Scheme((), (), shared.work_item_in_branch)
    release = (
        own.release_branches
        or ((own.release_branch,) if own.release_branch else ())
        or shared.release_branches
    )
    listed = own.protected_branches or shared.protected_branches
    protected = (*listed, *(b for b in release if b not in listed))
    return Scheme(release, protected, shared.work_item_in_branch, own.integration_branch)


class Line(NamedTuple):
    """A repository's integration branch, which the records of the branch's decisions name."""

    repository: str
    branch: str


ON_LINE = "repository = ? COLLATE NOCASE AND branch = ?"


def line_of(settings: settings_module.Settings) -> Line:
    """Return the integration branch of the repository the settings name, with the repository."""
    return Line(settings.require_repository(), settings.integration_branch)
