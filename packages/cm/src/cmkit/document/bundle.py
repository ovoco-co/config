"""Build a Git bundle from a release tag for delivery, and check it later."""

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import checksum, output
from cmkit import settings as settings_module
from cmkit.database import records
from cmkit.errors import Failure
from cmkit.release import history

COLUMNS = ["Tag", "Commit", "File", "Built at", "Result"]


class Refused(Failure):
    """The bundle cannot be built; the message says why."""


@dataclass
class Built:
    """A bundle as built: its file, its checksum, and the commit its tag marks."""

    tag: str
    commit: str
    file: Path
    sha256: str
    large: list[str] = field(default_factory=list)


def _git(repository: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(repository), *args], capture_output=True, text=True, check=False
        )
    except FileNotFoundError as error:
        raise Refused("git is not on the path") from error


def _safe(tag: str) -> str:
    return "".join(c if c.isalnum() or c in "._-" else "-" for c in tag)


def large_files(repository: Path, tag: str) -> list[str]:
    """Return the files at the tag that are Git Large File Storage pointers.

    A bundle has the pointer and leaves the file itself out, so a delivery needs these files
    beside the bundle.
    """
    found = _git(
        repository,
        "grep",
        "-l",
        "-I",
        "--all-match",
        "-e",
        "^version https://git-lfs.github.com/spec/v1$",
        "-e",
        "^oid sha256:[0-9a-f]\\{64\\}$",
        tag,
        "--",
    )
    return sorted(line.split(":", 1)[1] for line in found.stdout.splitlines() if ":" in line)


def build(
    settings: settings_module.Settings, tag: str, repository: Path, at: str, dry_run: bool
) -> Built:
    """Bundle the tag's history from a clone, verify the bundle, and record its checksum.

    Outcomes: built and recorded in place of an earlier bundle of the tag; Refused for a folder
    that is no Git repository, a tag the repository lacks, or a bundle Git cannot verify.
    """
    if not repository.is_dir() or _git(repository, "rev-parse", "--git-dir").returncode != 0:
        raise Refused(f"{repository} is not a Git repository")
    marked = _git(repository, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")
    if marked.returncode != 0:
        raise Refused(f"Tag {tag} is not in the repository at {repository}")
    commit = marked.stdout.strip()
    file = settings.output_folder / "bundles" / f"{_safe(tag)}.bundle"
    recorded = history.tag_row(tag, "commit_id")
    if recorded and str(recorded[0]) != commit:
        raise Refused(
            f"Tag {tag} marks {str(recorded[0])[:8]} in the record and {commit[:8]} in the"
            f" clone at {repository}; fetch the tags into the clone, or load the tags again"
        )
    shown = output.shown(file, settings.folder).casefold()
    other = next(
        (
            r["tag"]
            for r in records.current().facts.rows("delivery_bundle")
            if str(r["file"]).casefold() == shown and r["tag"] != tag
        ),
        None,
    )
    if other:
        raise Refused(f"The bundle of {other} has the filename {file.name} already")
    if dry_run:
        return Built(tag, commit, file, "", large_files(repository, tag))
    file.parent.mkdir(parents=True, exist_ok=True)
    for args in (
        ("bundle", "create", str(file.resolve()), tag),
        ("bundle", "verify", str(file.resolve())),
    ):
        done = _git(repository, *args)
        if done.returncode != 0:
            raise Refused(f"git {args[0]} {args[1]} failed: {done.stderr.strip()}")
    found = checksum.of(file)
    session = records.current()
    session.facts.replace(
        "delivery_bundle",
        [
            {
                "tag": tag,
                "commit_id": commit,
                "file": output.shown(file, settings.folder),
                "sha256": found,
                "built_at": at,
            }
        ],
        {"tag": tag},
    )
    session.commit()
    return Built(tag, commit, file, found, large_files(repository, tag))


def rows(folder: Path) -> list[dict[str, Any]]:
    """Return each recorded bundle with the state of its file: intact, altered, or missing."""
    found = [
        (r["tag"], r["commit_id"], r["file"], r["sha256"], r["built_at"])
        for r in sorted(
            records.current().facts.rows("delivery_bundle"),
            key=lambda r: (str(r["built_at"]), str(r["tag"])),
        )
    ]
    result = []
    for tag, commit, file, sha256, at in found:
        path = folder / file
        if not path.is_file():
            state = "missing"
        else:
            state = "intact" if checksum.of(path) == sha256 else "altered"
        result.append(dict(zip(COLUMNS, (tag, str(commit)[:8], file, at, state), strict=True)))
    return result


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a bundle file is altered or missing."""
    return any(r["Result"] != "intact" for r in rows)
