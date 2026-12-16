"""A SQL Server connection is encrypted, or unencrypted only where the settings say so."""

from pathlib import Path

import pytest
from kitcore import sqlserver
from kitcore.sqlserver import Place


def _place(authentication: str, certificate: str = "") -> Place:
    return Place("db.example", 1433, authentication, "cm", "CM_PASSWORD", certificate)


def test_a_sql_login_with_no_certificate_line_is_refused() -> None:
    with pytest.raises(sqlserver.Refused, match="sends its password unencrypted"):
        sqlserver.encryption(_place("sql"))


def test_a_sql_login_may_go_unencrypted_where_the_settings_say_none() -> None:
    assert sqlserver.encryption(_place("sql", sqlserver.NO_CERTIFICATE)) == {}


def test_windows_sign_in_sends_no_password_and_needs_no_certificate() -> None:
    assert sqlserver.encryption(_place("windows")) == {}


def test_a_named_certificate_encrypts_and_checks_the_server_s_name(isolated: Path) -> None:
    authority = isolated / "ca.pem"
    authority.write_text("-----BEGIN CERTIFICATE-----\n", encoding="utf-8")
    assert sqlserver.encryption(_place("sql", str(authority))) == {
        "cafile": str(authority),
        "validate_host": True,
    }


def test_a_named_certificate_that_is_not_there_is_refused() -> None:
    with pytest.raises(sqlserver.Refused, match="No certificate file"):
        sqlserver.encryption(_place("sql", "missing.pem"))
