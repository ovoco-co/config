import json
from pathlib import Path

import pytest

from cmkit import __version__, settings, settings_check, settings_split
from cmkit import workspace as workspace_module
from cmkit.record import export
from tests.unit.test_record_export import stocked
from tests.unit.test_settings_check import _clean_app, _facts, _kinds
from tests.unit.test_settings_join import APP, DATA_VIEWER, LOCAL, _joined
from tests.unit.test_settings_split import SINGLE


def _parsed(text: str, tmp_path: Path) -> settings.Settings:
    return settings.parse(text, tmp_path / "settings.toml")


def test_a_single_file_reads_the_same_with_its_format_line(tmp_path: Path) -> None:
    assert _parsed("format = 1\n" + SINGLE, tmp_path) == _parsed(SINGLE, tmp_path)


def test_an_apps_file_reads_the_same_with_its_format_line(tmp_path: Path) -> None:
    plain = _joined(tmp_path / "a")
    assert _joined(tmp_path / "a", app="format = 2\n" + APP) == plain


def test_a_local_and_a_repository_file_read_the_same_with_their_format_lines(
    tmp_path: Path,
) -> None:
    plain = _joined(tmp_path / "a")
    marked = _joined(
        tmp_path / "a",
        files={"Data-Viewer": "format = 1\n" + DATA_VIEWER},
        local="format = 1\n" + LOCAL,
    )
    assert marked == plain


def _workspaces(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()


@pytest.fixture(autouse=True)
def _folders(tmp_path: Path) -> None:
    _workspaces(tmp_path)


@pytest.mark.parametrize("value", ["0", '"2"', "1.5", "-1", "true"])
def test_a_format_that_is_not_a_whole_number_of_1_or_more_is_refused(
    value: str, tmp_path: Path
) -> None:
    with pytest.raises(
        settings.BadSettingsFile, match="format has to be a whole number, 1 or more"
    ):
        _parsed(f"format = {value}\n" + SINGLE, tmp_path)


def test_a_settings_file_of_a_later_format_is_refused_naming_the_formats(tmp_path: Path) -> None:
    folder = tmp_path / "a"
    (folder / "settings.toml").write_text("format = 3\n" + APP)
    before = sorted(p.name for p in folder.iterdir())
    with pytest.raises(
        settings.BadSettingsFile,
        match=(
            rf"is format 3; cm-kit {__version__} reads formats 1 to 2 of it\."
            " Install the cm-kit release that wrote it"
        ),
    ):
        settings.load_joined(folder, lambda p, r, b: DATA_VIEWER)
    assert sorted(p.name for p in folder.iterdir()) == before


def test_a_repository_file_of_a_later_format_is_refused_naming_its_one_format(
    tmp_path: Path,
) -> None:
    with pytest.raises(
        settings.BadSettingsFile,
        match=rf"is format 2; cm-kit {__version__} reads format 1 of it",
    ):
        _joined(tmp_path / "a", files={"Data-Viewer": "format = 2\n" + DATA_VIEWER})


def test_a_local_file_of_a_later_format_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings.BadSettingsFile, match="cm-local.toml is format 4"):
        _joined(tmp_path / "a", local="format = 4\n" + LOCAL)


def test_format_1_with_a_repositories_section_is_refused(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile, match="says format 1, but it has a repositories section"
    ):
        _joined(tmp_path / "a", app="format = 1\n" + APP)


def test_format_2_without_a_repositories_section_is_refused(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile, match="says format 2, but it has no repositories section"
    ):
        _parsed("format = 2\n" + SINGLE, tmp_path)


def test_a_single_file_of_a_later_format_is_refused(tmp_path: Path) -> None:
    folder = tmp_path / "a"
    (folder / "settings.toml").write_text("format = 9\n" + SINGLE)
    with pytest.raises(settings.BadSettingsFile, match="is format 9"):
        settings.load(folder)


def test_start_writes_format_1_first_and_it_reads_back(tmp_path: Path) -> None:
    text = settings.start_text({"name": "Demo", "network": "east"})
    assert text.startswith("format = 1\n")
    assert _parsed(text, tmp_path).name == "Demo"


