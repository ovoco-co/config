"""Tag an exported release in the form the manual gives development teams.

An export to main is an engineering release, so its tag is `Release-`, the product, the version,
`-ER-B`, and the build number, which starts at 1 for each version. The tag is annotated, and a
version that has a tag already, in this form or in the `v<version>` form of tags up to cm-kit
0.17.2 and atcv1 0.2.12, gets no second one. ATC's local build `<release>+local.<n>` is build n
of that release.
"""

import re
import subprocess
from pathlib import Path

FORM = "Release-{product}-{version}-ER-B{build}"
LOCAL = re.compile(r"^(\d+\.\d+\.\d+)\+local\.(\d+)$")


def name(product: str, version: str, build: int) -> str:
    """Return the tag's name for build `build` of a product's version."""
    return FORM.format(product=product, version=version, build=build)


def _git(folder: Path, *words: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(folder), *words], capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        raise RuntimeError(f"git {' '.join(words)}: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout


def _tagged(folder: Path, *patterns: str) -> bool:
    return bool(_git(folder, "tag", "--list", *patterns).strip())


def _annotate(folder: Path, tag_name: str, message: str) -> str:
    _git(folder, "tag", "-a", tag_name, "-m", message)
    return tag_name


def tag(folder: Path, product: str, version: str, message: str) -> str | None:
    """Tag HEAD as build 1 of the version, and return the name, or None where it has a tag."""
    if _tagged(folder, name(product, version, 1).removesuffix("1") + "*", f"v{version}"):
        return None
    return _annotate(folder, name(product, version, 1), message)


def atc_build(build: str) -> tuple[str, int] | None:
    """Return the release and build number of ATC's local build, or None for a release."""
    found = LOCAL.match(build)
    return (found.group(1), int(found.group(2))) if found else None


def tag_atc_build(folder: Path, build: str) -> str | None:
    """Tag HEAD with ATC's local build, and return the name, or None where it has a tag."""
    parts = atc_build(build)
    if parts is None:
        return None
    tag_name = name("ATC", *parts)
    if _tagged(folder, tag_name):
        return None
    return _annotate(folder, tag_name, f"ATC {parts[0]}, build {parts[1]}: the wheel atc-{build}")
