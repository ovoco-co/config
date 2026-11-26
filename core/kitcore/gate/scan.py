"""The scan of shipped lines: what a shipped file must not hold, named by pattern, never by text."""

import re
import subprocess
import sys
from collections.abc import Mapping, Sequence

PATTERNS = [
    ("specification reference", re.compile(r"\b(?:FR|SC|SD)-\d{3}\b|\bspecs/\d{3}")),
    ("program name", re.compile(r"internal/rules\.py|\bREFERENCE\b|\bPROGRAM\b")),
    # an Azure DevOps personal access token: 52 characters of base32 in lower case
    ("token", re.compile(r"\b[a-z2-7]{52}\b")),
    # a value written in place: quoted, or after an equals sign with no space; not code or prose
    (
        "password",
        re.compile(
            r"""(?i)\bpassword\s*[=:]\s*["'][^"']+["']|\bpassword=[^\s"'(\[{.,;]+(?=[\s;&,]|$)"""
        ),
    ),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "home or WSL path",
        # an account given as a placeholder in angle brackets is no hit
        re.compile(r"(?i)[a-z]:\\Users\\[^<\\\s]+|/home/\w|/mnt/[a-z]/|\\\\wsl(?:\.localhost|\$)"),
    ),
]


def own_addresses() -> list[str]:
    """Return this computer's own IPv4 addresses, leaving out loopback and link-local ones."""
    if sys.platform == "win32":
        command = [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-NetIPAddress -AddressFamily IPv4).IPAddress",
        ]
    else:
        command = ["hostname", "-I"]
    try:
        listed = subprocess.run(command, capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return []
    return [a for a in listed if "." in a and not a.startswith(("127.", "169.254."))]


def words_from(environ: Mapping[str, str], addresses: Sequence[str] = ()) -> list[tuple[str, str]]:
    """Return the names of this computer and its account, and its addresses, read at run time."""
    found = [
        ("computer name", environ.get("COMPUTERNAME", "")),
        ("account name", environ.get("USERNAME") or environ.get("USER") or ""),
        # the workspace variables are not read: they name the manual's documented folders
        *(("IP address", address) for address in addresses),
    ]
    return [(kind, value) for kind, value in found if value]


def scan_files(files: dict[str, str], words: list[tuple[str, str]]) -> list[str]:
    """Return each line of the files that holds something a shipped file must not, by pattern."""
    patterns = PATTERNS + [
        (kind, re.compile(rf"(?i)(?<!\w){re.escape(value)}(?!\w)")) for kind, value in words
    ]
    hits = []
    for path, text in files.items():
        for number, line in enumerate(text.splitlines(), 1):
            for kind in dict.fromkeys(kind for kind, pattern in patterns if pattern.search(line)):
                hits.append(f"{path}:{number}: {kind}")
    return hits
