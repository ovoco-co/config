"""Findings on the records session: the contract on the fake, recording, and a build's file."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from contracts import findings as contract
from fakes.findings import FakeFindings
from fakes.records import FakeRecords

from cmkit.database import records
from cmkit.database.findings import Finding, Findings
from cmkit.governance import approvals, decisions_file, findings, settle


class Settings:
    """The settings the findings read: the repository and the repositories with branches."""

    def require_repository(self) -> str:
        return "app"

    def repositories(self) -> list[tuple[str, str]]:
        return [("app", "develop")]


@pytest.fixture
def held() -> Iterator[FakeRecords]:
    fake = FakeRecords()
    with records.using(fake):
        yield fake


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_the_fake_keeps_the_contract(check: Callable[[Findings], None]) -> None:
    check(FakeFindings())


def test_writing_a_finding_keeps_what_was_there_and_commits(
    held: FakeRecords, tmp_path: Path
) -> None:
    settings: Any = Settings()
    assigned = {"owner": "Dev", "due": "2027-01-31"}
    findings._write(settings, tmp_path, "v1.0", "abcd1234", assigned, "t1")
    accepted = {"accepted_by": "Lead", "reason": "ok"}
    findings._write(settings, tmp_path, "v1.0", "abcd1234", accepted, "t2")
    kept = held.findings.get("app", "v1.0", "abcd1234")
    assert kept is not None
    assert (kept.owner, kept.accepted_by, kept.updated_at) == ("Dev", "Lead", "t2")
    assert held.commits == 2
    assert findings._recorded("app", "v1.0") == {"abcd1234": ("Dev", "2027-01-31", "Lead", "ok")}


def test_accepted_findings_are_approvals(held: FakeRecords) -> None:
    held.findings.put(Finding("app", "v1.0", "abcd1234ffff", accepted_by="Lead", accepted_at="t"))
    held.findings.put(Finding("app", "v1.0", "db/check/table/x", accepted_by="Lead"))
    held.findings.put(Finding("app", "v1.0", "0000aaaa", owner="Dev"))
    found = approvals._findings(Settings())  # type: ignore[arg-type]
    assert [row[1] for row in found] == ["v1.0 abcd1234", "v1.0 db/check/table/x"]


def test_the_decisions_file_gives_back_what_export_wrote(held: FakeRecords) -> None:
    held.findings.put(Finding("app", "v1.0", "abcd1234", owner="Dev", due="2027-01-31"))
    released = [
        {
            "tag": "v1.0",
            "findings": [{"commit_id": "abcd1234", "owner": "Dev", "due": "2027-01-31"}],
        }
    ]
    file = decisions_file.FileFindings("app", released)
    assert file.of_release("APP", "v1.0") == held.findings.of_release("app", "v1.0")
    assert file.in_repository("other") == []
    with pytest.raises(decisions_file.ReadOnly):
        file.put(Finding("app", "v1.0", "x"))


def test_export_writes_the_repository_s_findings_by_release(held: FakeRecords) -> None:
    held.findings.put(Finding("app", "v1.0", "abcd1234", owner="Dev"))
    held.findings.put(Finding("other", "v1.0", "ffff0000", owner="Dev"))

    releases = settle._releases("app")
    assert [r["tag"] for r in releases] == ["v1.0"]
    assert [f["commit_id"] for f in releases[0]["findings"]] == ["abcd1234"]
