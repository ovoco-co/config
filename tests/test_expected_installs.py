"""What each site system should run, read from the CMDB, and the compare against installs."""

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
    held.facts.add(
        "install",
        [
            {
                "site_key": "north",
                "system_key": "server 1",
                "site": "North",
                "system": "Server 1",
                "release": "1.0",
                "updates": "",
                "date": "2026-12-01",
                "loaded_at": "t",
            }
        ],
    )
    held.load_runs.record("installs", "t", "2026-12-02T00:00:00Z", {})
    settings: Any = None
    found = compare.rows(settings, tmp_path, every=False)
    assert [(r["Site"], r["System"]) for r in found.rows] == [
        ("North", "Server 1"),
        ("South", "Server 3"),
    ]
