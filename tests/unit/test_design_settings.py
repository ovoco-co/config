"""The settings file's designs section: where each database's two designs are read from."""

from pathlib import Path

import pytest

from cmkit import settings

BASE = '[workspace]\nname = "Demo"\nnetwork = "office"\n'
PLANNER = '[designs.Planner]\nserver = "db-host"\nuser = "reader"\n'
BOTH = 'designed = "Planner_Design"\ndelivered = "Planner"\n'


def load(tmp_path: Path, lines: str) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(BASE + lines)
    return settings.load(tmp_path)


def test_a_designs_section_gives_its_databases_and_sign_in_with_the_defaults(
    tmp_path: Path,
) -> None:
    found = load(tmp_path, PLANNER + BOTH).require_design("Planner")
    assert (found.designed, found.delivered) == ("Planner_Design", "Planner")
    assert found.place == settings.SqlServer("db-host", 1433, "sql", "reader", "CM_DESIGN_PASSWORD")


def test_a_designs_section_takes_its_port_sign_in_and_password_variable(tmp_path: Path) -> None:
    lines = '[designs.Planner]\nserver = "db-host"\nport = 14335\nauthentication = "windows"\n'
    found = load(tmp_path, lines + 'password_variable = "PLN"\n' + BOTH).require_design("Planner")
    assert found.place == settings.SqlServer("db-host", 14335, "windows", "", "PLN")


def test_a_database_with_no_section_is_named(tmp_path: Path) -> None:
    with pytest.raises(settings.SettingMissing, match=r"^Settings file names no designs\.Ledger$"):
        load(tmp_path, PLANNER + BOTH).require_design("Ledger")


@pytest.mark.parametrize("line", ["server", "designed", "delivered", "user"])
def test_a_section_lacking_a_line_the_reading_needs_names_it(tmp_path: Path, line: str) -> None:
    lines = PLANNER + BOTH
    lines = "".join(one + "\n" for one in lines.splitlines() if not one.startswith(f"{line} ="))
    with pytest.raises(
        settings.SettingMissing, match=rf"^Settings file names no designs\.Planner\.{line}$"
    ):
        load(tmp_path, lines).require_design("Planner")


def test_a_windows_sign_in_needs_no_user(tmp_path: Path) -> None:
    lines = '[designs.Planner]\nserver = "db-host"\nauthentication = "windows"\n' + BOTH
    assert load(tmp_path, lines).require_design("Planner").place.user == ""


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("colour = 1", "has no line designs.Planner.colour"),
        ("port = 0", "designs.Planner.port has to be a whole number, 1 to 65535"),
        ('authentication = "kerberos"', "designs.Planner.authentication has to be sql or windows"),
        ("designed = 3", "designs.Planner.designed has to be text in quotation marks"),
    ],
)
def test_a_wrong_line_in_a_designs_section_is_refused_naming_it(
    tmp_path: Path, line: str, message: str
) -> None:
    lines = '[designs.Planner]\nserver = "db-host"\nuser = "reader"\n' + line + "\n"
    with pytest.raises(settings.BadSettingsFile, match=message):
        load(tmp_path, lines)


def test_a_designs_line_that_is_not_a_section_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings.BadSettingsFile, match="designs.Planner has to be a section"):
        load(tmp_path, '[designs]\nPlanner = "db-host"\n')


def test_the_warehouse_place_is_its_own_lines(tmp_path: Path) -> None:
    lines = '[warehouse]\nserver = "wh"\nport = 1434\nuser = "loader"\ncm_database = "CM"\n'
    found = load(tmp_path, lines)
    assert found.warehouse_place == settings.SqlServer(
        "wh", 1434, "sql", "loader", "CM_WAREHOUSE_PASSWORD"
    )


def test_a_designs_section_names_its_script_folders_as_a_list(tmp_path: Path) -> None:
    lines = PLANNER + BOTH + 'folders = ["Planner/database", "Viewer/database"]\n'
    found = load(tmp_path, lines)
    assert found.require_design("Planner").folders == ("Planner/database", "Viewer/database")
    assert found.require_folders("Planner") == ("Planner/database", "Viewer/database")


def test_the_audit_needs_the_folders_and_names_the_line(tmp_path: Path) -> None:
    with pytest.raises(
        settings.SettingMissing, match=r"^Settings file names no designs\.Planner\.folders$"
    ):
        load(tmp_path, PLANNER + BOTH).require_folders("Planner")


def test_folders_that_are_not_a_list_are_refused(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile, match=r"designs\.Planner\.folders has to be a list"
    ):
        load(tmp_path, PLANNER + BOTH + 'folders = "Planner/database"\n')


def test_a_folder_is_read_from_the_top_of_the_repository_whatever_its_slashes(
    tmp_path: Path,
) -> None:
    lines = PLANNER + BOTH + 'folders = ["/Planner/database", "Viewer\\\\database", "./X/"]\n'
    found = load(tmp_path, lines).require_folders("Planner")
    assert found == ("Planner/database", "Viewer/database", "X")


def test_an_empty_folder_is_refused_naming_the_line(tmp_path: Path) -> None:
    with pytest.raises(
        settings.BadSettingsFile,
        match=r"^Settings file designs\.Planner\.folders has an empty folder; name each folder"
        r" from the top of the repository$",
    ):
        load(tmp_path, PLANNER + BOTH + 'folders = ["Planner/database", ""]\n')
