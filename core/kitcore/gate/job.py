"""The Windows job: push source to the server, which queues the job, once TFSJobAgent is running."""

import subprocess
import sys
from collections.abc import Callable
from typing import TextIO


def windows_service() -> str:
    """Return TFSJobAgent's status as Windows reports it, or nothing where it cannot be read."""
    if sys.platform != "win32":
        return ""
    done = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "(Get-Service TFSJobAgent).Status"],
        capture_output=True,
        text=True,
    )
    return done.stdout.strip() if done.returncode == 0 else ""


def push_job(
    service: Callable[[], str],
    git: Callable[[list[str]], object],
    out: TextIO,
    dry_run: bool = False,
) -> int:
    """Push source to the remote ado when the job agent service runs, and return the exit code."""
    state = service()
    if not state:
        out.write(
            "TFSJobAgent cannot be checked on this system, so the job is not queued from here\n"
        )
        return 3
    if state != "Running":
        out.write(
            "TFSJobAgent is stopped, so the job would not be queued; start it with "
            "Start-Service TFSJobAgent, then run push-job again\n"
        )
        return 3
    if dry_run:
        out.write("dry run: would run git push ado source, which queues the job\n")
        return 0
    git(["push", "ado", "source"])
    return 0
