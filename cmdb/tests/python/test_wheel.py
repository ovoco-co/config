import subprocess
import sys
import zipfile
from pathlib import Path

import cmdbkit

ROOT = Path(__file__).resolve().parents[2]


def built(folder: Path) -> Path:
    """Build the kit's wheel into a folder, and return the wheel."""
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            str(ROOT),
            "--no-deps",
            "--no-build-isolation",
            "--wheel-dir",
            str(folder),
            "-q",
        ],
        check=True,
    )
    return next(folder.glob("cmdb_kit-*.whl"))


def test_the_wheel_carries_the_kits_model(tmp_path: Path) -> None:
    names = zipfile.ZipFile(built(tmp_path)).namelist()
    share = [n for n in names if "/data/share/cmdb-kit/schema/uaf/" in n]
    assert any(n.endswith("/schema-structure.json") for n in share)
    assert any("/schema/uaf/data/" in n for n in share)


def test_the_wheel_is_named_for_the_version_the_command_shows(tmp_path: Path) -> None:
    assert built(tmp_path).name.startswith(f"cmdb_kit-{cmdbkit.__version__}-")
