"""The state of the repository's tree before a run: uncommitted files and stale build output."""

from fnmatch import fnmatchcase


def uncommitted(porcelain: str) -> list[str]:
    """Return the paths in a `git status --porcelain` listing that a commit does not hold."""
    paths = [line[3:] for line in porcelain.splitlines() if line.strip()]
    return [path for path in paths if not path.startswith("evidence/")]


def build_output(porcelain: str, patterns: tuple[str, ...]) -> list[str]:
    """Return the ignored paths in an ignored-files listing that a step would read."""
    paths = [line[3:].rstrip("/") for line in porcelain.splitlines() if line.startswith("!! ")]
    return [path for path in paths if any(_matches(path, pattern) for pattern in patterns)]


def _matches(path: str, pattern: str) -> bool:
    """Return whether a path matches a pattern, where a leading **/ also matches the top level."""
    return fnmatchcase(path, pattern) or fnmatchcase(path, pattern.removeprefix("**/"))