def test_split_writes_each_files_format_first() -> None:
    made = settings_split.split(SINGLE)
    assert made.app.startswith("format = 2\n")
    assert made.local.startswith("format = 1\n")
    assert all(text.startswith("format = 1\n") for text in made.repositories.values())


def test_what_split_writes_reads_back_as_the_apps_file(tmp_path: Path) -> None:
    made = settings_split.split(SINGLE)
    folder = tmp_path / "a"
    (folder / "settings.toml").write_text(made.app)
    (folder / "cm-local.toml").write_text(made.local)
    assert settings.read_app(folder)["repositories"]


def test_the_check_reports_a_repository_file_of_a_later_format() -> None:
    found = settings_check.faults(
        _clean_app(), _facts(files={"Data-Viewer": "format = 2\n" + DATA_VIEWER}), "2026-11-15"
    )
    assert ("Data-Viewer", "Later format") in _kinds(found)
    assert any("format 2" in f.detail for f in found if f.kind == "Later format")


def test_the_check_reports_a_bad_format_line_as_a_bad_file() -> None:
    found = settings_check.faults(
        _clean_app(), _facts(files={"Data-Viewer": 'format = "one"\n' + DATA_VIEWER}), "2026-11-15"
    )
    assert ("Data-Viewer", "Bad file") in _kinds(found)


def test_the_check_takes_a_repository_file_with_its_format_line() -> None:
    found = settings_check.faults(
        _clean_app(), _facts(files={"Data-Viewer": "format = 1\n" + DATA_VIEWER}), "2026-11-15"
    )
    assert ("Data-Viewer", "Wrong file") not in _kinds(found)
    assert ("Data-Viewer", "Bad file") not in _kinds(found)


def test_the_manifest_gives_its_format_and_the_kit(tmp_path: Path) -> None:
    out = tmp_path / "out"
    export.write(stocked(tmp_path / "a"), out, [], "Demo", "high")
    stated = json.loads((out / export.MANIFEST).read_text())
    assert stated["format"] == 1
    assert stated["kit"] == __version__


def test_an_earlier_manifest_with_no_format_is_read(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / export.MANIFEST).write_text(json.dumps({"files": [{"file": "work_item.csv"}]}))
    assert export.earlier(out) == {"work_item.csv"}


def test_a_manifest_of_a_later_format_is_refused(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / export.MANIFEST).write_text(json.dumps({"format": 2, "files": []}))
    with pytest.raises(export.Refused, match=rf"is format 2; cm-kit {__version__} reads format 1"):
        export.earlier(out)


def test_the_format_line_is_no_line_of_a_section() -> None:
    data = {"format": 1, "workspace": {"name": "A"}}
    assert workspace_module.FORMATS.take(data, "settings.toml", "settings") == 1
    assert "format" not in data


def test_the_warehouse_load_refuses_a_manifest_of_a_later_format(tmp_path: Path) -> None:
    from cmkit.errors import Failure
    from cmkit.warehouse import export as warehouse_export

    folder = tmp_path / "a"
    (folder / export.MANIFEST).write_text(json.dumps({"format": 2, "files": []}))
    with pytest.raises(Failure, match=rf"is format 2; cm-kit {__version__} reads format 1"):
        warehouse_export.manifest_of(folder)


def test_a_manifest_that_is_not_an_object_is_refused_as_no_exports(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / export.MANIFEST).write_text(json.dumps("format 1"))
    with pytest.raises(export.Refused, match="which no export wrote"):
        export.earlier(out)


def test_format_1_with_repositories_written_as_a_list_names_the_section(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile, match="says format 1, but it has a repositories section"
    ):
        _parsed("format = 1\nrepositories = []\n" + SINGLE, tmp_path)


def test_the_check_reads_no_pipeline_from_a_repository_file_of_a_later_format() -> None:
    assert settings_check._build_name(DATA_VIEWER, {}) == "Data-Viewer build"
    assert settings_check._build_name("format = 2\n" + DATA_VIEWER, {}) == ""
