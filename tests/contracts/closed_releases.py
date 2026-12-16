"""What every ClosedReleases adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.closed_releases import ClosedRelease, ClosedReleases


def _close(tag: str = "v1.0", at: str = "2026-12-01T10:00:00Z", **more: str) -> ClosedRelease:
    fields = {
        "commit_id": "a" * 40,
        "decided_by": "Lead",
        "reason": "audit decided",
        "acceptance_id": "A-1",
        "recorded_at": at,
        "decided_account": "corp/lead",
    }
    fields.update(more)
    branch = fields.pop("branch", "develop")
    return ClosedRelease("app", branch, tag, **fields)


def none_is_held_at_first(closes: ClosedReleases) -> None:
    assert closes.get("app", "develop", "v1.0") is None
    assert closes.on_branch("app", "develop") == []
    assert closes.in_repository("app") == []


def a_close_reads_back_whole(closes: ClosedReleases) -> None:
    closes.put(_close())
    assert closes.get("APP", "develop", "v1.0") == _close()


def withdrawing_keeps_the_close(closes: ClosedReleases) -> None:
    closes.put(_close())
    withdrawn = _close(withdrawn_by="Lead", withdrawn_at="2026-12-02T10:00:00Z")
    closes.put(withdrawn)
    assert closes.on_branch("app", "develop") == [withdrawn]


def the_branch_s_closes_come_oldest_first(closes: ClosedReleases) -> None:
    closes.put(_close("v1.1", "2026-12-05T10:00:00Z"))
    closes.put(_close("v1.0", "2026-12-01T10:00:00Z"))
    closes.put(_close("v9.0", "2026-12-09T10:00:00Z", branch="main"))
    assert [c.tag for c in closes.on_branch("app", "develop")] == ["v1.0", "v1.1"]
    assert [c.tag for c in closes.in_repository("app")] == ["v1.0", "v1.1", "v9.0"]


ALL = [
    none_is_held_at_first,
    a_close_reads_back_whole,
    withdrawing_keeps_the_close,
    the_branch_s_closes_come_oldest_first,
]
