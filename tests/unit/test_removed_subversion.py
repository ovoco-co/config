"""The conversion from Subversion is a script outside the kit; the kit keeps the control commit."""

from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.record import model, restart, walk
from tests.unit import status_store


@pytest.mark.parametrize("verb", [[], ["accounts"], ["authors", "p.csv"], ["convert"], ["push"]])
def test_subversion_is_a_command_the_kit_does_not_have(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], verb: list[str]
) -> None:
    with pytest.raises(SystemExit) as stopped:
        cli.main(["--workspace", str(tmp_path), "subversion", *verb])
    assert stopped.value.code == 2
    assert "invalid choice: 'subversion'" in capsys.readouterr().err


def test_a_settings_file_with_a_subversion_section_is_refused_naming_it(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n[subversion]\nurl = "svn://x"\n'
    )
    with pytest.raises(settings.BadSettingsFile, match="no section subversion"):
        settings.load(tmp_path)


def test_the_model_has_no_subversion_module() -> None:
    assert "Subversion" not in {m.name for m in model.MODULES}


def test_the_walk_has_no_subversion_to_git_section() -> None:
    assert "Subversion To Git" not in {name for name, _ in walk.OTHER_WORK}


def test_the_restart_lists_and_empties_a_subversion_output_folder_as_any_other(
    tmp_path: Path,
) -> None:
    status_store.loaded(tmp_path)
    (tmp_path / "output" / "subversion").mkdir(parents=True)
    (tmp_path / "output" / "subversion" / "authors.txt").write_text("a = A <a@x>\n")
    found = settings.load(tmp_path)
    assert ("subversion", 1) in restart.listing(found).output
    assert "output/subversion" not in [name for name, _ in restart.listing(found).kept]
    restart.empty(found)
    assert list((tmp_path / "output").iterdir()) == []
