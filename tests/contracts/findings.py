"""What every Findings adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.findings import Finding, Findings

DESIGN = "cm/check/table/" + "x" * 120


def _found(tag: str = "v1.0", finding: str = "abcd1234", repository: str = "app") -> Finding:
    return Finding(
        repository,
        tag,
        finding,
        owner="Dev",
        due="2027-01-31",
        accepted_by="Lead",
        accepted_at="2026-12-15T09:00:00Z",
        reason="known",
        updated_at="2026-12-15T09:00:00Z",
        assigned_account="corp/dev",
        accepted_account="corp/lead",
    )


def none_is_held_at_first(findings: Findings) -> None:
    assert findings.get("app", "v1.0", "abcd1234") is None
    assert findings.of_release("app", "v1.0") == []


def a_record_reads_back_whole(findings: Findings) -> None:
    findings.put(_found())
    assert findings.get("APP", "v1.0", "abcd1234") == _found()


def a_long_design_finding_is_kept(findings: Findings) -> None:
    findings.put(_found(finding=DESIGN))
    held = findings.get("app", "v1.0", DESIGN)
    assert held is not None and held.finding == DESIGN


def a_change_replaces_the_record(findings: Findings) -> None:
    findings.put(_found())
    cleared = _found()
    cleared.accepted_by = cleared.accepted_at = cleared.reason = cleared.accepted_account = None
    findings.put(cleared)
    assert findings.of_release("app", "v1.0") == [cleared]


def each_repository_keeps_its_own_releases(findings: Findings) -> None:
    findings.put(_found())
    findings.put(_found(repository="other"))
    findings.put(_found("v0.9", "0000aaaa"))
    assert [f.repository for f in findings.of_release("app", "v1.0")] == ["app"]
    assert [(f.tag, f.finding) for f in findings.in_repository("app")] == [
        ("v0.9", "0000aaaa"),
        ("v1.0", "abcd1234"),
    ]


ALL = [
    none_is_held_at_first,
    a_record_reads_back_whole,
    a_long_design_finding_is_kept,
    a_change_replaces_the_record,
    each_repository_keeps_its_own_releases,
]
