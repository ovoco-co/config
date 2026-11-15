import json
from pathlib import Path

import pytest

from cmkit import settings, settings_show
from tests.unit.test_settings_join import APP, DATA_VIEWER, LOCAL


def _joined(tmp_path: Path) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(APP)
    (tmp_path / "cm-local.toml").write_text(LOCAL)
    files = {"Data-Viewer": DATA_VIEWER}
    return settings.load_joined(tmp_path, lambda p, r, b: files.get(r))


def test_show_lists_each_line_with_its_file(tmp_path: Path) -> None:
    text = settings_show.text(_joined(tmp_path), "data-viewer")
    assert "Layout: joined" in text
    assert "svd.system" in text and "cm-repository.toml" in text
    assert "clones.Data-Viewer" in text and "cm-local.toml" in text


def test_show_lists_the_branch_policies_after_the_lines(tmp_path: Path) -> None:
    text = settings_show.text(_joined(tmp_path), "Data-Viewer")
    policies = text.split("Branch policies:")[1]
    assert "feature/*" in policies
    assert "The developer" in policies


def test_show_as_json_gives_the_lines_and_the_policies(tmp_path: Path) -> None:
    found = json.loads(settings_show.text(_joined(tmp_path), "Data-Viewer", as_json=True))
    assert found["layout"] == "joined"
    assert {"line": "svd.system", "value": "Data Viewer", "file": "cm-repository.toml"} in found[
        "lines"
    ]
    assert found["branch_policies"]["feature/*"]["owner"] == "The developer"


def test_show_of_a_repository_the_settings_do_not_list_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings_show.NotListed, match="The settings list no repository Other"):
        settings_show.text(_joined(tmp_path), "Other")


def test_show_of_a_single_file_names_the_layout(tmp_path: Path) -> None:
    single = settings.parse(
        '[workspace]\nname = "A"\nnetwork = "b"\n\n'
        '[code.repositories.R]\nintegration_branch = "m"\n',
        tmp_path / "settings.toml",
    )
    text = settings_show.text(single, "R")
    assert "Layout: single file" in text
    assert "workspace.name" in text
    assert "Branch policies:" not in text


def test_show_of_a_single_file_refuses_a_repository_it_lacks(tmp_path: Path) -> None:
    single = settings.parse(
        '[workspace]\nname = "A"\nnetwork = "b"\n\n'
        '[code.repositories.R]\nintegration_branch = "m"\n',
        tmp_path / "settings.toml",
    )
    with pytest.raises(settings_show.NotListed):
        settings_show.text(single, "Other")


def test_show_says_a_repository_not_yet_moved_has_no_policies(tmp_path: Path) -> None:
    text = settings_show.text(_joined(tmp_path), "Route-Planner")
    assert "Branch policies: none; the repository has no cm-repository.toml" in text
