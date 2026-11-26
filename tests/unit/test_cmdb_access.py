"""The warehouse and the decision reads read the cm tables through the CMDB module alone."""

import sys
from collections.abc import Iterator
from contextlib import contextmanager
from importlib import import_module
from types import SimpleNamespace
from typing import Any

import pytest

from cmkit import extensions
from cmkit.decision import reads
from cmkit.errors import Failure
from cmkit.warehouse import command


@pytest.fixture
def no_cmdb(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the CMDB module's functions absent, as on a computer with cm-kit alone."""
    monkeypatch.setitem(sys.modules, "cmdbkit.access", None)


@pytest.fixture
def connected(monkeypatch: pytest.MonkeyPatch) -> None:
    """Open a connection that runs nothing, so a read fails only where it reaches the server."""

    @contextmanager
    def connect(*_: Any, **__: Any) -> Iterator[object]:
        yield object()

    monkeypatch.setattr("kitcore.sqlserver.connect", connect)


FOUND = SimpleNamespace(warehouse_place=None, warehouse_cm_database="CM")


def test_the_cmdb_module_s_functions_are_those_of_cmdbkit_access() -> None:
    assert extensions.cmdb_access() is import_module("cmdbkit.access")


@pytest.mark.usefixtures("no_cmdb")
def test_without_the_cmdb_module_its_functions_give_the_not_installed_message() -> None:
    with pytest.raises(Failure, match="The CMDB module is not installed"):
        extensions.cmdb_access()


@pytest.mark.usefixtures("no_cmdb", "connected")
def test_the_warehouse_s_read_of_the_cm_tables_needs_the_cmdb_module() -> None:
    with pytest.raises(Failure, match="The CMDB module is not installed"):
        command.cm_listing(FOUND, {})  # type: ignore[arg-type]


@pytest.mark.usefixtures("no_cmdb")
def test_the_decisions_entered_need_the_cmdb_module() -> None:
    with pytest.raises(Failure, match="The CMDB module is not installed"):
        reads.entered(object(), ["Acceptance"])


def test_the_kit_names_the_cm_schema_nowhere_outside_the_cmdb_module() -> None:
    assert not hasattr(command, "CM_SCHEMA")
    assert not hasattr(reads, "SCHEMA")
