from cmkit.change import rule

K = ("Feature",)

ITEMS = {
    # id: (type, parent_id, state)
    217: ("Feature", None, "Approved"),
    218: ("Feature", None, "New"),
    220: ("User Story", 217, "New"),
    221: ("Bug", 217, "New"),
    222: ("Bug", None, "Approved"),
    230: ("Task", 220, "New"),
    240: ("User Story", 999, "New"),
    250: ("User Story", 251, "New"),
    251: ("User Story", 250, "New"),
}


def test_walk_stops_at_a_feature_or_a_parentless_bug_follows_parents_and_bounds_loops() -> None:
    assert rule.walk(217, ITEMS, ("Feature",)) == 217
    assert rule.walk(222, ITEMS, ("Feature",)) == 222
    assert rule.walk(221, ITEMS, ("Feature",)) == 217
    assert rule.walk(230, ITEMS, ("Feature",)) == 217
    assert rule.walk(240, ITEMS, ("Feature",)) is None
    assert rule.walk(250, ITEMS, ("Feature",)) is None
    assert rule.walk(999, ITEMS, ("Feature",)) is None


def test_tie_uses_the_merge_commit_and_the_brought_commits_of_completed_pull_requests() -> None:
    prs = {
        35: rule.PullRequest(35, "active", "m35", False, [217]),
        34: rule.PullRequest(34, "completed", "m34", False, [217]),
        33: rule.PullRequest(33, "completed", None, False, [217]),
        32: rule.PullRequest(32, "completed", "m32", False, [217]),
    }
    brought = {34: ["c1", "c2"], 35: ["c3"], 33: ["c1"]}
    ties = rule.tie(prs, brought)
    assert ties == {"m34": [34], "c1": [34, 33], "c2": [34], "m32": [32]}


def test_status_gives_the_five_outcomes_in_order() -> None:
    approved = {217: ("Owner", "2026-10-02T10:00:00Z"), 222: ("Owner", "2026-10-03T10:00:00Z")}

    def pr(i: int, links: list[int], bypass: bool = False) -> rule.PullRequest:
        return rule.PullRequest(i, "completed", f"m{i}", bypass, links)

    assert rule.status([pr(34, [217])], ITEMS, approved, K).status == "authorized"
    assert rule.status([pr(36, [221])], ITEMS, approved, K).change == 217
    assert rule.status([pr(37, [222])], ITEMS, approved, K).status == "authorized"
    unapproved = rule.status([pr(43, [218])], ITEMS, approved, K)
    assert (unapproved.status, unapproved.pull_request, unapproved.change) == (
        "unapproved",
        43,
        218,
    )
    unlinked = rule.status([pr(44, [])], ITEMS, approved, K)
    assert (unlinked.status, unlinked.pull_request, unlinked.change) == ("unlinked", 44, None)
    assert rule.status([pr(45, [240])], ITEMS, approved, K).status == "unlinked"
    assert rule.status([], ITEMS, approved, ("Feature",)) == rule.Result("unauthorized")
    override = rule.status([pr(46, [218], bypass=True)], ITEMS, approved, K)
    assert (override.status, override.pull_request, override.change) == (
        "bypassed",
        46,
        218,
    )
    assert rule.status([pr(47, [], bypass=True)], ITEMS, approved, K) == rule.Result(
        "bypassed", 47, None
    )


def test_a_commit_brought_by_two_pull_requests_is_authorized_when_either_is() -> None:
    approved = {217: ("Owner", "2026-10-02T10:00:00Z")}
    a = rule.PullRequest(1, "completed", "m1", False, [218])
    b = rule.PullRequest(2, "completed", "m2", False, [217])
    result = rule.status([a, b], ITEMS, approved, ("Feature",))
    assert result.status == "authorized" and result.pull_request == 2 and result.change == 217


def test_a_bypassed_row_is_flagged_so_the_branch_check_and_the_gate_stop_on_it() -> None:
    from cmkit.change import listing

    assert listing.flagged([{"Status": "bypassed"}])
    assert not listing.flagged([{"Status": "authorized"}, {"Status": "before control"}])


def test_a_work_item_type_is_named_with_its_article() -> None:
    assert [rule.named(k) for k in ("Bug", "Task", "Epic", "Issue", "User Story")] == [
        "a Bug",
        "a Task",
        "an Epic",
        "an Issue",
        "a User Story",
    ]


def test_walk_stops_at_each_change_type_and_a_parentless_bug_stays_a_change() -> None:
    items = {
        300: ("Change Request", None, "Approved"),
        301: ("User Story", 300, "New"),
        302: ("Feature", None, "Approved"),
        303: ("Bug", None, "New"),
    }
    kinds = ("Feature", "Change Request")
    assert rule.walk(301, items, kinds) == 300
    assert rule.walk(302, items, kinds) == 302
    assert rule.walk(303, items, kinds) == 303
    assert rule.walk(301, items, ("Feature",)) is None
    pr = rule.PullRequest(9, "completed", "m9", False, [301])
    assert rule.changes_of(pr, items, kinds) == [300]
    approved = {300: ("Owner", "2026-10-02T10:00:00Z")}
    assert rule.status([pr], items, approved, kinds).status == "authorized"
    assert rule.status([pr], items, approved, ("Feature",)).status == "unlinked"
