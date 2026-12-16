"""Each package ships the files it reads at run time."""

from importlib import resources

import pytest

pytest.importorskip("cmdbkit")
from cmdbkit import start  # noqa: E402


def test_the_cmdb_package_ships_its_uaf_model() -> None:
    assert start.kit_folder(start.kit_places()) is not None


def test_the_cmdb_package_ships_the_assistant_rules() -> None:
    assert (resources.files("cmdbkit") / "assistant-rules.md").is_file()
