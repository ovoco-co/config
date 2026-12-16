"""cm database settings: the CM database named once, in the database section."""

import tomllib
from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.database import setup
from cmkit.errors import Failure

START = [
    "record",
    "start",
    "--collection",
    "https://ado.example/DefaultCollection",
    "--project",
    "Example Project",
    "--repository",
    "app=develop",
]


def test_the_section_goes_into_the_app_s_file_and_the_certificate_local(isolated: Path) -> None:
    assert cli.main(START) == 0
    code, _ = setup.write(isolated, "sql.example", "CM", user="kit", certificate="ca.pem")
    assert code == 0
    app = tomllib.loads((isolated / "settings.toml").read_text(encoding="utf-8"))
    assert app["database"] == {"server": "sql.example", "user": "kit", "cm_database": "CM"}
    local = tomllib.loads((isolated / "cm-local.toml").read_text(encoding="utf-8"))
    assert local["database"] == {"certificate": "ca.pem"}
    found = settings.load_app(isolated)
    assert found.require_cm_database() == "CM"
    assert found.cm_database_place.server == "sql.example"
    assert found.warehouse_place == found.cm_database_place
    assert found.warehouse_database == "CM" and found.warehouse_schema == "wh"


def test_a_sql_sign_in_with_no_user_puts_the_files_back(isolated: Path) -> None:
    assert cli.main(START) == 0
    before = (isolated / "settings.toml").read_text(encoding="utf-8")
    with pytest.raises(Failure, match="database.user"):
        setup.write(isolated, "sql.example", "CM")
    assert (isolated / "settings.toml").read_text(encoding="utf-8") == before
    assert not (isolated / "cm-local.toml").exists()
