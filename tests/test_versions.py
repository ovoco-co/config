"""The repository's packages share one release number, the one VERSION states."""

import re
import tomllib
from pathlib import Path

import cmdbkit
import kitcore

import cm_platform
import cmkit

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def test_every_package_states_the_repository_s_version() -> None:
    for module in (kitcore, cmkit, cmdbkit, cm_platform):
        assert module.__version__ == VERSION, module.__name__


def test_every_pin_on_another_package_names_the_repository_s_version() -> None:
    for path in sorted((ROOT / "packages").glob("*/pyproject.toml")):
        project = tomllib.loads(path.read_text(encoding="utf-8"))["project"]
        listed = [*project.get("dependencies", [])]
        for extra in project.get("optional-dependencies", {}).values():
            listed += extra
        for pin in listed:
            found = re.fullmatch(r"(kit-core|cm-kit|cmdb-kit)(\[[a-z]+\])?==(.+)", pin)
            if found:
                assert found.group(3) == VERSION, f"{path}: {pin}"


def test_the_chart_states_the_repository_s_version() -> None:
    chart = (ROOT / "deploy" / "helm" / "cm-kit" / "Chart.yaml").read_text(encoding="utf-8")
    assert f"\nversion: {VERSION}\n" in chart
    assert f'\nappVersion: "{VERSION}"\n' in chart
