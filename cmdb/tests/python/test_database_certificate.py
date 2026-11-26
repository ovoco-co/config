"""The certificate a connection to SQL Server is encrypted and checked with."""

import datetime
import os
from pathlib import Path
from typing import Any

import pytds
import pytds.login
import pytest

from cmdbkit import database, settings

SETTINGS = """
[workspace]
name = "local"
network = "unclassified"

[database]
server = "{server}"
port = {port}
name = "master"
authentication = "{sign_in}"
user = "{user}"
password_variable = "{variable}"
rebuild_user = "rebuilder"
{certificate}
[model]
folder = "model"
"""
SECRET = "not-a-real-password"
SERVER = os.environ.get("CMDB_TEST_SERVER")


def load(tmp_path: Path, certificate: str = "", sign_in: str = "sql") -> settings.Settings:
    line = f"certificate = {certificate!r}\n" if certificate else ""
    text = SETTINGS.format(
        server="db.example.com",
        port=1433,
        sign_in=sign_in,
        user="cmdbkit",
        variable="CMDB_PASSWORD",
        certificate=line,
    )
    (tmp_path / "settings.toml").write_text(text)
    (tmp_path / "model").mkdir(exist_ok=True)
    return settings.load(tmp_path)


def certificate(tmp_path: Path) -> Path:
    path = tmp_path / "company-root.cer"
    path.write_text("-----BEGIN CERTIFICATE-----\n-----END CERTIFICATE-----\n")
    return path


class Sspi:
    """Stands in for the driver's Windows sign-in, which constructs only on Windows."""

    def __init__(self, **given: Any) -> None:
        self.given = given


def test_the_certificate_line_is_kept_on_the_settings(tmp_path: Path) -> None:
    path = certificate(tmp_path)
    assert load(tmp_path, str(path)).certificate == str(path)


def test_a_relative_certificate_path_is_read_from_the_workspace_folder(tmp_path: Path) -> None:
    certificate(tmp_path)
    assert load(tmp_path, "company-root.cer").certificate == str(tmp_path / "company-root.cer")


def test_without_the_line_the_settings_have_no_certificate(tmp_path: Path) -> None:
    assert load(tmp_path).certificate == ""


def test_the_rebuild_login_keeps_the_certificate(tmp_path: Path) -> None:
    path = certificate(tmp_path)
    rebuilt = settings.rebuilding(load(tmp_path, str(path)))
    assert (rebuilt.user, rebuilt.certificate) == ("rebuilder", str(path))


def test_a_sql_login_with_the_certificate_gives_cafile_and_the_host_check(tmp_path: Path) -> None:
    path = certificate(tmp_path)
    found = database.sign_in(load(tmp_path, str(path)), {"CMDB_PASSWORD": SECRET})
    assert found == {
        "user": "cmdbkit",
        "password": SECRET,
        "cafile": str(path),
        "validate_host": True,
    }


def test_windows_sign_in_with_the_certificate_gives_cafile_and_the_host_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pytds.login, "SspiAuth", Sspi)
    path = certificate(tmp_path)
    found = database.sign_in(load(tmp_path, str(path), "windows"), {})
    assert isinstance(found.pop("auth"), Sspi)
    assert found == {"cafile": str(path), "validate_host": True}


def test_without_the_certificate_the_arguments_have_no_cafile(tmp_path: Path) -> None:
    assert "cafile" not in database.sign_in(load(tmp_path), {"CMDB_PASSWORD": SECRET})


def test_an_absent_certificate_file_is_refused_naming_it(tmp_path: Path) -> None:
    missing = tmp_path / "no-such.cer"
    with pytest.raises(database.Refused) as caught:
        database.sign_in(load(tmp_path, str(missing)), {"CMDB_PASSWORD": SECRET})
    assert str(caught.value) == f"No certificate file: {missing}"


def refuse(**_: object) -> None:
    raise OSError("certificate verify failed")


def test_a_refused_connection_with_the_certificate_says_what_to_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pytds, "connect", refuse)
    path = certificate(tmp_path)
    with pytest.raises(database.Unreachable) as caught:
        with database.connect(load(tmp_path, str(path)), "CM", {"CMDB_PASSWORD": SECRET}):
            pass
    assert str(caught.value) == (
        "Cannot reach CM on db.example.com:1433: certificate verify failed. Check that"
        f" {path} is the certificate of the authority that signed the server's certificate,"
        " and that the server line, db.example.com, is the name on the server's certificate"
    )


