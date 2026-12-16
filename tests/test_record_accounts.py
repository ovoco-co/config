"""cm record accounts writes the two files cm cmdb exchange people reads, from the people facts."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from cmdbkit.exchange import accounts
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.record import accounts as record_accounts


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


def test_the_files_read_back_as_cmdb_kit_reads_them(held: FakeRecords, tmp_path: Path) -> None:
    held.facts.add("account", [{"unique_name": "corp/lead", "display_name": "Lead"}])
    held.facts.add("group_member", [{"group_name": "Leads", "unique_name": "corp/lead"}])
    account_file, member_file = record_accounts.write(tmp_path / "people")
    read = accounts.read_accounts(account_file.read_text(encoding="utf-8"))
    assert [(a.unique_name, a.display_name) for a in read] == [("corp/lead", "Lead")]
    assert accounts.read_members(member_file.read_text(encoding="utf-8")) == {
        "corp/lead": ["Leads"]
    }
