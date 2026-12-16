"""The facts a command's --project shows: its repositories', their tags', their ATC runs'."""

from cmkit.database.fact_rows import MemoryFactRows, ScopedFactRows


def test_the_scope_shows_the_project_rows_and_writes_through() -> None:
    inner = MemoryFactRows()
    inner.add("gate_step", [{"repository": "App"}, {"repository": "Other"}])
    inner.add("release_media", [{"tag": "v1", "path": "a"}, {"tag": "w1", "path": "b"}])
    inner.add("atc_run", [{"folder": "r1", "repository": "app"}, {"folder": "r2"}])
    inner.add("atc_evidence", [{"folder": "r1"}, {"folder": "r2"}])
    inner.add("account", [{"unique_name": "corp\\a"}])
    shown = ScopedFactRows(inner, ("App",), lambda: {"v1"})
    assert [r["repository"] for r in shown.rows("gate_step")] == ["App"]
    assert [r["path"] for r in shown.rows("release_media")] == ["a"]
    assert [r["folder"] for r in shown.rows("atc_evidence")] == ["r1"]
    assert len(shown.rows("account")) == 1
    shown.add("gate_step", [{"repository": "Other2"}])
    assert len(inner.rows("gate_step")) == 3
