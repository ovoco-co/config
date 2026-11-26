"""The certificate a connection to SQL Server is encrypted and checked with."""

from pathlib import Path
from typing import Any

import pytds
import pytds.login
import pytest
from kitcore import sqlserver as database

from cmkit import settings
from cmkit.errors import Failure
from cmkit.warehouse import command

BASE = '[workspace]\nname = "Demo"\nnetwork = "office"\n'
WAREHOUSE = '[warehouse]\nserver = "db.example.com"\ncm_database = "CM"\nuser = "loader"\n'
PLANNER = (
    '[designs.Planner]\nserver = "db.example.com"\nuser = "reader"\n'
    'designed = "Planner_Design"\ndelivered = "Planner"\n'
)
SECRET = "not-a-real-password"


def load(tmp_path: Path, lines: str) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(BASE + lines)
    return settings.load(tmp_path)


def certificate(tmp_path: Path) -> Path:
    path = tmp_path / "company-root.cer"
    path.write_text("-----BEGIN CERTIFICATE-----\n-----END CERTIFICATE-----\n")
    return path


class Sspi:
    """Stands in for the driver's Windows sign-in, which constructs only on Windows."""

    def __init__(self, **given: Any) -> None:
        self.given = given


def test_the_warehouse_certificate_line_is_kept_on_the_warehouse_place(tmp_path: Path) -> None:
    path = certificate(tmp_path)
    found = load(tmp_path, WAREHOUSE + f"certificate = {str(path)!r}\n")
    assert found.warehouse_place.certificate == str(path)


def test_a_designs_certificate_line_is_kept_on_its_place(tmp_path: Path) -> None:
    path = certificate(tmp_path)
    found = load(tmp_path, PLANNER + f"certificate = {str(path)!r}\n")
    assert found.require_design("Planner").place.certificate == str(path)


def test_a_relative_certificate_path_is_read_from_the_workspace_folder(tmp_path: Path) -> None:
    certificate(tmp_path)
    found = load(tmp_path, WAREHOUSE + 'certificate = "company-root.cer"\n')
    assert found.warehouse_place.certificate == str(tmp_path / "company-root.cer")


def test_without_the_line_the_place_has_no_certificate(tmp_path: Path) -> None:
    assert load(tmp_path, WAREHOUSE).warehouse_place.certificate == ""


def test_a_sql_login_with_the_certificate_gives_cafile_and_the_host_check(tmp_path: Path) -> None:
    path = certificate(tmp_path)
    place = load(tmp_path, WAREHOUSE + f"certificate = {str(path)!r}\n").warehouse_place
    assert database.sign_in(place, {"CM_WAREHOUSE_PASSWORD": SECRET}) == {
        "user": "loader",
        "password": SECRET,
        "cafile": str(path),
        "validate_host": True,
    }


def test_windows_sign_in_with_the_certificate_gives_cafile_and_the_host_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pytds.login, "SspiAuth", Sspi)
    path = certificate(tmp_path)
    lines = WAREHOUSE + f'authentication = "windows"\ncertificate = {str(path)!r}\n'
    found = database.sign_in(load(tmp_path, lines).warehouse_place, {})
    assert isinstance(found.pop("auth"), Sspi)
    assert found == {"cafile": str(path), "validate_host": True}


def test_without_the_certificate_the_arguments_have_no_cafile(tmp_path: Path) -> None:
    place = load(tmp_path, WAREHOUSE).warehouse_place
    assert "cafile" not in database.sign_in(place, {"CM_WAREHOUSE_PASSWORD": SECRET})


def test_an_absent_certificate_file_is_refused_naming_it(tmp_path: Path) -> None:
    missing = tmp_path / "no-such.cer"
    place = load(tmp_path, WAREHOUSE + f"certificate = {str(missing)!r}\n").warehouse_place
    with pytest.raises(Failure) as caught:
        database.sign_in(place, {"CM_WAREHOUSE_PASSWORD": SECRET})
    assert str(caught.value) == f"No certificate file: {missing}"


def refuse(**_: object) -> None:
    raise OSError("certificate verify failed")


def test_a_refused_connection_with_the_certificate_says_what_to_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pytds, "connect", refuse)
    path = certificate(tmp_path)
    place = load(tmp_path, WAREHOUSE + f"certificate = {str(path)!r}\n").warehouse_place
    with pytest.raises(Failure) as caught:
        with database.connect(place, "Warehouse", {"CM_WAREHOUSE_PASSWORD": SECRET}):
            pass
    assert str(caught.value) == (
        "Cannot reach Warehouse on db.example.com:1433: certificate verify failed. Check that"
        f" {path} is the certificate of the authority that signed the server's certificate,"
        " and that the server line, db.example.com, is the name on the server's certificate"
    )


def test_the_rebuild_login_keeps_the_certificate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = certificate(tmp_path)
    lines = WAREHOUSE + f'rebuild_user = "rebuilder"\ncertificate = {str(path)!r}\n'
    found = load(tmp_path, lines)
    assert command.rebuild_place(found).certificate == str(path)
    assert command.rebuild_place(found).user == "rebuilder"


def test_warehouse_settings_writes_the_certificate_line(tmp_path: Path) -> None:
    path = certificate(tmp_path)
    plain = load(tmp_path, "")
    code, text = command.write_settings(
        plain, server="db.example.com", cm_database="CM", user="loader", certificate=str(path)
    )
    assert code == 0 and f"certificate = {str(path)!r}".replace("'", '"') in text
    assert settings.load(tmp_path).warehouse_place.certificate == str(path)


def _joined_workspace(tmp_path: Path, local: str) -> Path:
    from tests.unit.test_settings_join import APP

    (tmp_path / "settings.toml").write_text(APP)
    (tmp_path / "cm-local.toml").write_text(local)
    return tmp_path


def _joined(folder: Path) -> settings.Settings:
    from tests.unit.test_settings_join import DATA_VIEWER, _reader

    return settings.load_joined(folder, _reader({"Data-Viewer": DATA_VIEWER}))


def test_warehouse_settings_on_the_split_layout_puts_the_certificate_in_the_local_file(
    tmp_path: Path,
) -> None:
    (tmp_path / "certs").mkdir()
    (tmp_path / "ws").mkdir()
    path = certificate(tmp_path / "certs")
    folder = _joined_workspace(
        tmp_path / "ws", '[clones]\n"Data-Viewer" = "C:/cm/projects/Data-Viewer"\n'
    )
    code, text = command.write_settings(
        _joined(folder),
        server="db.example.com",
        cm_database="CM",
        authentication="windows",
        certificate=str(path),
    )
    assert code == 0
    app = (folder / "settings.toml").read_text()
    local = (folder / "cm-local.toml").read_text()
    assert "[warehouse]" in app and 'server = "db.example.com"' in app
    assert "certificate" not in app
    assert "[warehouse]" in local and str(path).replace("\\", "/") in local.replace("\\\\", "/")
    found = _joined(folder)
    assert found.warehouse_place.certificate == str(path)
    assert "cm-local.toml" in text


def test_warehouse_settings_on_the_split_layout_refuses_a_local_warehouse_section(
    tmp_path: Path,
) -> None:
    folder = _joined_workspace(tmp_path, '[warehouse]\ncertificate = "C:/x.cer"\n')
    app = (folder / "settings.toml").read_text()
    with pytest.raises(Failure, match="cm-local.toml has a warehouse section already"):
        command.write_settings(
            _joined(folder), server="db.example.com", cm_database="CM", certificate="C:/y.cer"
        )
    assert (folder / "settings.toml").read_text() == app
