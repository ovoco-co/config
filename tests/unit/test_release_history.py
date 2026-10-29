import pytest

from cmkit.release import history

REACH = {
    "v1": {"a"},
    "v2": {"a", "b", "c"},
    "v3": {"a", "b", "c", "d", "e"},
    "side": {"a", "x"},
    "twin": {"a", "b", "c"},
}
MARKS = {"v1": "a", "v2": "c", "v3": "e", "side": "x", "twin": "c"}


def test_the_earlier_release_is_the_nearest_tag_the_release_reaches() -> None:
    assert history.previous("v3", REACH, MARKS) in ("v2", "twin")
    assert history.previous("v2", {k: v for k, v in REACH.items() if k != "twin"}, MARKS) == "v1"
    assert history.previous("side", REACH, MARKS) == "v1"


def test_a_tag_with_no_tag_inside_it_has_no_earlier_release() -> None:
    assert history.previous("v1", REACH, MARKS) is None


def test_a_twin_on_the_same_commit_is_not_the_earlier_release() -> None:
    assert history.previous("v2", REACH, MARKS) == "v1"
    assert history.previous("twin", REACH, MARKS) == "v1"


def test_a_tag_on_another_line_is_not_the_earlier_release() -> None:
    assert history.previous("v3", {"v3": REACH["v3"], "side": REACH["side"]}, MARKS) is None


def test_the_added_commits_are_those_the_earlier_tag_does_not_reach() -> None:
    assert history.added("v3", "v2", REACH) == {"d", "e"}
    assert history.added("v1", None, REACH) == {"a"}
    with pytest.raises(history.NoTag, match="twin marks the commit v2 marks"):
        history.added("v2", "twin", REACH)


def test_an_unknown_tag_raises_naming_the_load() -> None:
    with pytest.raises(history.NoTag) as error:
        history.added("v9", None, REACH)
    assert str(error.value) == "Tag v9 is not in the store; run cm record load tags"
    with pytest.raises(history.NoTag, match="Tag v0 is not in the store"):
        history.added("v3", "v0", REACH)


RELEASES: dict[str, set[str]] = {
    "R1": {"a", "b"},
    "R2": {"a", "b", "c", "d"},
    "R3": {"a", "b", "c", "d", "e"},
}


def test_a_change_is_delivered_by_the_earliest_tag_holding_one_of_its_commits() -> None:
    assert history.delivering({"c", "e"}, RELEASES) == "R2"
    assert history.delivering({"b"}, RELEASES) == "R1"


def test_a_change_no_tag_holds_is_delivered_by_none() -> None:
    assert history.delivering({"z"}, RELEASES) is None
    assert history.delivering(set(), RELEASES) is None
