"""A release's SVD values, read from the CMDB: by tag, part and name, and the SBOM's share."""

from collections.abc import Iterator

import pytest
from fakes.records import FakeRecords

from cmkit.database import cmdb, records
from cmkit.release import sbom, values


def _value(tag: str, part: str, name: str, value: str = "1.0") -> dict[str, str]:
    return {
        "Tag": tag,
        "Part": part,
        "Name": name,
        "Value": value,
        "Detail": "",
        "Record": "Version.versionNumber",
    }


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    fake.cmdb.sheets[cmdb.RELEASE_VALUES] = [
        _value("v1.0", "field", "Title", "App"),
        _value("v1.0", "component", "Ledger"),
        _value("v1.0", "supplied", "OpenSSL", "3.0"),
        _value("v1.0", "other", "Odd"),
        _value("v1.0", "field", ""),
        _value("v2.0", "component", "Ledger", "2.0"),
    ]
    with records.using(fake):
        yield fake


def test_a_release_s_values_are_its_tag_s_valid_rows(held: FakeRecords) -> None:
    assert [(p, n) for p, n, *_ in values.of_release("v1.0")] == [
        ("component", "Ledger"),
        ("field", "Title"),
        ("supplied", "OpenSSL"),
    ]
    assert values.of_release("v9.9") == []


def test_the_sbom_checks_the_components_and_supplied_versions(held: FakeRecords) -> None:
    assert sbom.values_of("v1.0") == [
        ("component", "Ledger", "1.0", ""),
        ("supplied", "OpenSSL", "3.0", ""),
    ]
