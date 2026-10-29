"""A commit's line counts and its diff against its first parent, read from a clone with Git."""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from cmkit.errors import Failure


@dataclass(frozen=True)
class Count:
    """The lines a commit added to a file and removed from it; None for a binary file."""

    added: int | None
    removed: int | None


class NotAClone(Exception):
    """The folder the settings file names as the clone is not a Git repository."""


def check(clone: Path) -> None:
    """Raise NotAClone where the folder is not a Git repository."""
    if _git(clone, None, "rev-parse", "--git-dir").returncode != 0:
        raise NotAClone(f"Settings file code.clone {clone} is not a Git repository")


def _number(text: str) -> int | None:
    return None if text == "-" else int(text)


def parse(output: str) -> dict[str, Count]:
    """Return each file's counts from `git show --numstat -z`, a renamed file under its new path.

    Outcomes: a file's added and removed lines; None for both where Git gives `-`, a binary file;
    a renamed file, whose entry has an empty path and then the old and the new path, under the new.
    """
    found: dict[str, Count] = {}
    parts = output.split("\0")
    at = 0
    while at < len(parts) and parts[at].strip("\n"):
        added, removed, path = parts[at].lstrip("\n").split("\t", 2)
        if path:
            at += 1
        else:
            path = parts[at + 2]
            at += 3
        found[path] = Count(_number(added), _number(removed))
    return found


def _git(clone: Path, header: str | None, *args: str) -> subprocess.CompletedProcess[str]:
    extra = ["-c", f"http.extraHeader={header}"] if header else []
    try:
        return subprocess.run(
            ["git", "-C", str(clone), *extra, *args], capture_output=True, text=True, check=False
        )
    except FileNotFoundError as error:
        raise Failure("git is not on the path") from error


EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def _held(clone: Path, header: str | None, commit: str) -> bool:
    """Say whether the clone has the commit, fetching it from its origin where it lacks it."""
    if _git(clone, None, "cat-file", "-e", f"{commit}^{{commit}}").returncode == 0:
        return True
    return _git(clone, header, "fetch", "-q", "origin", commit).returncode == 0


def counts(clone: Path, commit: str, header: str | None) -> dict[str, Count] | None:
    """Return the commit's counts against its first parent, fetching what the clone lacks.

    Outcomes: the counts of a commit the clone holds or fetches, against its first parent, or
    against nothing for a commit with no parent; None where the clone's origin does not give
    the commit or its first parent. The parent is named, so a commit at the edge of a shallow
    clone is counted against it and not against an empty tree.
    """
    before = _parent(clone, commit, header)
    if before is None:
        return None
    shown = _git(clone, None, "diff", "--numstat", "-z", before, commit)
    return parse(shown.stdout) if shown.returncode == 0 else None


def _parent(clone: Path, commit: str, header: str | None) -> str | None:
    """Return the commit's first parent, or the empty tree for none; None where one is not got."""
    if not _held(clone, header, commit):
        return None
    body = _git(clone, None, "cat-file", "-p", commit).stdout
    parents = [
        line.split()[1]
        for line in body.split("\n\n", 1)[0].splitlines()
        if line.startswith("parent ")
    ]
    if parents and not _held(clone, header, parents[0]):
        return None
    return parents[0] if parents else EMPTY_TREE


def shown(clone: Path, commit: str, header: str | None, paths: list[str]) -> str | None:
    """Return the commit's diff against its first parent for the paths, with full context.

    Outcomes: the diff of each file under the paths the commit changed, empty where it changed
    none; None where the clone's origin does not give the commit or its first parent.
    """
    before = _parent(clone, commit, header)
    if before is None:
        return None
    found = _git(clone, None, "diff", "-U100000", before, commit, "--", *paths)
    return found.stdout if found.returncode == 0 else None
