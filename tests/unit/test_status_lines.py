"""The lines of code a release or a period changed, by language."""

from pathlib import Path

import pytest

from cmkit.record import store
from cmkit.settings import TrackedFiles
from cmkit.status import lines
from tests.unit.status_store import FR, loaded

TRACKED = TrackedFiles(
    folders=("src", "DB/"),
    generated=("_sql.1.ada", "*.designer.cs", ".com.co*.1.ada"),
    languages={"Python": (".py",), "SQL": (".sql",), "Ada": (".ada",), "C#": (".cs",)},
)
MERGES = {
    34: "5efa8722",
    36: "8657b71b",
    37: "3d27766f",
    38: "a7f3467f",
    43: "16861101",
    44: "abfdd37c",
}


@pytest.mark.parametrize(
    ("path", "found"),
    [
        ("docs/readme.md", ("outside", None)),
        ("srcs/main.py", ("outside", None)),
        ("src/main.py", ("source", "Python")),
        ("SRC\\Tools\\Build.PY", ("source", "Python")),
        ("db/schema.sql", ("source", "SQL")),
        ("src/orders_sql.1.ada", ("generated", None)),
        ("src/Form1.Designer.cs", ("generated", None)),
        ("src/orders.com.co7.1.ada", ("generated", None)),
        ("src/orders.com.1.ada", ("source", "Ada")),
        ("src/orders.ada", ("source", "Ada")),
        ("src/notes.txt", ("untracked", None)),
        ("src/Makefile", ("untracked", None)),
    ],
)
def test_a_file_is_classed_by_its_folder_its_generated_pattern_and_its_extension(
    path: str, found: tuple[str, str | None]
) -> None:
    assert lines.classed(path, TRACKED) == found


def full(folder: Path, prefixes: list[str]) -> list[str]:
    with store.connect(folder) as db:
        return [
            str(db.execute('SELECT id FROM "commit" WHERE id LIKE ?', (p + "%",)).fetchone()[0])
            for p in prefixes
        ]


def test_a_releases_delivering_commits_are_the_merge_commits_it_adds(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        found = lines.delivering_release(db, s, FR, None)
    assert sorted(c[:8] for c in found) == sorted(MERGES[n] for n in (34, 36, 43, 44))


def test_a_periods_delivering_commits_are_those_of_the_pull_requests_completed_on_its_days(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        on_the_day = lines.delivering_period(db, s, "2026-10-10", "2026-10-10")
        after = lines.delivering_period(db, s, "2026-10-11", "2026-10-31")
    assert sorted(c[:8] for c in on_the_day) == sorted(MERGES.values())
    assert after == []


def counted(folder: Path, commit: str, files: list[tuple[str, int | None, int | None]]) -> None:
    with store.connect(folder) as db:
        db.execute(
            "INSERT OR REPLACE INTO commit_scan (commit_id, files, scanned_at, counted)"
            " VALUES (?,?,'2026-10-24T10:00:00Z',1)",
            (commit, len(files)),
        )
        db.executemany(
            "INSERT INTO commit_file (commit_id, path, change, lines_added, lines_removed)"
            " VALUES (?,?,'edit',?,?)",
            [(commit, path, added, removed) for path, added, removed in files],
        )
        db.commit()


def test_the_counts_by_language_the_total_and_the_other_classes_apart(tmp_path: Path) -> None:
    loaded(tmp_path, tags=True)
    first, second = full(tmp_path, [MERGES[34], MERGES[36]])
    counted(tmp_path, first, [("src/a.py", 10, 2), ("src/b.sql", 0, 3), ("docs/x.md", 4, 4)])
    counted(
        tmp_path,
        second,
        [("src/c.py", 5, 0), ("src/logo.png", None, None), ("src/q_sql.1.ada", 9, 9)],
    )
    with store.connect(tmp_path) as db:
        rows, uncounted = lines.counts(db, TRACKED, [first, second])
    assert rows == [
        {"Class": "source", "Language": "Python", "Files": 2, "Added": 15, "Removed": 2},
        {"Class": "source", "Language": "SQL", "Files": 1, "Added": 0, "Removed": 3},
        {"Class": "source", "Language": "Total", "Files": 3, "Added": 15, "Removed": 5},
        {"Class": "generated", "Language": "", "Files": 1, "Added": "", "Removed": ""},
        {"Class": "outside", "Language": "", "Files": 1, "Added": "", "Removed": ""},
        {"Class": "untracked", "Language": "", "Files": 1, "Added": "", "Removed": ""},
    ]
    assert uncounted == []


def test_a_source_file_with_no_counts_is_a_file_changed_with_no_lines(tmp_path: Path) -> None:
    loaded(tmp_path, tags=True)
    (first,) = full(tmp_path, [MERGES[34]])
    counted(tmp_path, first, [("src/data.py", None, None)])
    with store.connect(tmp_path) as db:
        rows, _ = lines.counts(db, TRACKED, [first])
    assert rows[0] == {
        "Class": "source",
        "Language": "Python",
        "Files": 1,
        "Added": 0,
        "Removed": 0,
    }


def test_a_delivering_commit_not_counted_is_named(tmp_path: Path) -> None:
    loaded(tmp_path, tags=True)
    first, second = full(tmp_path, [MERGES[34], MERGES[36]])
    counted(tmp_path, first, [("src/a.py", 1, 0)])
    with store.connect(tmp_path) as db:
        _, uncounted = lines.counts(db, TRACKED, [first, second])
    assert uncounted == [second]
