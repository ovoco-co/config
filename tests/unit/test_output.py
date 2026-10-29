from pathlib import Path

from cmkit import output


def test_output_folder_is_created_under_the_workspace_folder_on_first_use(tmp_path: Path) -> None:
    folder = output.folder(tmp_path / "output")
    assert folder == tmp_path / "output"
    assert folder.is_dir()


def test_report_path_is_reports_loader_time_json(tmp_path: Path) -> None:
    path = output.report_path(tmp_path / "output", "work-items", "2026-10-10T20:00:00Z")
    assert path == tmp_path / "output" / "reports" / "work-items-20261010-200000.json"
    assert path.parent.is_dir()
