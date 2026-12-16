"""What every ExcerptMarks adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.excerpt_marks import ExcerptMark, ExcerptMarks

HERE = "https://ado.example/defaultcollection"
THERE = "https://ado.example/other"


def _marked(component: str = "Billing", by: str = "Lead", collection: str = HERE) -> ExcerptMark:
    return ExcerptMark(
        collection, 42, component, "no files touched", by, "2026-12-15T09:00:00Z", "corp/lead"
    )


def none_is_held_at_first(marks: ExcerptMarks) -> None:
    assert marks.on_change(HERE, 42) == []
    assert marks.remove(HERE, 42, "Billing") is False


def a_mark_reads_back_whole(marks: ExcerptMarks) -> None:
    marks.put(_marked())
    assert marks.on_change(HERE, 42) == [_marked()]


def a_mark_in_other_capitals_replaces_the_earlier(marks: ExcerptMarks) -> None:
    marks.put(_marked())
    marks.put(_marked("BILLING", by="Other"))
    held = marks.on_change(HERE, 42)
    assert [(m.component, m.marked_by) for m in held] == [("BILLING", "Other")]


def removing_in_any_capitals_says_whether_there_was_one(marks: ExcerptMarks) -> None:
    marks.put(_marked())
    assert marks.remove(HERE, 42, "billing") is True
    assert marks.on_change(HERE, 42) == []


def each_collection_keeps_its_own_changes(marks: ExcerptMarks) -> None:
    marks.put(_marked())
    marks.put(_marked("Reports", collection=THERE))
    assert [m.component for m in marks.on_change(HERE, 42)] == ["Billing"]
    assert [m.component for m in marks.on_change(THERE, 42)] == ["Reports"]


ALL = [
    none_is_held_at_first,
    a_mark_reads_back_whole,
    a_mark_in_other_capitals_replaces_the_earlier,
    removing_in_any_capitals_says_whether_there_was_one,
    each_collection_keeps_its_own_changes,
]
