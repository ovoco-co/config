"""The test workspace's settings file, with another code repository named in it."""

HEADER = "[code.repositories]\n"


def with_repository(text: str, repository: str, branch: str) -> str:
    """Return the settings file's text with the repository named under code.repositories.

    Outcomes: the line goes last in the file's own section where it has one, since a second
    section of that name makes the file invalid and the kit reads the repositories in the
    file's order; the section is added at the end otherwise.
    """
    line = f'"{repository}" = "{branch}"\n'
    if HEADER not in text:
        return text + "\n" + HEADER + line
    start = text.index(HEADER) + len(HEADER)
    end = text.find("\n[", start)
    end = len(text) if end == -1 else end + 1
    body = text[start:end].rstrip("\n") + "\n" if text[start:end].strip() else ""
    return text[:start] + body + line + ("\n" if end < len(text) else "") + text[end:]
