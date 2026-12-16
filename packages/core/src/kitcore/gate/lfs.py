"""The LFS check: no file kept in Git Large File Storage, and no rule that would keep one."""


def lfs_hits(files: dict[str, bytes]) -> list[str]:
    """Return each LFS rule and LFS pointer file among a repository's tracked files, by path."""
    hits = []
    for path, content in files.items():
        if path.rsplit("/", 1)[-1] == ".gitattributes":
            for number, line in enumerate(content.decode("utf-8", "replace").splitlines(), 1):
                if "filter=lfs" in line.split():
                    hits.append(f"{path}:{number}: {line.strip()}")
        elif content.startswith(b"version https://git-lfs.github.com/spec/"):
            hits.append(f"{path}: an LFS pointer file")
    return hits
