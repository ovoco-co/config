"""The CMDB signs in as the workspace does: its database section, unless the cmdb section says."""

from pathlib import Path

import pytest

pytest.importorskip("cmdbkit")
from cmdbkit import settings  # noqa: E402

APP = """format = 2

[workspace]
name = "t"
network = "local"

[database]
server = "sql01"
port = 1499
user = "cm_app"
password_variable = "CM_DATABASE_PASSWORD"
cm_database = "cm_program"
"""


def _workspace(tmp_path: Path, local: str) -> Path:
    (tmp_path / "settings.toml").write_text(APP, encoding="utf-8")
    (tmp_path / "cm-local.toml").write_text(local, encoding="utf-8")
    (tmp_path / "cmdb" / "model").mkdir(parents=True)
    return tmp_path


def test_the_cmdb_signs_in_to_the_workspace_s_database(tmp_path: Path) -> None:
    found = settings.load(
        _workspace(tmp_path, '[database]\ncertificate = "none"\n\n[cmdb]\nmodel = "model"\n')
    )
    assert (found.server, found.port, found.database) == ("sql01", 1499, "cm_program")
    assert (found.user, found.password_variable, found.certificate) == (
        "cm_app",
        "CM_DATABASE_PASSWORD",
        "none",
    )


def test_a_cmdb_line_takes_the_place_of_the_database_section_s(tmp_path: Path) -> None:
    found = settings.load(_workspace(tmp_path, '[cmdb]\nmodel = "model"\ndatabase = "cmdb_own"\n'))
    assert (found.server, found.database) == ("sql01", "cmdb_own")


def test_a_workspace_naming_no_database_is_refused(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('format = 2\n[workspace]\nname = "t"\n', "utf-8")
    (tmp_path / "cm-local.toml").write_text('[cmdb]\nmodel = "model"\n', encoding="utf-8")
    (tmp_path / "cmdb" / "model").mkdir(parents=True)
    with pytest.raises(settings.Refused, match="names no CM database: run cm database settings"):
        settings.load(tmp_path)
