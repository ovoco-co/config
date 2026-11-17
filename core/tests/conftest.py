"""Test wheels made on the spot, for the environment and the wheel check."""

import base64
import hashlib
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

MAIN = "import sys\n\n\ndef main():\n    sys.exit(int(sys.argv[1]) if len(sys.argv) > 1 else 0)\n"


def _line(path: str, data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
    return f"{path},sha256={digest},{len(data)}"


def wheel(folder: Path, name: str, version: str, script: str = "", data: bool = False) -> Path:
    """Write a pure wheel of one package into a folder and return its path."""
    package = name.replace("-", "_")
    info = f"{package}-{version}.dist-info"
    files = {
        f"{package}/__init__.py": MAIN.encode(),
        f"{info}/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n".encode(),
        f"{info}/WHEEL": b"Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\n"
        b"Tag: py3-none-any\n",
    }
    if data:
        files[f"{package}-{version}.data/scripts/tool"] = b"#!python\n"
    if script:
        files[f"{info}/entry_points.txt"] = (
            f"[console_scripts]\n{script} = {package}:main\n".encode()
        )
    record = [_line(item, content) for item, content in files.items()] + [f"{info}/RECORD,,"]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{package}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(path, "w") as archive:
        for item, content in files.items():
            archive.writestr(item, content)
        archive.writestr(f"{info}/RECORD", "\n".join(record) + "\n")
    return path


@pytest.fixture
def make_wheel() -> Callable[..., Path]:
    """Return the function that writes a test wheel."""
    return wheel
