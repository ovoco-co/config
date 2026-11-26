"""A database's design read from SQL Server's catalog, kept as a reading, and compared."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.release import audit as release_audit
from cmkit.release import design, history, scripts
from cmkit.store import store, types
from tests.unit.status_store import FR, WORKSPACE, loaded

# A catalog row: kind, schema, name, the parent's schema and name, then a column's type figures
TABLE = ("table", "dbo", "Orders", None, None, None, None, None, None)
COLUMN = ("column", "dbo", "Total", "dbo", "Orders", "decimal", 9, 10, 2)
KEY = ("key", "dbo", "PK_Orders", "dbo", "Orders", None, None, None, None)
FUNCTION = ("function", "dbo", "fn_total", None, None, None, None, None, None)
PROCEDURE = ("stored procedure", "dbo", "usp_close", None, None, None, None, None, None)


def test_each_catalog_row_is_one_object_with_its_table_as_parent_for_a_column_and_a_key() -> None:
    assert design.objects([TABLE, COLUMN, KEY, FUNCTION, PROCEDURE]) == [
        design.DesignObject("table", "", "Orders", ""),
        design.DesignObject("column", "Orders", "Total", "decimal(10,2)"),
        design.DesignObject("key", "Orders", "PK_Orders", ""),
        design.DesignObject("function", "", "fn_total", ""),
        design.DesignObject("stored procedure", "", "usp_close", ""),
    ]


def test_a_name_outside_dbo_keeps_its_schema() -> None:
    rows = [
        ("table", "audit", "Log", None, None, None, None, None, None),
        ("column", "audit", "At", "audit", "Log", "int", 4, 10, 0),
    ]
    assert design.objects(rows) == [
        design.DesignObject("table", "", "audit.Log", ""),
        design.DesignObject("column", "audit.Log", "At", "int"),
    ]


@pytest.mark.parametrize(
    ("given", "declared"),
    [
        (("nvarchar", 128, 0, 0), "nvarchar(64)"),
        (("nchar", 20, 0, 0), "nchar(10)"),
        (("nvarchar", -1, 0, 0), "nvarchar(max)"),
        (("varchar", 10, 0, 0), "varchar(10)"),
        (("varbinary", -1, 0, 0), "varbinary(max)"),
        (("decimal", 9, 10, 2), "decimal(10,2)"),
        (("numeric", 5, 7, 0), "numeric(7,0)"),
        (("datetime2", 8, 27, 7), "datetime2(7)"),
        (("time", 5, 16, 7), "time(7)"),
        (("int", 4, 10, 0), "int"),
        (("datetime", 8, 23, 3), "datetime"),
    ],
)
def test_a_columns_declared_type_is_written_as_sql_server_declares_it(
    given: tuple[str, int, int, int], declared: str
) -> None:
    assert design.declared(*given) == declared


def test_a_reading_with_no_table_is_refused_naming_the_database_server_and_view_definition() -> (
    None
):
    with pytest.raises(design.Refused) as caught:
        design.reading_of([FUNCTION], "Planner", "db-host")
    assert str(caught.value) == (
        "The design of Planner on db-host has no table. A login with no permission on the"
        " database's objects reads none and is told nothing; grant it VIEW DEFINITION"
    )


def test_a_reading_with_a_table_is_its_objects() -> None:
    assert design.reading_of([TABLE, COLUMN], "Planner", "db-host") == design.objects(
        [TABLE, COLUMN]
    )


def test_the_counts_name_each_kind_in_the_designs_order() -> None:
    found = design.objects([TABLE, COLUMN, KEY, FUNCTION, PROCEDURE, COLUMN])
    assert design.counts(found) == "1 table, 2 column, 1 key, 1 function, 1 stored procedure"


# Keeping a reading


def kept_store(tmp_path: Path) -> Path:
    loaded(tmp_path, tags=True)
    return tmp_path


FIRST = design.objects([TABLE, COLUMN])
SECOND = design.objects([TABLE, COLUMN, KEY])


def test_design_object_is_a_record_type_of_the_release_loader_keyed_by_its_reading_and_object() -> (
    None
):
    found = {t.name: t for t in types.RECORD_TYPES}["design_object"]
    assert (found.loader, found.module) == ("release", "Release")
    assert found.key == (
        "database",
        "side",
        "release",
        "object_type",
        "parent_object",
        "object_name",
    )


def test_a_reading_is_kept_and_read_back(tmp_path: Path) -> None:
    folder = kept_store(tmp_path)
    assert design.keep(folder, "Planner", "designed", FR, FIRST, "T1", dry_run=False) is False
    assert design.kept(folder, "Planner", "designed", FR) == FIRST


def test_a_second_reading_of_the_same_database_side_and_tag_replaces_the_first(
    tmp_path: Path,
) -> None:
    folder = kept_store(tmp_path)
    design.keep(folder, "Planner", "designed", FR, FIRST, "T1", dry_run=False)
    design.keep(folder, "Planner", "delivered", FR, FIRST, "T1", dry_run=False)
    assert design.keep(folder, "Planner", "designed", FR, SECOND, "T2", dry_run=False) is True
    assert design.kept(folder, "Planner", "designed", FR) == SECOND
    assert design.kept(folder, "Planner", "delivered", FR) == FIRST


def test_a_dry_run_keeps_nothing_and_says_whether_it_would_replace(tmp_path: Path) -> None:
    folder = kept_store(tmp_path)
    assert design.keep(folder, "Planner", "designed", FR, FIRST, "T1", dry_run=True) is False
    assert design.kept(folder, "Planner", "designed", FR) == []
    design.keep(folder, "Planner", "designed", FR, FIRST, "T1", dry_run=False)
    assert design.keep(folder, "Planner", "designed", FR, SECOND, "T2", dry_run=True) is True
    assert design.kept(folder, "Planner", "designed", FR) == FIRST


def test_a_reading_for_a_tag_the_store_lacks_is_refused_naming_it(tmp_path: Path) -> None:
    folder = kept_store(tmp_path)
    with pytest.raises(history.NoTag, match="Tag v9 is not in the store; run cm record load tags"):
        design.keep(folder, "Planner", "designed", "v9", FIRST, "T1", dry_run=False)


# The comparison

ORDERS = design.DesignObject("table", "", "Orders", "")
TOTAL = design.DesignObject("column", "Orders", "Total", "decimal(10,2)")


def test_the_same_readings_have_no_difference() -> None:
    assert design.differences([ORDERS, TOTAL], [TOTAL, ORDERS]) == []


def test_a_column_on_the_designed_side_alone_is_named_with_that_side() -> None:
    assert design.differences([ORDERS, TOTAL], [ORDERS]) == [
        design.Difference("column", "Orders", "Total", "decimal(10,2)", "")
    ]


def test_each_kind_of_object_on_one_side_alone_is_named_with_its_side() -> None:
    lone = [
        design.DesignObject("table", "", "Log", ""),
        design.DesignObject("key", "Orders", "PK_Orders", ""),
        design.DesignObject("function", "", "fn_total", ""),
        design.DesignObject("stored procedure", "", "usp_close", ""),
    ]
    assert design.differences([ORDERS], [ORDERS, *lone]) == [
        design.Difference("function", "", "fn_total", "", "present"),
        design.Difference("key", "Orders", "PK_Orders", "", "present"),
        design.Difference("stored procedure", "", "usp_close", "", "present"),
        design.Difference("table", "", "Log", "", "present"),
    ]


def test_a_column_on_both_sides_with_different_declared_types_is_named_with_both() -> None:
    wider = design.DesignObject("column", "Orders", "Total", "decimal(12,2)")
    assert design.differences([ORDERS, TOTAL], [ORDERS, wider]) == [
        design.Difference("column", "Orders", "Total", "decimal(10,2)", "decimal(12,2)")
    ]


def test_the_comparison_reads_both_kept_readings(tmp_path: Path) -> None:
    folder = kept_store(tmp_path)
    design.keep(folder, "Planner", "designed", FR, [ORDERS, TOTAL], "T1", dry_run=False)
    design.keep(folder, "Planner", "delivered", FR, [ORDERS], "T1", dry_run=False)
    assert design.compare(folder, "Planner", FR) == [
        design.Difference("column", "Orders", "Total", "decimal(10,2)", "")
    ]


@pytest.mark.parametrize("missing", ["designed", "delivered"])
def test_a_missing_reading_is_named_with_the_command_that_takes_it(
    tmp_path: Path, missing: str
) -> None:
    folder = kept_store(tmp_path)
    present = "delivered" if missing == "designed" else "designed"
    design.keep(folder, "Planner", present, FR, [ORDERS], "T1", dry_run=False)
    with pytest.raises(design.Refused) as caught:
        design.compare(folder, "Planner", FR)
    assert str(caught.value) == (
        f"No {missing} reading of Planner at {FR}; run"
        f" cm release design {FR} --database Planner --side {missing}"
    )


def test_the_evidence_file_holds_the_comparison(tmp_path: Path) -> None:
    found = [design.Difference("column", "Orders", "Total", "decimal(10,2)", "")]
    path = design.evidence(tmp_path / "output", "Planner", "v1/x", found, "2026-10-25T10:00:00Z")
    assert path.parent == tmp_path / "output" / "evidence"
    assert path.name.startswith("design-check-Planner-v1-x-")
    assert json.loads(path.read_text()) == {
        "database": "Planner",
        "release": "v1/x",
        "ran_at": "2026-10-25T10:00:00Z",
        "result": "differ",
        "differences": [
            {
                "object_type": "column",
                "parent_object": "Orders",
                "object_name": "Total",
                "designed": "decimal(10,2)",
                "delivered": "",
            }
        ],
    }
    same = design.evidence(tmp_path / "output", "Planner", "v2", [], "2026-10-25T10:00:00Z")
    assert json.loads(same.read_text())["result"] == "same"


# The commands

DESIGNS = '[designs.Planner]\nserver = "db-host"\nuser = "reader"\n'
DESIGNS += 'designed = "Planner_Design"\ndelivered = "Planner"\n'
SIGNED = {"CM_DESIGN_PASSWORD": "not-a-real-password"}


def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rows: list[Any]) -> Path:
    from kitcore import sqlserver as database

    loaded(tmp_path, tags=True, workspace=WORKSPACE + DESIGNS)

    @contextmanager
    def connect(place: Any, name: str, environ: Any) -> Iterator[object]:
        yield object()

    monkeypatch.setattr(database, "connect", connect)
    monkeypatch.setattr(database, "query", lambda _connection, _text: rows)
    for name, value in SIGNED.items():
        monkeypatch.setenv(name, value)
    return tmp_path


def run(folder: Path, capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str, str]:
    try:
        code = cli.main(["--workspace", str(folder), "release", *args])
    except SystemExit as stopped:
        code = int(stopped.code or 0)
    out = capsys.readouterr()
    return code, out.out, out.err


def test_design_reads_and_keeps_a_reading_and_a_second_replaces_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, monkeypatch, [TABLE, COLUMN, KEY])
    reading = ("design", FR, "--database", "Planner", "--side", "designed")
    code, out, _ = run(folder, capsys, *reading)
    assert (code, out.splitlines()) == (
        0,
        [
            f"Read Planner designed at {FR}: 1 table, 1 column, 1 key, 0 function,"
            " 0 stored procedure",
            "Kept",
        ],
    )
    assert run(folder, capsys, *reading)[1].splitlines()[-1] == "Replaced the earlier reading"
    assert design.kept(folder, "Planner", "designed", FR) == design.objects([TABLE, COLUMN, KEY])


def test_design_reads_the_side_its_section_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from kitcore import sqlserver as database

    folder = workspace(tmp_path, monkeypatch, [TABLE])
    opened: list[str] = []

    @contextmanager
    def connect(place: Any, name: str, environ: Any) -> Iterator[object]:
        opened.append(f"{name} on {place.server}")
        yield object()

    monkeypatch.setattr(database, "connect", connect)
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "delivered")
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "designed")
    assert opened == ["Planner on db-host", "Planner_Design on db-host"]


def test_a_dry_run_reads_and_keeps_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, monkeypatch, [TABLE])
    code, out, _ = run(
        folder, capsys, "design", FR, "--database", "Planner", "--side", "designed", "--dry-run"
    )
    assert (code, out.splitlines()[-1]) == (0, "Dry run: nothing written")
    assert design.kept(folder, "Planner", "designed", FR) == []


@pytest.mark.parametrize(
    ("database", "rows", "message"),
    [
        ("Ledger", [TABLE], "Settings file names no designs.Ledger"),
        ("Planner", [FUNCTION], "The design of Planner_Design on db-host has no table."),
    ],
)
def test_design_exits_2_naming_a_missing_section_or_an_empty_reading(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    database: str,
    rows: list[Any],
    message: str,
) -> None:
    folder = workspace(tmp_path, monkeypatch, rows)
    code, out, err = run(folder, capsys, "design", FR, "--database", database, "--side", "designed")
    assert (code, out) == (2, "")
    assert err.startswith(message)
    assert design.kept(folder, "Planner", "designed", FR) == []


def test_design_check_says_the_same_and_exits_0(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, monkeypatch, [TABLE])
    for side in ("designed", "delivered"):
        run(folder, capsys, "design", FR, "--database", "Planner", "--side", side)
    code, out, _ = run(folder, capsys, "design-check", FR, "--database", "Planner")
    assert code == 0
    assert out.splitlines()[0] == (
        f"Planner at {FR}: the design and delivered databases are the same"
    )
    assert out.splitlines()[-1].startswith("Evidence: ")


def test_design_check_names_each_difference_and_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from kitcore import sqlserver as database

    folder = workspace(tmp_path, monkeypatch, [TABLE, COLUMN])
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "designed")
    monkeypatch.setattr(database, "query", lambda _connection, _text: [TABLE])
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "delivered")
    code, out, _ = run(folder, capsys, "design-check", FR, "--database", "Planner")
    assert code == 1
    assert out.splitlines()[0] == f"Planner at {FR}: 1 difference"
    assert "Total" in out and "decimal(10,2)" in out
    assert (
        cli.main(
            [
                "--workspace",
                str(folder),
                "--json",
                "release",
                "design-check",
                FR,
                "--database",
                "Planner",
            ]
        )
        == 1
    )
    found = json.loads(capsys.readouterr().out)
    assert (found["result"], len(found["differences"])) == ("differ", 1)
    assert Path(found["evidence"]).is_file()


def test_design_check_with_a_reading_missing_exits_2_naming_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, monkeypatch, [TABLE])
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "designed")
    code, out, err = run(folder, capsys, "design-check", FR, "--database", "Planner")
    assert (code, out) == (2, "")
    assert err.startswith(f"No delivered reading of Planner at {FR}")


def test_design_prints_json_on_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, monkeypatch, [TABLE, COLUMN])
    argv = ["--workspace", str(folder), "--json", "release", "design", FR]
    assert cli.main([*argv, "--database", "Planner", "--side", "designed"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "database": "Planner",
        "side": "designed",
        "release": FR,
        "counts": {"table": 1, "column": 1, "key": 0, "function": 0, "stored procedure": 0},
        "kept": "kept",
    }
    assert cli.main([*argv, "--database", "Planner", "--side", "designed", "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["kept"] == "dry run"
    assert cli.main([*argv, "--database", "Planner", "--side", "designed"]) == 0
    assert json.loads(capsys.readouterr().out)["kept"] == "replaced"


def test_design_check_of_a_database_with_no_section_names_the_section(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, monkeypatch, [TABLE])
    code, out, err = run(folder, capsys, "design-check", FR, "--database", "Ledger")
    assert (code, out) == (2, "")
    assert err.startswith("Settings file names no designs.Ledger")


# The audit of a release's design against the changes its scripts asked for

REGION = design.DesignObject("column", "Orders", "Region", "varchar(8)")
WIDER = design.DesignObject("column", "Orders", "Total", "decimal(12,2)")
LOG = design.DesignObject("table", "", "Log", "")


def credited(change: str, action: str, kind: str, parent: str, name: str) -> design.Credited:
    return design.Credited(scripts.Request(kind, parent, name, action), change, "c0ffee12")


def test_the_design_changes_between_two_readings_are_added_removed_and_retyped() -> None:
    before = [ORDERS, TOTAL, LOG]
    after = [ORDERS, WIDER, REGION]
    assert design.changes_between(before, after) == [
        design.DesignChange("added", "column", "Orders", "Region", "", "varchar(8)", ()),
        design.DesignChange("removed", "table", "", "Log", "", "", ()),
        design.DesignChange(
            "retyped", "column", "Orders", "Total", "decimal(10,2)", "decimal(12,2)", ()
        ),
    ]


def test_a_difference_a_change_asked_for_is_credited_to_it_and_the_audit_passes() -> None:
    found = design.audited(
        [ORDERS, TOTAL, LOG],
        [ORDERS, WIDER, REGION],
        [
            credited("AB#11", "add", "column", "Orders", "Region"),
            credited("AB#12", "delete", "table", "", "Log"),
            credited("AB#12", "update", "column", "Orders", "Total"),
        ],
        [],
    )
    assert [c.requested_by for c in found.changes] == [("AB#11",), ("AB#12",), ("AB#12",)]
    assert (found.not_shown, found.exit) == ([], 0)


def test_a_difference_no_change_asked_for_reads_not_requested_and_exits_1() -> None:
    found = design.audited([ORDERS], [ORDERS, REGION], [], [])
    assert [c.requested_by for c in found.changes] == [()]
    assert found.exit == 1


def test_a_requested_structural_change_the_later_reading_does_not_show_is_listed_and_exits_1() -> (
    None
):
    asked = credited("AB#13", "add", "column", "Orders", "Region")
    found = design.audited([ORDERS], [ORDERS], [asked], [])
    assert (found.changes, found.not_shown, found.exit) == ([], [asked], 1)


def test_a_request_from_a_commit_with_no_change_credits_nothing_and_is_listed_apart() -> None:
    unlinked = credited("", "add", "column", "Orders", "Region")
    found = design.audited([ORDERS], [ORDERS, REGION], [unlinked], [])
    assert [c.requested_by for c in found.changes] == [()]
    assert (found.not_shown, found.unlinked, found.exit) == ([], [unlinked], 1)


def test_a_data_change_is_listed_apart_and_is_no_finding() -> None:
    data = design.DataChange("AB#14", "c0ffee12", "db/data/defaults.sql")
    found = design.audited([ORDERS], [ORDERS], [], [data])
    assert (found.data, found.exit) == ([data], 0)


def test_two_changes_asking_for_one_difference_are_both_credited_once() -> None:
    found = design.audited(
        [ORDERS],
        [ORDERS, REGION],
        [
            credited("AB#16", "add", "column", "Orders", "Region"),
            credited("AB#15", "add", "column", "Orders", "Region"),
            credited("AB#15", "add", "column", "Orders", "Region"),
        ],
        [],
    )
    assert [c.requested_by for c in found.changes] == [("AB#15", "AB#16")]


def test_a_key_delete_request_of_a_key_the_earlier_reading_lacks_asks_for_nothing() -> None:
    asked = credited("AB#17", "delete", "key", "Orders", "DF_Orders_Total")
    found = design.audited([ORDERS, TOTAL], [ORDERS, TOTAL], [asked], [])
    assert (found.changes, found.not_shown, found.exit) == ([], [], 0)


def test_names_are_matched_with_their_case_folded_and_shown_as_the_reading_spells_them() -> None:
    lower = [
        design.DesignObject("table", "", "orders", ""),
        design.DesignObject("column", "orders", "total", "decimal(10,2)"),
    ]
    assert design.differences([ORDERS, TOTAL], lower) == []
    asked = credited("AB#18", "add", "column", "orders", "region")
    found = design.audited([ORDERS], [ORDERS, REGION], [asked], [])
    assert [(c.object_name, c.requested_by) for c in found.changes] == [("Region", ("AB#18",))]
    assert (found.not_shown, found.exit) == ([], 0)


def test_the_release_commits_are_the_audits_on_branch_commits_with_their_full_ids_and_changes(
    tmp_path: Path,
) -> None:
    found_settings = loaded(tmp_path, tags=True)
    earlier, commits = design.release_commits(found_settings, tmp_path, FR, None)
    judged = release_audit.rows(found_settings, tmp_path, FR, None).rows
    on_branch = [r for r in judged if r["Status"] != release_audit.OFF_BRANCH]
    assert earlier == "Release-1.0.0-ER-B1"
    assert [(c[:8], change) for c, change in commits] == [
        (r["Commit"], str(r["Change"])) for r in on_branch
    ]
    assert all(len(c) == 40 for c, _ in commits)


ADDS_REGION = """diff --git a/db/050.sql b/db/050.sql
new file mode 100644
--- /dev/null
+++ b/db/050.sql
@@ -0,0 +1 @@
+ALTER TABLE Orders ADD Region varchar(8) NULL;
"""


def test_the_requests_of_each_commit_carry_its_change_and_its_data_changes_apart() -> None:
    diffs = {"a" * 40: ADDS_REGION, "b" * 40: DATA_ONLY, "c" * 40: ""}
    asked, data = design.requested(
        [("a" * 40, "217"), ("b" * 40, "218"), ("c" * 40, "")], diffs.__getitem__
    )
    assert asked == [
        design.Credited(scripts.Request("column", "Orders", "Region", "add"), "217", "a" * 8)
    ]
    assert data == [design.DataChange("218", "b" * 8, "db/data/defaults.sql")]


DATA_ONLY = """diff --git a/db/data/defaults.sql b/db/data/defaults.sql
--- a/db/data/defaults.sql
+++ b/db/data/defaults.sql
@@ -1 +1,2 @@
 INSERT INTO Region VALUES ('N');
