"""Each package ships the files it reads at run time."""

from importlib import resources

import pytest

pytest.importorskip("cmdbkit")
from cmdbkit import start  # noqa: E402


def test_the_cmdb_package_ships_its_uaf_model() -> None:
    assert start.kit_folder(start.kit_places()) is not None


def test_the_cmdb_package_ships_the_assistant_rules() -> None:
    assert (resources.files("cmdbkit") / "assistant-rules.md").is_file()


def test_the_cm_package_ships_each_migration_of_the_records_schema() -> None:
    from cmkit.database import schema

    assert all(m.number == 1 or m.statements for m in schema.MIGRATIONS)
    assert len(schema.MIGRATIONS[1].statements) == 13
    assert len(schema.MIGRATIONS[2].statements) == 6
    assert len(schema.MIGRATIONS[3].statements) == 8
    assert len(schema.MIGRATIONS[4].statements) == 2
    assert len(schema.MIGRATIONS[5].statements) == 2
    assert len(schema.MIGRATIONS[6].statements) == 15
    assert len(schema.MIGRATIONS[7].statements) == 18
    assert len(schema.MIGRATIONS[8].statements) == 4
    assert len(schema.MIGRATIONS[9].statements) == 62
