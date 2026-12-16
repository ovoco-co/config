"""What every ReleaseDecisions adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.release_decisions import (
    BASELINE_CONFIRMED,
    PROMOTION,
    ReleaseDecision,
    ReleaseDecisions,
)


def _decided(kind: str = PROMOTION, tag: str = "v1.0", repository: str = "app") -> ReleaseDecision:
    return ReleaseDecision(
        repository,
        tag,
        kind,
        decided_by="Lead",
        text="ready",
        decided_at="2026-12-15T09:00:00Z",
        commit_id="a" * 40 if kind == BASELINE_CONFIRMED else None,
        decided_account="corp/lead",
    )


def none_is_held_at_first(decisions: ReleaseDecisions) -> None:
    assert decisions.of_release("app", "v1.0") == []
    assert decisions.in_repository("app") == []


def a_decision_reads_back_whole(decisions: ReleaseDecisions) -> None:
    decisions.put(_decided(BASELINE_CONFIRMED))
    assert decisions.of_release("APP", "v1.0") == [_decided(BASELINE_CONFIRMED)]


def a_later_decision_of_a_kind_replaces_the_earlier(decisions: ReleaseDecisions) -> None:
    decisions.put(_decided())
    later = _decided()
    later.decided_by, later.text = "Other", "ready now"
    decisions.put(later)
    assert decisions.of_release("app", "v1.0") == [later]


def a_release_keeps_one_of_each_kind_by_kind(decisions: ReleaseDecisions) -> None:
    decisions.put(_decided(PROMOTION))
    decisions.put(_decided(BASELINE_CONFIRMED))
    decisions.put(_decided(PROMOTION, repository="other"))
    decisions.put(_decided(PROMOTION, tag="v0.9"))
    assert [d.kind for d in decisions.of_release("app", "v1.0")] == [BASELINE_CONFIRMED, PROMOTION]
    assert [(d.tag, d.kind) for d in decisions.in_repository("app")] == [
        ("v0.9", PROMOTION),
        ("v1.0", BASELINE_CONFIRMED),
        ("v1.0", PROMOTION),
    ]


ALL = [
    none_is_held_at_first,
    a_decision_reads_back_whole,
    a_later_decision_of_a_kind_replaces_the_earlier,
    a_release_keeps_one_of_each_kind_by_kind,
]