def test_a_file_that_is_no_certificate_is_refused_before_connecting_naming_the_file(
    tmp_path: Path,
) -> None:
    path = tmp_path / "notes.cer"
    path.write_text("not a certificate")
    with pytest.raises(database.Unreachable) as caught:
        with database.connect(load(tmp_path, str(path)), "CM", {"CMDB_PASSWORD": SECRET}):
            pass
    assert f"Check that {path} is the certificate of the authority" in str(caught.value)


def test_a_folder_named_as_the_certificate_is_refused_as_no_file(tmp_path: Path) -> None:
    with pytest.raises(database.Refused) as caught:
        database.sign_in(load(tmp_path, str(tmp_path / "model")), {"CMDB_PASSWORD": SECRET})
    assert str(caught.value) == f"No certificate file: {tmp_path / 'model'}"


def test_a_password_with_a_quotation_mark_and_a_semicolon_reaches_the_driver_as_typed(
    tmp_path: Path,
) -> None:
    typed = "pa'ss\";word}"
    assert database.sign_in(load(tmp_path), {"CMDB_PASSWORD": typed})["password"] == typed


def live(tmp_path: Path, certificate: str = "") -> settings.Settings:
    line = f"certificate = {certificate!r}\n" if certificate else ""
    text = SETTINGS.format(
        server=SERVER,
        port=os.environ["CMDB_TEST_PORT"],
        sign_in="sql",
        user=os.environ["CMDB_TEST_USER"],
        variable="CMDB_TEST_PASSWORD",
        certificate=line,
    )
    (tmp_path / "settings.toml").write_text(text)
    (tmp_path / "model").mkdir(exist_ok=True)
    return settings.load(tmp_path)


def authority(folder: Path) -> Path:
    """Write the certificate of an authority that signed no certificate the server has."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Test Authority")])
    now = datetime.datetime.now(datetime.UTC)
    made = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    path = folder / "test-authority.cer"
    path.write_bytes(made.public_bytes(serialization.Encoding.PEM))
    return path


needs_server = [
    pytest.mark.integration,
    pytest.mark.skipif(not SERVER, reason="CMDB_TEST_SERVER names no SQL Server"),
]


@needs_server[0]
@needs_server[1]
def test_a_certificate_that_signed_nothing_the_server_has_is_refused_with_what_to_check(
    tmp_path: Path,
) -> None:
    file = authority(tmp_path)
    found = live(tmp_path, str(file))
    with pytest.raises(database.Unreachable) as caught:
        with database.connect(found, "master", os.environ):
            pass
    message = str(caught.value)
    assert message.startswith(f"Cannot reach master on {SERVER}:{found.port}: ")
    assert message.endswith(
        f"and that the server line, {SERVER}, is the name on the server's certificate"
    )


SIGNER = os.environ.get("CMDB_TEST_CERTIFICATE")
needs_signer = pytest.mark.skipif(
    not SIGNER,
    reason="CMDB_TEST_CERTIFICATE names no certificate of the authority that signed the"
    " test SQL Server's certificate",
)


@needs_server[0]
@needs_server[1]
@needs_signer
def test_a_connection_with_the_signing_authority_s_certificate_is_encrypted(
    tmp_path: Path,
) -> None:
    with database.connect(live(tmp_path, str(SIGNER)), "master", os.environ) as connection:
        found = database.query(
            connection,
            "SELECT encrypt_option FROM sys.dm_exec_connections WHERE session_id = @@SPID",
        )
    assert found == [("TRUE",)]


@needs_server[0]
@needs_server[1]
def test_a_connection_without_a_certificate_still_signs_in(tmp_path: Path) -> None:
    with database.connect(live(tmp_path), "master", os.environ) as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        assert cursor.fetchone()[0] == 1


@needs_server[0]
@needs_server[1]
def test_a_windows_sign_in_reaches_cm_test_as_the_windows_user(tmp_path: Path) -> None:
    text = SETTINGS.format(
        server=SERVER,
        port=os.environ["CMDB_TEST_PORT"],
        sign_in="windows",
        user="unused-with-windows-sign-in",
        variable="CMDB_TEST_PASSWORD",
        certificate=f"certificate = {SIGNER!r}\n" if SIGNER else "",
    )
    (tmp_path / "settings.toml").write_text(text)
    (tmp_path / "model").mkdir(exist_ok=True)
    with database.connect(settings.load(tmp_path), "CM_TEST", {}) as connection:
        found = database.query(connection, "SELECT DB_NAME(), SUSER_SNAME()")
    assert found[0][0] == "CM_TEST"
    assert found[0][1].lower().endswith("\\" + os.environ["USERNAME"].lower())
