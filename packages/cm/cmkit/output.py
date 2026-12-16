"""Output folder and report paths under the workspace folder."""

from pathlib import Path

from kitcore.messages import message_of


def folder(path: Path) -> Path:
    """Create the output folder on first use and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def report_path(out: Path, loader: str, time: str) -> Path:
    """Return reports/<loader>-<time>.json under the output folder, creating reports."""
    return _numbered(out, "reports", loader, time)


def evidence_path(out: Path, name: str, time: str) -> Path:
    """Return evidence/<name>-<time>.json under the output folder, creating evidence."""
    return _numbered(out, "evidence", name, time)


def _numbered(out: Path, kind: str, name: str, time: str) -> Path:
    """Return a path no file has yet, counting on from -2 within one second."""
    place = folder(out) / kind
    place.mkdir(exist_ok=True)
    stamp = time.replace("-", "").replace(":", "").replace("T", "-").rstrip("Z")
    path = place / f"{name}-{stamp}.json"
    count = 1
    while path.exists():
        count += 1
        path = place / f"{name}-{stamp}-{count}.json"
    return path


def shown(path: Path, folder: Path) -> str:
    """Return the path as the store keeps it: under the workspace folder where it is, else whole."""
    try:
        return path.relative_to(folder).as_posix()
    except ValueError:
        return str(path)


def ready(out: Path, dry_run: bool) -> None:
    """Make the reports folder before a load writes the store, so a load cannot half finish."""
    if not dry_run:
        (folder(out) / "reports").mkdir(exist_ok=True)


def keep(out: Path, loader: str, time: str, body: str) -> str:
    """Write a load's report file; return a line that says so where it could not be written."""
    try:
        report_path(out, loader, time).write_text(body, encoding="utf-8", newline="\n")
    except OSError as error:
        return f"The load is done, but its report file could not be written: {message_of(error)}"
    return ""


def with_note(text: str, note: str) -> str:
    """Return the text with the note on a line after it, where there is one."""
    return f"{text}\n{note}" if note else text


def file_safe(text: str) -> str:
    """Return the text as it appears in a file name, with each other character a hyphen."""
    return "".join(c if c.isalnum() or c in "._-" else "-" for c in text)
