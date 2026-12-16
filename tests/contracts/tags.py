"""What every Tags adapter must do. Each test takes a fresh, empty adapter of repository App."""

from cmkit.database.tags import Tag, Tags, WorkItemRelease

A, B = "a" * 40, "b" * 40


def _tag(name: str = "v1.0", commit: str = A, repository: str = "App") -> Tag:
    return Tag(name, repository, commit, 1, "Lead", "2026-12-01T10:00:00.250Z", "Release", None)


def none_is_held_at_first(tags: Tags) -> None:
    assert tags.tags() == [] and tags.get("v1.0") is None
    assert tags.reach() == [] and tags.releases() == []


def a_tag_and_its_reach_are_kept(tags: Tags) -> None:
    assert tags.put(_tag(), [A, B]) == 2
    assert tags.put(_tag(), [A]) == 0
    assert tags.get("v1.0") == _tag()
    assert tags.reach() == [("v1.0", A), ("v1.0", B)]


def removing_a_tag_removes_its_reach(tags: Tags) -> None:
    tags.put(_tag(), [A])
    tags.put(_tag("v0.9", B), [B])
    tags.remove("v1.0")
    assert [t.name for t in tags.tags()] == ["v0.9"] and tags.reach() == [("v0.9", B)]


def respelling_writes_the_settings_spelling(tags: Tags) -> None:
    tags.put(_tag(repository="app"), [A])
    tags.respell("App")
    found = tags.get("v1.0")
    assert found is not None and found.repository == "App"


def delivering_releases_are_replaced(tags: Tags) -> None:
    tags.replace_releases([WorkItemRelease(7, "v1.0", "App", "2026-12-01T10:00:00Z")])
    tags.replace_releases([WorkItemRelease(8, "v1.1", "App", None)])
    assert [(r.work_item_id, r.tag) for r in tags.releases()] == [(8, "v1.1")]


ALL = [
    none_is_held_at_first,
    a_tag_and_its_reach_are_kept,
    removing_a_tag_removes_its_reach,
    respelling_writes_the_settings_spelling,
    delivering_releases_are_replaced,
]
