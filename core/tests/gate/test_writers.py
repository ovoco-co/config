from pathlib import Path

from kitcore.gate.writers import package_modules, writer_hits

LISTED = ("cmdbkit/records/load.py",)


def test_insert_literal() -> None:
    module = (
        "import pytds\n\n\n"
        'def save(cursor):\n    cursor.execute("INSERT INTO cm.part (Name) VALUES (%s)", ("P1",))\n'
    )
    assert writer_hits({"cmdbkit/sets/merge.py": module}, LISTED) == [
        "cmdbkit/sets/merge.py:5: INSERT"
    ]


def test_fstring_update() -> None:
    module = (
        "import pytds\n\n\n"
        'def mark(cursor, table):\n    cursor.execute(f"UPDATE cm.{table} SET Done = 1")\n'
    )
    assert writer_hits({"cmdbkit/mark.py": module}, LISTED) == ["cmdbkit/mark.py:5: UPDATE"]


def test_constant_delete() -> None:
    module = (
        "import pytds\n\n"
        'REMOVE = (\n    "DELETE FROM cm.part "\n    "WHERE Name = %s"\n)\n\n\n'
        "def remove(cursor, names):\n    cursor.executemany(REMOVE, names)\n"
    )
    assert writer_hits({"cmdbkit/prune.py": module}, LISTED) == ["cmdbkit/prune.py:4: DELETE"]


def test_sqlite_module() -> None:
    module = (
        "import sqlite3\n\n\ndef add(db: sqlite3.Connection):\n"
        '    db.execute("INSERT INTO work_item (id) VALUES (?)", (1,))\n'
    )
    assert writer_hits({"cmkit/record/store.py": module}, LISTED) == []


def test_listed_writer() -> None:
    module = (
        "import pytds\n\n\n"
        'def load(cursor):\n    cursor.execute("INSERT INTO cm.part VALUES (1)")\n'
    )
    assert writer_hits({"cmdbkit/records/load.py": module}, LISTED) == []


def test_select() -> None:
    module = (
        'import pytds\n\n\ndef count(cursor):\n    cursor.execute("SELECT COUNT(*) FROM cm.part")\n'
    )
    assert writer_hits({"cmdbkit/count.py": module}, LISTED) == []


def test_tests_not_read(tmp_path: Path) -> None:
    (tmp_path / "cmdbkit" / "tests").mkdir(parents=True)
    (tmp_path / "cmdbkit" / "load.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "cmdbkit" / "tests" / "test_load.py").write_text("y = 2\n", encoding="utf-8")
    assert package_modules(tmp_path, "cmdbkit") == {"cmdbkit/load.py": "x = 1\n"}


def test_only_sql_server_modules_and_any_write_string() -> None:
    modules = {
        "cmdbkit/database.py": "import pytds\n\n\ndef run(connection, statements):\n    pass\n",
        "cmdbkit/sets/merge.py": (
            "from cmdbkit import database\n\n\ndef merge(connection, table):\n"
            '    database.run(connection, [f"MERGE INTO cm.{table} AS t USING s ON 1 = 0;"])\n'
        ),
        "cmkit/transfer/book.py": (
            "from cmkit.record import store\n\n\ndef book(folder):\n"
            "    with store.connect(folder) as db:\n"
            '        db.execute("INSERT INTO receipt VALUES (1)")\n'
        ),
        "cmdbkit/notes.py": (
            '"""Create the notes; nothing here reaches SQL Server."""\n'
            "from cmdbkit import database\n"
        ),
    }
    assert writer_hits(modules, LISTED) == ["cmdbkit/sets/merge.py:5: MERGE"]
