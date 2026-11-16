from pathlib import Path

import pytest
from kitcore.workspace import Layout, UnknownFile, Workspace

LAYOUT = Layout(
    files={"store": "record.db", "settings": "settings.toml"},
    output_files={"records": "records", "evidence": "evidence"},
)


def test_a_workspace_file_is_under_the_folder(tmp_path: Path) -> None:
    assert Workspace(LAYOUT, tmp_path).path("store") == tmp_path / "record.db"


def test_an_output_file_is_under_the_output_folder(tmp_path: Path) -> None:
    assert Workspace(LAYOUT, tmp_path).path("records") == tmp_path / "output" / "records"


def test_the_output_folder_is_output_unless_moved(tmp_path: Path) -> None:
    assert Workspace(LAYOUT, tmp_path).output == tmp_path / "output"
    moved = Workspace(LAYOUT, tmp_path, tmp_path / "elsewhere")
    assert moved.output == tmp_path / "elsewhere"
    assert moved.path("evidence") == tmp_path / "elsewhere" / "evidence"


def test_an_unknown_file_is_refused_naming_it(tmp_path: Path) -> None:
    with pytest.raises(UnknownFile, match="The workspace layout has no file named reports"):
        Workspace(LAYOUT, tmp_path).path("reports")


def test_a_name_in_both_lists_is_refused() -> None:
    with pytest.raises(ValueError, match="store is named twice"):
        Layout(files={"store": "a"}, output_files={"store": "b"})


def test_a_layout_can_be_hashed() -> None:
    assert hash(LAYOUT) == hash(
        Layout(files=dict(LAYOUT.files), output_files=dict(LAYOUT.output_files))
    )


def test_a_layout_keeps_its_files_when_the_callers_table_changes(tmp_path: Path) -> None:
    files = {"store": "record.db"}
    layout = Layout(files=files)
    files["store"] = "other.db"
    assert Workspace(layout, tmp_path).path("store") == tmp_path / "record.db"


def test_the_backups_folder_is_in_the_workspace_folder(tmp_path: Path) -> None:
    assert Workspace(LAYOUT, tmp_path).backups == tmp_path / "backups"


def test_layouts_with_the_same_files_are_equal_and_hash_alike() -> None:
    same = Layout(files=dict(LAYOUT.files), output_files=dict(LAYOUT.output_files))
    assert same == LAYOUT and hash(same) == hash(LAYOUT)
    assert Layout(files={"store": "other.db"}) != LAYOUT
    assert LAYOUT != "record.db"
