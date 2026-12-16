"""What each site system should run, read from the CMDB, and the compare against installs."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.database import cmdb, records
from cmkit.install import compare, expected
from cmkit.store import store


def _should(site: str, system: str, release: str, updates: str = "") -> dict[str, str]:
    return {"Site": site, "System": system, "Release": release, "Updates": updates}


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    fake.cmdb.sheets[cmdb.INSTALLS] = [
        _should("North", "Server 1", "2.0", "KB1; KB2"),
        _should("north", "SERVER 1", "9.9"),
        _should("South", "Server 2", ""),
        _should("South", "Server 3", "1.0"),
    ]
    with records.using(fake):
        yield fake


def test_the_expected_installs_are_the_cmdb_s_valid_rows(held: FakeRecords) -> None:
    assert expected.held() == {
        ("north", "server 1"): ("North", "Server 1", "2.0", "KB1;KB2"),
        ("south", "server 3"): ("South", "Server 3", "1.0", ""),
    }


def test_compare_names_what_differs_from_the_cmdb(held: FakeRecords, tmp_path: Path) -> None:
    store.create(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute(
            "INSERT INTO install (site_key, system_key, site, system, release, updates, date,"
            " loaded_at) VALUES (?,?,?,?,?,?,?,?)",
            ("north", "server 1", "North", "Server 1", "1.0", "", "2026-12-01", "t"),
        )
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run)"
            " VALUES ('installs', 't', '2026-12-02T00:00:00Z', '{}', 0)"
        )
    settings: Any = None
    found = compare.rows(settings, tmp_path, every=False)
    assert [(r["Site"], r["System"]) for r in found.rows] == [
        ("North", "Server 1"),
        ("South", "Server 3"),
    ]
