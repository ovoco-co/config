"""The project a command's `--project` chose: the records its reports read are that project's."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Scope:
    """One project and its repositories, the records a report reads under --project."""

    project: str
    repositories: tuple[str, ...]


_SCOPE: list[Scope] = []


def scope(chosen: Scope | None) -> None:
    """Show the records read from now on for the project chosen, or for every project."""
    _SCOPE.clear()
    if chosen is not None:
        _SCOPE.append(chosen)


def chosen_scope() -> Scope | None:
    """Return the project the records read now are shown for, or None for every project."""
    return _SCOPE[0] if _SCOPE else None
