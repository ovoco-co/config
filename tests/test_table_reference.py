"""The generated page of the CM database's tables: every table a migration makes is on it."""

import importlib.util
import re
from pathlib import Path
from types import ModuleType

from cmkit.database import schema

TOP = Path(__file__).resolve().parents[1]


def _tool() -> ModuleType:
    found = importlib.util.spec_from_file_location(
        "table_reference", TOP / "tools/table_reference.py"
    )
    assert found and found.loader
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    return module


def test_every_table_a_migration_makes_is_read_with_its_columns() -> None:
    tool = _tool()
    made = [s for migration in schema.MIGRATIONS for s in migration.statements]
    created = sum(len(re.findall(r"^CREATE TABLE ", s, re.MULTILINE)) for s in made)
    read = [t for s in made for t in tool.tables_of(s)]
    assert len(read) == created
    assert all(t.columns for t in read)
    assert all(name not in tool.PERIOD for t in read for name, _, _ in t.columns)


def test_a_column_s_type_and_null_are_read() -> None:
    tool = _tool()
    statement = (
        "CREATE TABLE [facts].[demo] (\n"
        "    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_demo] PRIMARY KEY,\n"
        "    [name] nvarchar(256) NULL,\n"
        "    [size] decimal(9, 2) NOT NULL\n"
        ")"
    )
    (table,) = tool.tables_of(statement)
    assert table.columns == (
        ("id", "bigint", False),
        ("name", "nvarchar(256)", True),
        ("size", "decimal(9, 2)", False),
    )
