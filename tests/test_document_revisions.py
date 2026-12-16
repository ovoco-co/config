"""Document revisions: the CMDB's approved revisions, registered with a checksum, and verified."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from contracts import document_checksums as contract
from fakes.document_checksums import FakeDocumentChecksums
from fakes.records import FakeRecords

from cmkit.database import cmdb, records
from cmkit.database.document_checksums import DocumentChecksums
from cmkit.document import register


class Settings:
    """The settings a revision reads: the workspace folder."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder


def _revision(revision: str, file: str, day: str = "2026-12-01") -> dict[str, str]:
    return {
        "Document": "SDD-1",
        "Title": "Design",
        "Revision": revision,
        "Approved On": day,
        "Approved By": "Lead",
        "File": file,
    }


@pytest.fixture
def held(tmp_path: Path) -> Iterator[FakeRecords]:
    (tmp_path / "library").mkdir()
    (tmp_path / "library" / "sdd-a.pdf").write_bytes(b"first")
    fake = FakeRecords()
    fake.cmdb.sheets[cmdb.REVISIONS] = [
        _revision("A", "library/sdd-a.pdf"),
        _revision("B", "library/sdd-b.pdf", "2026-12-05"),
        _revision("C", "library/sdd-c.pdf", "not a day"),
    ]
    with records.using(fake):
        yield fake


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fake_keeps_the_contract(check: Callable[[DocumentChecksums], None]) -> None:
    check(FakeDocumentChecksums())


def test_registering_takes_each_file_s_checksum_once(held: FakeRecords, tmp_path: Path) -> None:
    settings: Any = Settings(tmp_path)
    first = register.load(settings, False)
    assert (first.read, first.new, len(first.skipped)) == (2, 1, 1)
    assert "SDD-1 B: no file" in first.skipped[0][1]
    again = register.load(settings, False)
    assert (again.new, again.already, again.changed) == (0, 1, [])
    assert [r.revision for r in register.registered(settings)] == ["A"]
    assert register.registration(settings, "sdd-1", "A") is not None
    assert held.commits == 2


def test_a_changed_file_is_reported_and_verified_altered(held: FakeRecords, tmp_path: Path) -> None:
    settings: Any = Settings(tmp_path)
    register.load(settings, False)
    (tmp_path / "library" / "sdd-a.pdf").write_bytes(b"changed")
    assert register.load(settings, False).changed == ["SDD-1 A (file)"]
    assert [r["Result"] for r in register.verify()] == ["altered"]


def test_a_dry_run_registers_nothing(held: FakeRecords, tmp_path: Path) -> None:
    register.load(Settings(tmp_path), True)  # type: ignore[arg-type]
    assert register.registered(Settings(tmp_path)) == []  # type: ignore[arg-type]
    assert held.commits == 0
