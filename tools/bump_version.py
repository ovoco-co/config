"""Move every package of the repository to one new version.

    python tools/bump_version.py 0.26.0

It writes VERSION, each package's __version__, and each pin one package has on another, so
the four packages always share the release number tests/test_versions.py checks.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONED = {
    "kit-core": "packages/core/src/kitcore/__init__.py",
    "cm-kit": "packages/cm/src/cmkit/__init__.py",
    "cmdb-kit": "packages/cmdb/src/cmdbkit/__init__.py",
    "cm-kit-platform": "packages/platform/src/cm_platform/__init__.py",
}
PINS = re.compile(r'"((?:kit-core|cm-kit|cmdb-kit)(?:\[[a-z]+\])?)==[^"]+"')


def bump(version: str) -> list[Path]:
    """Write the version everywhere the repository states it, and return the files written."""
    written = [ROOT / "VERSION"]
    (ROOT / "VERSION").write_text(f"{version}\n", encoding="utf-8", newline="\n")
    for module in VERSIONED.values():
        path = ROOT / module
        text = re.sub(
            r'^__version__ = "[^"]+"',
            f'__version__ = "{version}"',
            path.read_text("utf-8"),
            count=1,
            flags=re.MULTILINE,
        )
        path.write_text(text, encoding="utf-8", newline="\n")
        written.append(path)
    for path in sorted((ROOT / "packages").glob("*/pyproject.toml")):
        text = PINS.sub(lambda m: f'"{m.group(1)}=={version}"', path.read_text("utf-8"))
        path.write_text(text, encoding="utf-8", newline="\n")
        written.append(path)
    chart = ROOT / "deploy" / "helm" / "cm-kit" / "Chart.yaml"
    text = re.sub(r"^version: .*$", f"version: {version}", chart.read_text("utf-8"), flags=re.M)
    text = re.sub(r"^appVersion: .*$", f'appVersion: "{version}"', text, flags=re.MULTILINE)
    chart.write_text(text, encoding="utf-8", newline="\n")
    written.append(chart)
    return written


def main(argv: list[str]) -> int:
    """Bump to the version the argument gives."""
    if len(argv) != 1 or not re.fullmatch(r"\d+\.\d+\.\d+(?:[a-z0-9.+-]*)", argv[0]):
        print("usage: python tools/bump_version.py <version>, such as 0.26.0", file=sys.stderr)
        return 2
    for path in bump(argv[0]):
        print(f"Wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