+INSERT INTO Region VALUES ('S');
"""


def test_a_commit_the_clone_cannot_give_is_refused_naming_it() -> None:
    with pytest.raises(design.Refused) as caught:
        design.requested([("d" * 40, "217")], lambda _commit: None)
    assert str(caught.value) == (
        f"The clone cannot give commit {'d' * 40} or its first parent; fetch it and audit again"
    )


def test_the_audits_evidence_file_holds_the_changes_and_the_requests_apart(tmp_path: Path) -> None:
    asked = credited("AB#13", "add", "column", "Orders", "Region")
    found = design.audited([ORDERS], [ORDERS, LOG], [asked], [])
    path = design.audit_evidence(
        tmp_path / "output", "Planner", "v2", "v1", found, "2026-10-25T10:00:00Z"
    )
    assert path.parent == tmp_path / "output" / "evidence"
    assert path.name.startswith("design-audit-Planner-v2-")
    body = json.loads(path.read_text())
    assert (body["release"], body["since"], body["result"]) == ("v2", "v1", "fail")
    assert body["changes"][0]["requested_by"] == []
    assert body["not_shown"][0]["change"] == "AB#13"
    assert (body["unlinked"], body["data"]) == ([], [])


# The audit command

EARLIER = "Release-1.0.0-ER-B1"
CLONED = WORKSPACE.replace(
    'integration_branch = "DevMaster"\n', 'integration_branch = "DevMaster"\nclone = "clone"\n'
)
FOLDERS = 'folders = ["db"]\n'


def audit_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    diff: str,
    earlier: str | None = EARLIER,
    lines: str = CLONED + DESIGNS + FOLDERS,
) -> Path:
    from cmkit.record import numstat

    loaded(tmp_path, tags=True, workspace=lines)
    design.keep(tmp_path, "Planner", "delivered", EARLIER, [ORDERS], "T1", dry_run=False)
    design.keep(tmp_path, "Planner", "delivered", FR, [ORDERS, REGION], "T1", dry_run=False)
    monkeypatch.setattr(
        design, "release_commits", lambda *_: (earlier, [("a" * 40, "217")] if earlier else [])
    )
    monkeypatch.setattr(numstat, "check", lambda _clone: None)
    monkeypatch.setattr(numstat, "shown", lambda *_: diff)
    return tmp_path


def test_design_audit_credits_each_change_and_exits_0(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = audit_workspace(tmp_path, monkeypatch, ADDS_REGION)
    code, out, _ = run(folder, capsys, "design-audit", FR, "--database", "Planner")
    lines = out.splitlines()
    assert code == 0
    assert lines[0] == f"Planner from {EARLIER} to {FR}: 1 change, 0 not requested, 0 not shown"
    assert "Region" in out and "217" in out
    assert lines[-1].startswith("Evidence: ")


def test_design_audit_names_a_change_no_one_asked_for_and_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = audit_workspace(tmp_path, monkeypatch, "")
    code, out, _ = run(folder, capsys, "design-audit", FR, "--database", "Planner")
    assert code == 1
    assert out.splitlines()[0].endswith("1 change, 1 not requested, 0 not shown")
    assert any("Region" in line and "not requested" in line for line in out.splitlines())


def test_design_audit_prints_json_on_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = audit_workspace(tmp_path, monkeypatch, ADDS_REGION)
    argv = ["--workspace", str(folder), "--json", "release", "design-audit", FR]
    assert cli.main([*argv, "--database", "Planner"]) == 0
    found = json.loads(capsys.readouterr().out)
    assert (found["release"], found["since"], found["result"]) == (FR, EARLIER, "pass")
    assert found["changes"][0]["requested_by"] == ["217"]
    assert Path(found["evidence"]).is_file()


@pytest.mark.parametrize(
    ("lines", "earlier", "message"),
    [
        (CLONED + DESIGNS, EARLIER, "Settings file names no designs.Planner.folders"),
        (
            WORKSPACE + DESIGNS + FOLDERS,
            EARLIER,
            "Settings file names no clone for Example-Project",
        ),
        (CLONED + DESIGNS + FOLDERS, None, f"No release before {FR}; the audit compares two"),
    ],
)
def test_design_audit_exits_2_naming_what_it_lacks(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    lines: str,
    earlier: str | None,
    message: str,
) -> None:
    folder = audit_workspace(tmp_path, monkeypatch, ADDS_REGION, earlier, lines)
    code, out, err = run(folder, capsys, "design-audit", FR, "--database", "Planner")
    assert (code, out) == (2, "")
    assert err.startswith(message)


def test_design_audit_with_no_reading_of_the_release_before_exits_2_naming_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = audit_workspace(tmp_path, monkeypatch, ADDS_REGION)
    design.keep(folder, "Planner", "delivered", EARLIER, [], "T2", dry_run=False)
    code, out, err = run(folder, capsys, "design-audit", FR, "--database", "Planner")
    assert (code, out) == (2, "")
    assert err.startswith(f"No delivered reading of Planner at {EARLIER}; run cm release design")


def test_design_audit_of_a_clone_that_is_not_a_repository_exits_2_naming_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = audit_workspace(tmp_path, monkeypatch, ADDS_REGION)
    monkeypatch.undo()
    monkeypatch.setattr(design, "release_commits", lambda *_: (EARLIER, []))
    code, _, err = run(folder, capsys, "design-audit", FR, "--database", "Planner")
    assert code == 2
    assert "is not a Git repository" in err


# Findings of the release

PROC = design.DesignObject("stored procedure", "", "usp_close", "")


def test_an_unrequested_change_of_the_audit_is_a_finding_named_by_its_kind_and_object() -> None:
    found = design.audited([ORDERS], [ORDERS, REGION, PROC], [], [])
    assert design.audit_findings("Planner", found) == [
        design.Finding("Planner/audit/added/column/Orders.Region", "not requested", ""),
        design.Finding("Planner/audit/added/stored-procedure/usp_close", "not requested", ""),
    ]


def test_a_request_not_shown_is_a_finding_with_its_change() -> None:
    asked = credited("217", "add", "column", "Orders", "Region")
    found = design.audited([ORDERS], [ORDERS], [asked], [])
    assert design.audit_findings("Planner", found) == [
        design.Finding("Planner/audit/not-shown/add/column/Orders.Region", "not shown", "217")
    ]


def test_a_credited_change_and_a_data_change_are_no_finding() -> None:
    data = design.DataChange("218", "c0ffee12", "db/data/x.sql")
    asked = credited("217", "add", "column", "Orders", "Region")
    found = design.audited([ORDERS], [ORDERS, REGION], [asked], [data])
    assert design.audit_findings("Planner", found) == []


def test_each_difference_of_the_check_is_a_finding_with_the_side_that_has_it() -> None:
    found = design.differences([ORDERS, TOTAL], [ORDERS, WIDER, LOG])
    assert design.check_findings("Planner", found) == [
        design.Finding("Planner/check/column/Orders.Total", "the two types differ", ""),
        design.Finding("Planner/check/table/Log", "on the delivered side alone", ""),
    ]
    assert design.check_findings("Planner", design.differences([ORDERS, LOG], [ORDERS])) == [
        design.Finding("Planner/check/table/Log", "on the designed side alone", "")
    ]


def test_a_runs_findings_replace_its_kinds_earlier_ones_and_leave_the_others(
    tmp_path: Path,
) -> None:
    folder = kept_store(tmp_path)
    first = [design.Finding("Planner/audit/added/table/Log", "not requested", "")]
    checked = [design.Finding("Planner/check/table/Log", "on the delivered side alone", "")]
    other = [design.Finding("Ledger/audit/added/table/Log", "not requested", "")]
    design.keep_findings(folder, FR, "Planner", "audit", first, "T1")
    design.keep_findings(folder, FR, "Planner", "check", checked, "T1")
    design.keep_findings(folder, FR, "Ledger", "audit", other, "T1")
    later = [design.Finding("Planner/audit/added/column/Orders.Region", "not requested", "")]
    design.keep_findings(folder, FR, "Planner", "audit", later, "T2")
    assert design.findings_of(folder, FR) == sorted(later + checked + other)
    design.keep_findings(folder, FR, "Planner", "audit", [], "T3")
    assert design.findings_of(folder, FR) == sorted(checked + other)


def test_design_audit_keeps_its_findings_as_it_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = audit_workspace(tmp_path, monkeypatch, "")
    run(folder, capsys, "design-audit", FR, "--database", "Planner")
    assert design.findings_of(folder, FR) == [
        design.Finding("Planner/audit/added/column/Orders.Region", "not requested", "")
    ]
    monkeypatch.setattr("cmkit.record.numstat.shown", lambda *_: ADDS_REGION)
    run(folder, capsys, "design-audit", FR, "--database", "Planner")
    assert design.findings_of(folder, FR) == []


def test_design_check_keeps_its_differences_as_findings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from kitcore import sqlserver as database

    folder = workspace(tmp_path, monkeypatch, [TABLE, COLUMN])
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "designed")
    monkeypatch.setattr(database, "query", lambda _connection, _text: [TABLE])
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "delivered")
    run(folder, capsys, "design-check", FR, "--database", "Planner")
    assert design.findings_of(folder, FR) == [
        design.Finding("Planner/check/column/Orders.Total", "on the designed side alone", "")
    ]


def test_two_requests_for_one_object_not_shown_are_one_finding_with_both_changes(
    tmp_path: Path,
) -> None:
    asked = [
        design.Credited(scripts.Request("table", "", "X", "add"), "217", "aaaaaaaa"),
        design.Credited(scripts.Request("table", "", "X", "add"), "217", "cccccccc"),
        design.Credited(scripts.Request("table", "", "X", "add"), "219", "dddddddd"),
    ]
    found = design.audit_findings("Planner", design.audited([ORDERS], [ORDERS], asked, []))
    assert found == [design.Finding("Planner/audit/not-shown/add/table/X", "not shown", "217, 219")]
    folder = kept_store(tmp_path)
    design.keep_findings(folder, FR, "Planner", "audit", found, "T1")
    assert design.findings_of(folder, FR) == found


def test_design_check_adds_the_finding_table_a_store_from_before_lacks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.store import store

    folder = workspace(tmp_path, monkeypatch, [TABLE, COLUMN])
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "designed")
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "delivered")
    with store.connect(folder) as db:
        db.execute("DROP TABLE design_finding")
    code, _, err = run(folder, capsys, "design-check", FR, "--database", "Planner")
    assert (code, err) == (0, "")
    assert design.findings_of(folder, FR) == []


def test_design_check_on_a_busy_store_exits_2_naming_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.store import store

    folder = workspace(tmp_path, monkeypatch, [TABLE, COLUMN])
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "designed")
    run(folder, capsys, "design", FR, "--database", "Planner", "--side", "delivered")

    def busy(*_: Any) -> None:
        raise store.StoreBusy("The store is in use by another command; wait and run again")

    monkeypatch.setattr(design, "keep_findings", busy)
    code, _, err = run(folder, capsys, "design-check", FR, "--database", "Planner")
    assert (code, err.strip()) == (2, "The store is in use by another command; wait and run again")


def test_design_refuses_a_tag_the_store_lacks_before_it_reads_the_catalog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from kitcore import sqlserver as database

    folder = workspace(tmp_path, monkeypatch, [TABLE, COLUMN])

    def never(_connection: Any, _text: str) -> list[Any]:
        raise AssertionError("the catalog was read")

    monkeypatch.setattr(database, "query", never)
    code, _, err = run(
        folder, capsys, "design", "v9", "--database", "Planner", "--side", "designed"
    )
    assert (code, "v9" in err) == (2, True)


def test_design_audit_takes_since_and_audits_that_range(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = audit_workspace(tmp_path, monkeypatch, ADDS_REGION)
    seen: list[Any] = []

    def commits(*args: Any) -> tuple[str, list[tuple[str, str]]]:
        seen.append(args[3])
        return EARLIER, [("a" * 40, "217")]

    monkeypatch.setattr(design, "release_commits", commits)
    code, _, _ = run(
        folder, capsys, "design-audit", FR, "--database", "Planner", "--since", EARLIER
    )
    assert (code, seen) == (0, [EARLIER])
    code, _, _ = run(folder, capsys, "design-audit", FR, "--database", "Planner")
    assert (code, seen) == (0, [EARLIER, None])


TABLES = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[code]\ndefault = "Example-Project"\n'
    '[code.repositories."Example-Project"]\nintegration_branch = "DevMaster"\n'
    'clone = "main-clone"\n'
)


def _tagged_in(folder: Path, body: str, repository: str) -> settings_module.Settings:
    (folder / "settings.toml").write_text(body)
    store.create(folder)
    with store.connect(folder) as db:
        db.execute(
            "INSERT INTO tag VALUES (?, ?, ?, 0, NULL, NULL, NULL)", (FR, repository, "a" * 40)
        )
        db.commit()
    return settings_module.load(folder)


def test_the_design_audit_reads_the_clone_of_the_repository_the_tag_is_in(tmp_path: Path) -> None:
    from cmkit.release import command

    body = (
        TABLES + '[code.repositories.History]\nintegration_branch = "line-a"\nclone = "history"\n'
    )
    s = _tagged_in(tmp_path, body, "History")
    assert command._clone(s, FR) == tmp_path / "history"


def test_design_audit_names_the_tags_repository_where_its_table_has_no_clone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    body = TABLES + '[code.repositories.History]\nintegration_branch = "line-a"\n'
    _tagged_in(tmp_path, body + DESIGNS + FOLDERS, "History")
    code, out, err = run(tmp_path, capsys, "design-audit", FR, "--database", "Planner")
    assert (code, out) == (2, "")
    assert err.startswith("Settings file names no clone for History; add a clone line to its table")
