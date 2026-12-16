"""What every CommitFlags adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.commit_flags import CommitFlag, CommitFlags


def _flag(commit: str = "abcd1234", branch: str = "develop") -> CommitFlag:
    return CommitFlag("app", branch, commit, "2026-12-01T10:00:00Z", "no work item")


def none_is_held_at_first(flags: CommitFlags) -> None:
    assert flags.on_branch("app", "develop") == []


def a_flag_reads_back_whole(flags: CommitFlags) -> None:
    flags.put(_flag())
    assert flags.on_branch("APP", "develop") == [_flag()]


def settling_replaces_the_flag(flags: CommitFlags) -> None:
    flags.put(_flag())
    settled = _flag()
    settled.settled_at, settled.settled_as = "2026-12-03T10:00:00Z", "authorized"
    flags.put(settled)
    assert flags.on_branch("app", "develop") == [settled]


def each_branch_keeps_its_own_by_commit(flags: CommitFlags) -> None:
    flags.put(_flag("ffff0000"))
    flags.put(_flag("0000aaaa"))
    flags.put(_flag("12345678", branch="main"))
    assert [f.commit_id for f in flags.on_branch("app", "develop")] == ["0000aaaa", "ffff0000"]


ALL = [
    none_is_held_at_first,
    a_flag_reads_back_whole,
    settling_replaces_the_flag,
    each_branch_keeps_its_own_by_commit,
]
