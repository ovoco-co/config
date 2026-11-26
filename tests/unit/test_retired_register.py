"""cm-kit keeps no configuration item numbers; CMDB-kit gives them on its records."""

from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.record import restart, walk
from cmkit.store import store, types


@pytest.mark.parametrize("verb", ["issue", "items"])
def test_the_register_commands_are_ones_the_kit_does_not_have(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], verb: str
) -> None:
    with pytest.raises(SystemExit) as stopped:
        cli.main(["--workspace", str(tmp_path), "record", verb, "anything"])
    assert stopped.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_a_settings_file_with_a_record_section_is_refused_naming_it(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n[record]\nitem_prefix = "CI"\n'
    )
    with pytest.raises(settings.BadSettingsFile, match="no section record"):
        settings.load(tmp_path)


def test_no_record_type_or_new_table_is_the_register(tmp_path: Path) -> None:
    assert "configuration_item" not in {t.name for t in types.RECORD_TYPES}
    store.create(tmp_path)
    assert "configuration_item" not in store.status(tmp_path)


def test_the_restart_and_the_walk_do_not_name_the_register() -> None:
    assert "configuration_item" not in restart.DECISIONS
    assert all(
        "configuration_item" not in [table for _, table in tables] for _, tables in walk.OTHER_WORK
    )
