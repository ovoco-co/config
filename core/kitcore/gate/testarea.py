"""The test area: the file of variables the integration tests read, and what it must name."""

import socket
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TestArea:
    """The test area file's path, its variables, and the names of the secrets it lists."""

    path: Path
    variables: dict[str, str]
    secret_names: tuple[str, ...]


def check_area(environ: Mapping[str, str]) -> tuple[TestArea | None, str]:
    """Return the test area the environment names, or None and the one-line reason it cannot."""
    named = environ.get("CM_TEST_ENV", "")
    if not named:
        return None, "CM_TEST_ENV is not set; it names the test area file"
    path = Path(named)
    if not path.is_file():
        return None, f"no test area file at {path}"
    variables = parse(path.read_text(encoding="utf-8"))
    certificate = variables.get("CMDB_TEST_CERTIFICATE", "")
    if certificate and not Path(certificate).is_file():
        return None, f"no certificate at {certificate}; CMDB_TEST_CERTIFICATE names it"
    for name, value in variables.items():
        if _looks_like_a_path(value) and not Path(value).exists():
            return None, f"{name} names {value}, which does not exist on this system"
    host, port = variables.get("CMDB_TEST_SERVER", ""), variables.get("CMDB_TEST_PORT", "")
    if host and port and not _reachable(host, int(port)):
        return None, f"the database server at {host}:{port} cannot be reached"
    secrets = tuple(variables.get("TEST_SECRETS", "").split())
    return TestArea(path, variables, secrets), ""


def _reachable(host: str, port: int) -> bool:
    """Return whether a TCP connection to the host and port opens within five seconds."""
    try:
        with socket.create_connection((host, port), timeout=5):
            return True
    except OSError:
        return False


def parse(text: str) -> dict[str, str]:
    """Return the NAME=value lines of a test area file, without comments or quotes."""
    variables: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            name, value = line.split("=", 1)
            variables[name.strip()] = value.strip().strip("\"'")
    return variables


def _looks_like_a_path(value: str) -> bool:
    """Return whether a value is an absolute path on Linux or on Windows."""
    return value.startswith("/") or (len(value) > 2 and value[1] == ":" and value[2] in "\\/")


def leftovers(databases: list[str], files: list[str], prefixes: tuple[str, ...]) -> list[str]:
    """Return the databases and backup files an earlier test run left, by their test prefixes."""
    found = [f"database {name}" for name in databases if name.startswith(prefixes)]
    return found + [f"backup file {name}" for name in files if name.startswith(prefixes)]
