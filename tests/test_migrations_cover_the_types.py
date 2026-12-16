"""Each records table a migration makes holds every field of the record type it takes over.

A record type moves from record.db to the CM database in two steps: its table first, then its
callers. Between the two, the type is still in record.db's catalog, so this checks the table
against it. A field renamed on purpose is named here with its new column.
"""

import re

from cmkit.database import schema
from cmkit.database.types import RECORD_TYPES

RENAMED = {("finding", "commit_id"): "finding"}


def _tables() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for migration in schema.MIGRATIONS:
        for statement in migration.statements:
            made = re.match(
                r"CREATE TABLE \[(?:records|facts)\]\.\[(\w+)\] \((.*)\)", statement, re.S
            )
            if made:
                found[made.group(1)] = set(re.findall(r"^\s+\[(\w+)\]", made.group(2), re.M))
    return found


def test_each_table_holds_every_field_of_its_record_type() -> None:
    tables = _tables()
    missing = [
        f"{t.name}.{f.name}"
        for t in RECORD_TYPES
        if t.name in tables
        for f in t.fields
        if RENAMED.get((t.name, f.name), f.name) not in tables[t.name]
    ]
    assert missing == []


def test_the_tables_are_found() -> None:
    assert {"transfer", "receipt", "finding", "work_item", "load_run"} <= set(_tables())
