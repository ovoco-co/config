"""A commit's files, line counts, and changes, read from a clone with Git.

Git's output is read as UTF-8 with `core.quotePath` off, and names with `-z` where Git gives it,
so a path with spaces, dots, or letters outside ASCII comes as Git keeps it.
"""

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from cmkit.errors import Failure

HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")


@dataclass(frozen=True)
class Count:
    """The lines a commit added to a file and removed from it; None for a binary file."""

    added: int | None
    removed: int | None


class NotAClone(Failure):
    """The folder the settings file names as the clone is not a Git repository."""


class Missing(Failure):
    """The clone has no commit or tag of that name."""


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


def _run(
    clone: Path, header: str | None, *args: str, given: bytes | None = None
) -> subprocess.CompletedProcess[bytes]:
    extra = ["-c", f"http.extraHeader={header}"] if header else []
    try:
        return subprocess.run(
            ["git", "-C", str(clone), "-c", "core.quotePath=false", *extra, *args],
            input=given,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError as error:
        raise Failure("git is not on the path") from error


def _git(clone: Path, header: str | None, *args: str) -> subprocess.CompletedProcess[str]:
    done = _run(clone, header, *args)
    return subprocess.CompletedProcess(
        done.args,
        done.returncode,
        done.stdout.decode("utf-8", errors="replace"),
        done.stderr.decode("utf-8", errors="replace"),
    )


def _out(clone: Path, *args: str, given: bytes | None = None) -> bytes:
    """Return what Git writes, or raise Failure with what it said where it fails."""
    done = _run(clone, None, *args, given=given)
    if done.returncode:
        said = done.stderr.decode("utf-8", errors="replace").strip()
        raise Failure(f"git {args[0]} in {clone} failed: {said}")
    return done.stdout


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


def resolve(clone: Path, name: str) -> str:
    """Return the commit a name gives; raise Missing where the clone has none of that name."""
    try:
        found = _out(clone, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}")
    except Failure as error:
        raise Missing(f"The clone {clone} has no {name}; fetch it") from error
    return found.decode("ascii").strip()


def tree(clone: Path, commit: str, folders: tuple[str, ...]) -> list[tuple[str, str, int]]:
    """Return each blob under the folders at the commit: its path, its object id, its size."""
    listed = _out(clone, "ls-tree", "-r", "-z", "-l", commit, "--", *folders)
    found = []
    for entry in filter(None, listed.split(b"\0")):
        head, path = entry.split(b"\t", 1)
        _, kind, blob, size = head.split()
        if kind == b"blob":
            found.append((path.decode("utf-8"), blob.decode("ascii"), int(size)))
    return found


def blobs(clone: Path, ids: list[str]) -> dict[str, bytes]:
    """Return each blob's bytes by its object id, all read through one `cat-file --batch`."""
    if not ids:
        return {}
    out = _out(clone, "cat-file", "--batch", given=("\n".join(ids) + "\n").encode("ascii"))
    found: dict[str, bytes] = {}
    at = 0
    while at < len(out):
        end = out.index(b"\n", at)
        blob, _, size = out[at:end].split()
        start = end + 1
        found[blob.decode("ascii")] = out[start : start + int(size)]
        at = start + int(size) + 1
    return found


def between(clone: Path, first: str, last: str, folders: tuple[str, ...]) -> dict[str, Count]:
    """Return each changed file's added and removed lines from one commit to another."""
    said = _out(clone, "diff", "--numstat", "-z", first, last, "--", *folders)
    return parse(said.decode("utf-8"))


def hunks(
    clone: Path, first: str, last: str, folders: tuple[str, ...]
) -> dict[str, list[tuple[int, int]]]:
    """Return each changed file's blocks from one commit to another, as removed and added lines.

    Git ends a `---` or `+++` path that has a space with a tab, which is not part of the path.
    """
    said = _out(clone, "diff", "--unified=0", "--no-color", first, last, "--", *folders)
    found: dict[str, list[tuple[int, int]]] = {}
    path = ""
    for line in said.decode("utf-8", errors="replace").splitlines():
        if line.startswith("--- "):
            path = line[6:].rstrip("\t") if line.startswith("--- a/") else ""
        elif line.startswith("+++ "):
            path = line[6:].rstrip("\t") if line.startswith("+++ b/") else path
        elif path and (block := HUNK.match(line)):
            removed, added = (int(n) if n is not None else 1 for n in block.groups())
            found.setdefault(path, []).append((removed, added))
    return found


def merge_base(clone: Path, one: str, other: str) -> str | None:
    """Return the newest commit two names share, or None where they share none."""
    done = _run(clone, None, "merge-base", one, other)
    return (done.stdout.decode("ascii").strip() or None) if done.returncode == 0 else None


def is_ancestor(clone: Path, older: str, newer: str) -> bool:
    """Say whether one commit is the other or reached from it."""
    return _run(clone, None, "merge-base", "--is-ancestor", older, newer).returncode == 0


def merges(clone: Path, first: str, last: str) -> list[str]:
    """Return the merges on the first-parent line after one commit up to another, oldest first."""
    said = _out(clone, "rev-list", "--merges", "--first-parent", "--reverse", f"{first}..{last}")
    return said.decode("ascii").split()
