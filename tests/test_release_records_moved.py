"""The release's records through the records session's FactRows: media, bills, design."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.database.tags import Tag
from cmkit.release import design, history, sbom, shipping

A = "a" * 40


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    fake.tags.put(Tag("v1", "App", A, 1, "Lead", "2026-12-01T10:00:00Z", "Release", None), [A])
    with records.using(fake):
        yield fake


def test_media_is_recorded_in_place_of_the_earlier_record(
    held: FakeRecords, tmp_path: Path
) -> None:
    media = tmp_path / "media"
    media.mkdir()
    (media / "b.iso").write_bytes(b"b")
    (media / "a.zip").write_bytes(b"a")
    settings: Any = None
    shipping.record_media(settings, tmp_path, "v1", media, "2026-12-02T10:00:00Z", False)
    (media / "b.iso").unlink()
    shipping.record_media(settings, tmp_path, "v1", media, "2026-12-03T10:00:00Z", False)
    assert [m["Item"] for m in shipping.media(tmp_path, "v1")] == ["a.zip"]
    assert shipping.recorded_at(tmp_path, "v1") == "2026-12-03T10:00:00Z"
    with pytest.raises(history.NoTag):
        shipping.record_media(settings, tmp_path, "v9", media, "2026-12-03T10:00:00Z", False)


def test_a_bill_of_materials_is_kept_whole_and_read_back_in_order(
    held: FakeRecords, tmp_path: Path
) -> None:
    bill = sbom.Bill("f" * 64, "SPDX", "2.3", "2026-12-01", "Tool: x")
    bill.packages = [
        sbom.Package("zlib", "1.3", "", "Zlib", "", True),
        sbom.Package("Alpha", "2.0", "Org", "MIT", "pkg:x/alpha", False),
    ]
    bill.files = [("b.dll", "1"), ("a.dll", "2"), ("b.dll", "3")]
    bill.advisories = [sbom.Advisory("zlib", "1.3", "CVE-1", "high", "Overflow")]
    sbom.record(tmp_path, "v1", bill, "bill.spdx.json", "2026-12-02T10:00:00Z", False)
    found = sbom.recorded(tmp_path, "v1")
    assert found is not None and found.source == "bill.spdx.json"
    assert [p.name for p in found.bill.packages] == ["Alpha", "zlib"]
    assert found.bill.files == [("a.dll", "2"), ("b.dll", "3")]
    assert [a.identifier for a in found.bill.advisories] == ["CVE-1"]
    assert sbom.recorded(tmp_path, "v2") is None


def test_a_design_reading_and_its_findings_replace_the_earlier_ones(
    held: FakeRecords, tmp_path: Path
) -> None:
    one = [
        design.DesignObject("table", "", "Orders", ""),
        design.DesignObject("column", "Orders", "Id", "int"),
    ]
    assert (
        design.keep(tmp_path, "Sales", "designed", "v1", one, "2026-12-02T10:00:00Z", False)
        is False
    )
    assert design.keep(tmp_path, "Sales", "designed", "v1", one[:1], "2026-12-03T10:00:00Z", False)
    assert design.kept(tmp_path, "Sales", "designed", "v1") == one[:1]
    design.keep_findings(
        tmp_path,
        "v1",
        "Sales",
        "plan",
        [design.Finding("D2", "late", ""), design.Finding("D1", "x", "7")],
        "2026-12-03T10:00:00Z",
    )
    assert [f.id for f in design.findings_of(tmp_path, "v1")] == ["D1", "D2"]
    assert design.found_at_of(tmp_path, "v1") == {
        "D1": "2026-12-03T10:00:00Z",
        "D2": "2026-12-03T10:00:00Z",
    }
