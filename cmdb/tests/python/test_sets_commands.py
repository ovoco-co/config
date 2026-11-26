from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from cmdbkit import database, settings
from cmdbkit.sets import commands

SETTINGS = """
[workspace]
name = "local"
network = "unclassified"

[database]
server = "sql-host"
name = "CM"
user = "cmdbkit"
rebuildable = true
rebuild_user = "rebuilder"

[model]
folder = "model"
"""


class Signed(Exception):
    """Stops a command at its first sign-in, naming the login it signed in as."""


@contextmanager
def signing(found: settings.Settings, name: str, environ: Mapping[str, str]) -> Iterator[Any]:
    raise Signed(found.user, found.password_variable)
    yield


def stated(tmp_path: Path) -> settings.Settings:
    (tmp_path / "settings.toml").write_text(SETTINGS)
    (tmp_path / "model").mkdir()
    return settings.load(tmp_path)


def test_a_backup_signs_in_as_the_rebuild_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(database, "connect", signing)
    with pytest.raises(Signed) as signed:
        commands.backup(stated(tmp_path), {}, False)
    assert signed.value.args == ("rebuilder", "CMDB_REBUILD_PASSWORD")


def test_a_rebuild_signs_in_as_the_rebuild_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(database, "connect", signing)
    monkeypatch.setattr(commands.records, "checked_records", lambda found: (None, []))
    monkeypatch.setattr(commands.plan, "plan", lambda model: None)
    with pytest.raises(Signed) as signed:
        commands.rebuild_database(stated(tmp_path), "CM", {}, False)
    assert signed.value.args == ("rebuilder", "CMDB_REBUILD_PASSWORD")


def test_a_rebuild_loads_the_records_signed_in_as_the_rebuild_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    signed: list[tuple[str, bool]] = []

    @contextmanager
    def connecting(
        found: settings.Settings, name: str, environ: Mapping[str, str], autocommit: bool = True
    ) -> Iterator[Any]:
        signed.append((found.user, autocommit))
        if not autocommit:
            raise Signed(found.user)
        yield None

    monkeypatch.setattr(database, "connect", connecting)
    monkeypatch.setattr(database, "run", lambda connection, statements: 0)
    monkeypatch.setattr(commands.records, "checked_records", lambda found: (None, []))
    monkeypatch.setattr(commands.plan, "plan", lambda model: None)
    monkeypatch.setattr(commands.guard, "read_cutover", lambda connection: None)
    monkeypatch.setattr(commands, "take_backup", lambda connection, found: "backup.bak")
    monkeypatch.setattr(commands.listing, "read", lambda connection, schema: None)
    monkeypatch.setattr(commands.rebuild, "drop_statements", lambda listed: [])
    monkeypatch.setattr(commands.compare, "lacking", lambda planned, listed: [])
    with pytest.raises(Signed):
        commands.rebuild_database(stated(tmp_path), "CM", {}, False)
    assert signed == [("rebuilder", True), ("rebuilder", False)]


@contextmanager
def stopping_in_the_load(
    found: settings.Settings, name: str, environ: Mapping[str, str], autocommit: bool = True
) -> Iterator[Any]:
    if not autocommit:
        raise Signed(found.user)
    yield None


def rebuilt_to_the_load(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, as_json: bool) -> None:
    monkeypatch.setattr(database, "connect", stopping_in_the_load)
    monkeypatch.setattr(database, "run", lambda connection, statements: 0)
    monkeypatch.setattr(commands.records, "checked_records", lambda found: (None, []))
    monkeypatch.setattr(commands.plan, "plan", lambda model: None)
    monkeypatch.setattr(commands.guard, "read_cutover", lambda connection: None)
    monkeypatch.setattr(commands, "take_backup", lambda connection, found: "backup.bak")
    monkeypatch.setattr(commands.listing, "read", lambda connection, schema: None)
    monkeypatch.setattr(commands.rebuild, "drop_statements", lambda listed: [])
    monkeypatch.setattr(commands.compare, "lacking", lambda planned, listed: [])
    with pytest.raises(Signed):
        commands.rebuild_database(stated(tmp_path), "CM", {}, as_json)


def test_a_rebuild_that_stops_in_its_load_has_shown_the_backup_s_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rebuilt_to_the_load(tmp_path, monkeypatch, False)
    assert capsys.readouterr().out == "CM: backed up to backup.bak, verified\n"


def test_a_json_rebuild_that_stops_in_its_load_has_the_backup_s_path_on_the_error_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    rebuilt_to_the_load(tmp_path, monkeypatch, True)
    shown = capsys.readouterr()
    assert shown.out == ""
    assert shown.err == "CM: backed up to backup.bak, verified\n"
