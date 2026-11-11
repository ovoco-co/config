"""Connects to the SQL Server the settings file in CM_TEST_WORKSPACE names, with a certificate."""

import datetime
import os
import tomllib
from pathlib import Path
from typing import Any

import pytest

from cmkit.errors import Failure
from cmkit.settings import SqlServer
from cmkit.warehouse import database

pytestmark = pytest.mark.integration


def place(certificate: str = "") -> tuple[SqlServer, dict[str, str]]:
    path = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    found: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))["warehouse"]
    variable = found.get("password_variable", "CM_WAREHOUSE_PASSWORD")
    server = SqlServer(
        found["server"], int(found.get("port", 1433)), "sql", found["user"], variable, certificate
    )
    return server, {variable: os.environ[variable]}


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


def test_a_certificate_that_signed_nothing_the_server_has_is_refused_with_what_to_check(
    tmp_path: Path,
) -> None:
    file = authority(tmp_path)
    server, environ = place(str(file))
    with pytest.raises(Failure) as caught:
        with database.connect(server, "master", environ):
            pass
    message = str(caught.value)
    assert message.startswith(f"Cannot reach master on {server.server}:{server.port}: ")
    assert message.endswith(
        f"Check that {file} is the certificate of the authority that signed the server's"
        f" certificate, and that the server line, {server.server}, is the name on the server's"
        " certificate"
    )


def test_a_connection_without_a_certificate_still_signs_in() -> None:
    server, environ = place()
    with database.connect(server, "master", environ) as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        assert cursor.fetchone()[0] == 1
