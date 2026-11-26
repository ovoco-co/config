"""The gate's pytest plugin: it records skipped tests and writes into the real workspaces."""

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

_skips: list[dict[str, str]] = []
_writes: list[dict[str, str]] = []
_running = {"test": ""}
# the real workspaces, as named when the session starts, before any test's setup removes them
_named = [
    os.path.abspath(os.environ[name])
    for name in ("CM_WORKSPACE", "CMDB_WORKSPACE")
    if os.environ.get(name)
]
_folders = [os.path.normcase(folder) for folder in _named]


def _reason(report: pytest.TestReport) -> str:
    """Return the reason pytest gives for a skipped test."""
    if isinstance(report.longrepr, tuple):
        return str(report.longrepr[2]).removeprefix("Skipped: ")
    return str(report.longrepr)


def _inside(path: object) -> str:
    """Return the path when it lies in a real workspace, or nothing."""
    if not isinstance(path, (str, bytes, os.PathLike)):
        return ""
    text = os.fsdecode(path)
    found = os.path.normcase(os.path.abspath(text))
    for folder in _folders:
        if found == folder or found.startswith(folder + os.sep):
            return text
    return ""


def _audit(event: str, args: tuple[Any, ...]) -> None:
    """Record a write into a real workspace with the test that made it."""
    path = ""
    if event == "open" and len(args) > 1:
        mode = args[1]
        if isinstance(mode, str) and any(letter in mode for letter in "wax+"):
            path = _inside(args[0])
    elif event in ("os.remove", "os.rmdir", "os.mkdir", "shutil.rmtree", "sqlite3.connect"):
        path = _inside(args[0]) if args else ""
    elif event == "os.rename" and len(args) > 1:
        path = _inside(args[0]) or _inside(args[1])
    if path:
        _writes.append({"test": _running["test"], "path": path})


def _listing() -> dict[str, tuple[int, int]]:
    """Return each file in the real workspaces with its size and change time."""
    found = {}
    for folder in _named:
        for root, _, names in os.walk(folder):
            for name in names:
                path = os.path.join(root, name)
                try:
                    status = os.stat(path)
                except OSError:
                    continue
                found[path] = (status.st_size, status.st_mtime_ns)
    return found


if _folders:
    sys.addaudithook(_audit)
# the listing before any test runs, to catch a write a child process makes, which no hook sees
_before = _listing()


def pytest_runtest_protocol(item: pytest.Item) -> None:
    """Note the test about to run, so a write it makes is named with it."""
    _running["test"] = item.nodeid


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    """Record a test that pytest reports as skipped, with its reason."""
    if report.skipped:
        _skips.append({"node": report.nodeid, "reason": _reason(report)})


def pytest_sessionfinish(session: pytest.Session) -> None:
    """Write the skipped tests and the workspace writes to the files the gate names."""
    record = os.environ.get("KIT_GATE_SKIPS")
    if record:
        Path(record).write_text(json.dumps(_skips, indent=2), encoding="utf-8")
    writes = os.environ.get("KIT_GATE_WRITES")
    if writes:
        after = _listing()
        named = {os.path.normcase(write["path"]) for write in _writes}
        changed = sorted(
            path for path in set(_before) | set(after) if _before.get(path) != after.get(path)
        )
        for path in changed:
            if os.path.normcase(path) not in named:
                _writes.append({"test": "", "path": path})
        Path(writes).write_text(json.dumps(_writes, indent=2), encoding="utf-8")
