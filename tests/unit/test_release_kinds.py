from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.release import kinds
from tests.unit.status_store import TYPES, WORKSPACE

FORMS = {"Engineering": "Release-.*-ER-B[0-9]+", "Post": "Release-.*-FR-B[0-9]+", "Any": ".*"}


def test_the_type_is_the_first_form_that_matches_the_whole_name() -> None:
    assert kinds.kind("Release-1.0.0-ER-B1", FORMS) == "Engineering"
    assert kinds.kind("Release-1.0.0-FR-B2", FORMS) == "Post"
    assert kinds.kind("scratch", FORMS) == "Any"


def test_a_form_that_matches_part_of_the_name_does_not_count() -> None:
    forms = {"Engineering": "Release-.*-ER-B[0-9]+"}
    assert kinds.kind("old-Release-1.0.0-ER-B1", forms) == ""
    assert kinds.kind("Release-1.0.0-ER-B1-redo", forms) == ""
    assert kinds.kind("scratch", {}) == ""


def test_a_form_that_is_no_pattern_raises_naming_its_line() -> None:
    with pytest.raises(kinds.BadForm) as error:
        kinds.kind("x", {"Broken": "Release-("})
    assert str(error.value).startswith(
        "Settings file release.types.Broken is not a valid pattern: "
    )


def test_the_settings_read_the_forms_in_file_order(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + TYPES)
    s = settings_module.load(tmp_path)
    assert list(s.release_types.items()) == [
        ("Engineering", "Release-.*-ER-B[0-9]+"),
        ("Post", "Release-.*-FR-B[0-9]+"),
    ]
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    assert settings_module.load(tmp_path).release_types == {}
