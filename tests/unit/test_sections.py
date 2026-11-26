"""The settings file's sections: those the kit reads, one it does not know, and a retired one."""

from pathlib import Path

import pytest

from cmkit import settings, settings_check
from tests.unit.test_settings import MINIMAL, write_workspace
from tests.unit.test_settings_check import ROUTE, _clean_app, _facts
from tests.unit.test_settings_join import DATA_VIEWER


def test_a_section_the_kit_does_not_read_is_refused_naming_it(tmp_path: Path) -> None:
    folder = write_workspace(tmp_path, MINIMAL + '\n[deployment]\nsite = "north"\n').parent
    with pytest.raises(settings.BadSettingsFile, match="no section deployment"):
        settings.load(folder)


def test_a_line_a_section_does_not_have_is_refused_naming_it(tmp_path: Path) -> None:
    folder = write_workspace(tmp_path, MINIMAL + '\n[release]\nsites = ["north"]\n').parent
    with pytest.raises(settings.BadSettingsFile, match="no line release.sites"):
        settings.load(folder)


def test_a_retired_section_is_read_past_naming_the_release_that_retired_it() -> None:
    body = ROUTE + '\n[platform]\ndata_folder = "cmdb"\n'
    faults = settings_check.faults(
        _clean_app(),
        _facts(files={"Data-Viewer": DATA_VIEWER, "Route-Planner": body}),
        "2026-11-15",
    )
    assert [(f.repository, f.kind, f.line) for f in faults] == [
        ("Route-Planner", "Retired section", "platform")
    ]
    assert "since cm-kit 0.13.0" in faults[0].detail
    assert settings.repository_placement("Route-Planner", {"platform": {"data_folder": "x"}}) == []
