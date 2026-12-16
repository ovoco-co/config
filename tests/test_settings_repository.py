"""cm settings repository: a repository's section added to the app's settings file."""

from pathlib import Path

import pytest

from cmkit.configuration import repository
from cmkit.errors import Failure

APP = """format = 2

[workspace]
name = "t"
network = "local"

[work_tracking]
collection = "https://dev.azure.com/example"

[settings]
repository = "app"

[repositories."app"]
project = "Demo"
integration_branch = "main"
"""


def _folder(tmp_path: Path) -> Path:
    (tmp_path / "settings.toml").write_text(APP, encoding="utf-8")
    return tmp_path


def test_a_repository_is_added_in_the_first_one_s_project(tmp_path: Path) -> None:
    shown = repository.add(_folder(tmp_path), "billing", "develop", None)
    assert '[repositories."billing"]\nproject = "Demo"\nintegration_branch = "develop"' in shown
    text = (tmp_path / "settings.toml").read_text(encoding="utf-8")
    assert text.endswith('integration_branch = "develop"\n')


def test_a_listed_repository_is_refused_whatever_its_capitals(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    with pytest.raises(Failure, match="lists app already"):
        repository.add(folder, "APP", "main", None)
    assert (folder / "settings.toml").read_text(encoding="utf-8") == APP


def test_a_file_the_kit_then_cannot_read_is_put_back(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    with pytest.raises(Failure, match="the settings file is as it was"):
        repository.add(folder, "billing", "", "Demo")
    assert (folder / "settings.toml").read_text(encoding="utf-8") == APP
