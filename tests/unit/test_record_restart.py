import hashlib
import io
import json
import sqlite3
import sys
from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.record import restart
from cmkit.store import store, types
from tests.unit import status_store


class Terminal(io.StringIO):
    """Standard input that is a terminal, with the answer typed."""

    def isatty(self) -> bool:
        return True


def answer(monkeypatch: pytest.MonkeyPatch, typed: str) -> None:
    monkeypatch.setattr(sys, "stdin", Terminal(typed + "\n"))


def hashes(folder: Path) -> dict[str, str]:
    """Return each file's hash, leaving out the workspace lock, which each command opens."""
    return {
        str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.rglob("*"))
        if path.is_file() and path.name != "cm.lock"
    }


def counts(folder: Path) -> dict[str, int]:
    return {name: n for name, n in store.status(folder).items() if n}


def filled(folder: Path) -> None:
    """Load the fixtures, add a decision, report files, and the kept files a person placed."""
    status_store.loaded(folder, tags=True)
    with sqlite3.connect(folder / "record.db") as db:
        db.execute(
            "INSERT INTO control_change (repository, branch, controlled_from, decided_by,"
            " reason, recorded_at)"
            " VALUES ('Example-Project', 'DevMaster', '2026-10-01', 'L', 'r', 't')"
        )
    reports = folder / "output" / "reports"
    reports.mkdir(parents=True)
    (reports / "status-changes-1.csv").write_text("x")
    (reports / "status-approved-1.csv").write_text("x")
    (folder / "output" / "records").mkdir()
    (folder / "output" / "records" / "commit.csv").write_text("x")
    (folder / "output" / "note.txt").write_text("x")
    (folder / "installs.csv").write_text("site,system\n")
    (folder / "cm-decisions.json").write_text("{}")


def restart_cli(
    folder: Path, capsys: pytest.CaptureFixture[str], *extra: str, json_out: bool = False
) -> tuple[int, str, str]:
    before = ["--json"] if json_out else []
    code = cli.main(["--workspace", str(folder), *before, "record", "restart", *extra])
    out, err = capsys.readouterr()
    return code, out, err


def kept(folder: Path) -> dict[str, str]:
    return {k: v for k, v in hashes(folder).items() if k in ("settings.toml", "installs.csv")}


# Acceptance: User Story 3


def test_restart_lists_the_rows_the_output_and_the_kept_files_then_asks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    filled(tmp_path)
    answer(monkeypatch, "no")
    code, out, _ = restart_cli(tmp_path, capsys)
    assert code == 1
    assert "Rows to empty:" in out
    assert "commit: 14" in out
    assert "control_change: 1 (a person's decision; no load brings it back)" in out
    assert f"Output to empty: {tmp_path / 'output'}" in out
    assert "reports: 2 files" in out and "records: 1 files" in out and "note.txt" in out
    assert "Kept:" in out and "settings.toml" in out and "installs.csv" in out
    assert "cm-decisions.json (the gate reads it into the store)" in out
    assert "Empty these? Type yes to go on:" in out


def test_yes_empties_the_rows_and_the_output_and_keeps_the_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    filled(tmp_path)
    before = kept(tmp_path)
    answer(monkeypatch, "yes")
    code, out, err = restart_cli(tmp_path, capsys)
    assert code == 0, err
    assert counts(tmp_path) == {}
    assert list((tmp_path / "output").iterdir()) == []
    assert kept(tmp_path) == before
    assert any(f"Next: {page}" in out for page in ("Work Item Load", "Filled Manuals", "Tokens"))
    filled_again = tmp_path / "second"
    filled_again.mkdir()
    filled(filled_again)
    code, out, _ = restart_cli(filled_again, capsys, "--yes")
    assert code == 0
    assert counts(filled_again) == {}


def test_another_answer_or_a_dry_run_changes_no_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    filled(tmp_path)
    before = hashes(tmp_path)
    answer(monkeypatch, "y")
    assert restart_cli(tmp_path, capsys)[0] == 1
    code, out, _ = restart_cli(tmp_path, capsys, "--dry-run")
    assert code == 0
    assert out.rstrip().endswith("Dry run: nothing emptied")
    assert hashes(tmp_path) == before


def test_a_folder_with_nothing_to_empty_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(status_store.WORKSPACE)
    store.create(tmp_path)
    code, out, _ = restart_cli(tmp_path, capsys)
    assert code == 0
    assert out.strip() == f"Nothing to empty in {tmp_path}"


def test_after_restart_resume_starts_after_set_up_the_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    filled(tmp_path)
    (tmp_path / "output" / "manual").mkdir(parents=True, exist_ok=True)
    (tmp_path / "output" / "manual" / "Manual.md").write_text("# Manual\n")
    restart_cli(tmp_path, capsys, "--yes")
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    code = cli.main(["--workspace", str(tmp_path), "record", "resume"])
    out = capsys.readouterr().out
    assert code == 1
    assert "Next: Work Item Load" in out


def test_restart_keeps_the_filled_manual(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    filled(tmp_path)
    copy = tmp_path / "output" / "manual" / "Manual.md"
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text("# Manual\n")
    restart_cli(tmp_path, capsys, "--yes")
    assert copy.is_file()


def test_a_store_held_open_for_writing_is_refused_and_keeps_each_row(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    filled(tmp_path)
    before = counts(tmp_path)
    holder = sqlite3.connect(tmp_path / "record.db")
    holder.execute("BEGIN IMMEDIATE")
    try:
        code, _, err = restart_cli(tmp_path, capsys, "--yes")
    finally:
        holder.rollback()
        holder.close()
    assert code == 2
    assert "in use by another run" in err
    assert counts(tmp_path) == before
    assert (tmp_path / "output" / "note.txt").is_file()


# The list


def test_the_list_counts_each_record_type_and_marks_the_decisions(tmp_path: Path) -> None:
    filled(tmp_path)
    listed = restart.listing(settings.load(tmp_path))
    rows = {name: (n, decision) for name, n, decision in listed.rows}
    assert rows["commit"] == (14, False)
    assert rows["control_change"] == (1, True)
    assert "tag" in rows and "release_audit" not in rows


def test_the_list_counts_the_files_of_each_output_entry(tmp_path: Path) -> None:
    filled(tmp_path)
    listed = restart.listing(settings.load(tmp_path))
    assert listed.output == [("note.txt", None), ("records", 1), ("reports", 2)]


def test_the_list_keeps_the_person_files_and_not_sqlites(tmp_path: Path) -> None:
    filled(tmp_path)
    (tmp_path / "record.db-journal").write_text("")
    listed = restart.listing(settings.load(tmp_path))
    assert listed.kept == [
        ("cm-decisions.json", "the gate reads it into the store"),
        ("installs.csv", ""),
        ("settings.toml", ""),
        ("workspace.toml", "the kit version the workspace runs"),
    ]


def test_the_list_is_empty_with_no_row_and_no_output(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(status_store.WORKSPACE)
    store.create(tmp_path)
    assert restart.listing(settings.load(tmp_path)).empty
    (tmp_path / "output").mkdir()
    assert restart.listing(settings.load(tmp_path)).empty


def test_the_folder_output_folder_names_is_the_one_listed_and_emptied(tmp_path: Path) -> None:
    status_store.loaded(tmp_path, workspace=status_store.WORKSPACE + '[output]\nfolder = "out"\n')
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "a.txt").write_text("x")
    (tmp_path / "output").mkdir()
    (tmp_path / "output" / "b.txt").write_text("x")
    found = settings.load(tmp_path)
    assert restart.listing(found).output == [("a.txt", None)]
    restart.empty(found)
    assert list((tmp_path / "out").iterdir()) == []
    assert (tmp_path / "output" / "b.txt").is_file()


# The emptying


def test_emptying_keeps_the_tables_and_the_stores_version(tmp_path: Path) -> None:
    filled(tmp_path)
    assert restart.empty(settings.load(tmp_path)) == []
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == store.MIGRATIONS.latest
        present = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert present >= {t.name for t in types.RECORD_TYPES}
    assert counts(tmp_path) == {}


def test_emptying_removes_the_output_contents_and_keeps_the_folder(tmp_path: Path) -> None:
    filled(tmp_path)
    restart.empty(settings.load(tmp_path))
    assert (tmp_path / "output").is_dir()
    assert list((tmp_path / "output").iterdir()) == []


def test_each_kept_file_has_the_same_bytes_after_emptying(tmp_path: Path) -> None:
    filled(tmp_path)
    names = ("settings.toml", "installs.csv", "cm-decisions.json")
    before = {n: (tmp_path / n).read_bytes() for n in names}
    restart.empty(settings.load(tmp_path))
    assert {n: (tmp_path / n).read_bytes() for n in names} == before


def test_a_store_in_use_is_refused_before_any_row_goes(tmp_path: Path) -> None:
    filled(tmp_path)
    before = counts(tmp_path)
    holder = sqlite3.connect(tmp_path / "record.db")
    holder.execute("BEGIN IMMEDIATE")
    try:
        with pytest.raises(restart.Refused, match="in use"):
            restart.empty(settings.load(tmp_path))
    finally:
        holder.rollback()
        holder.close()
    assert counts(tmp_path) == before


def test_a_store_that_is_a_folder_or_no_store_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(status_store.WORKSPACE)
    (tmp_path / "record.db").mkdir()
    with pytest.raises(restart.Refused, match="is a folder"):
        restart.listing(settings.load(tmp_path))
    (tmp_path / "record.db").rmdir()
    (tmp_path / "record.db").write_text("not a store")
    assert restart_cli(tmp_path, capsys, "--yes")[0] == 2
    assert (tmp_path / "record.db").read_text() == "not a store"


def test_a_folder_with_no_settings_file_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = restart_cli(tmp_path, capsys, "--yes")
    assert code == 2
    assert "No settings file" in err


def test_an_output_entry_that_cannot_be_removed_is_named_after_the_rows_went(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    filled(tmp_path)
    stuck = tmp_path / "output" / "note.txt"
    real = Path.unlink

    def unlink(path: Path, missing_ok: bool = False) -> None:
        if path == stuck:
            raise PermissionError("held open")
        real(path, missing_ok)

    monkeypatch.setattr(Path, "unlink", unlink)
    code, out, err = restart_cli(tmp_path, capsys, "--yes")
    assert code == 1
    assert f"Could not remove {stuck}" in out + err
    assert counts(tmp_path) == {}
    monkeypatch.setattr(Path, "unlink", real)
    assert restart_cli(tmp_path, capsys, "--yes")[0] == 0
    assert not stuck.exists()


def test_after_emptying_the_text_names_the_first_step_of_the_walk(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    filled(tmp_path)
    with_rows = len(counts(tmp_path))
    _, out, _ = restart_cli(tmp_path, capsys, "--yes")
    assert f"Emptied {with_rows} record types and {tmp_path / 'output'}" in out
    assert "Page: " in out and "docs/Tasks/" not in out


def test_after_emptying_the_folder_holds_the_kept_entries_the_store_and_the_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    filled(tmp_path)
    restart_cli(tmp_path, capsys, "--yes")
    assert sorted(p.name for p in tmp_path.iterdir() if p.name != "cm.lock") == [
        "cm-decisions.json",
        "installs.csv",
        "output",
        "record.db",
        "settings.toml",
        "workspace.toml",
    ]


# The verb


def test_restart_with_no_terminal_and_no_yes_exits_2_naming_yes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    filled(tmp_path)
    monkeypatch.setattr(sys, "stdin", io.StringIO("yes\n"))
    before = hashes(tmp_path)
    code, _, err = restart_cli(tmp_path, capsys)
    assert code == 2
    assert "--yes" in err
    assert hashes(tmp_path) == before


def test_restart_json_gives_the_list_and_what_it_emptied(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    filled(tmp_path)
    code, out, _ = restart_cli(tmp_path, capsys, "--dry-run", json_out=True)
    body = json.loads(out)
    assert code == 0
    assert set(body) == {"rows", "output", "kept", "emptied", "next"}
    assert body["emptied"] is False
    code, out, _ = restart_cli(tmp_path, capsys, "--yes", json_out=True)
    body = json.loads(out)
    assert body["emptied"] is True and body["next"]["page"]


def test_the_record_restart_row_is_in_the_commands_list() -> None:
    from cmkit.record import commands

    assert any(name.startswith("record restart") for name, _ in commands.COMMANDS)


def test_each_record_no_load_brings_back_is_labeled_with_whose_it_is(tmp_path: Path) -> None:
    from cmkit.record import restart

    listed = restart.Listing(
        tmp_path,
        rows=[
            ("closed_release", 1, True),
            ("problem_declaration", 1, True),
            ("release_media", 3, True),
            ("delivery_bundle", 1, True),
            ("gate_run", 2, True),
            ("commit_flag", 1, True),
            ("release_audit", 1, True),
            ("excerpt", 1, True),
            ("design_finding", 1, True),
            ("commit", 14, False),
        ],
    )
    out = restart.text(listed)
    person = "(a person's decision; no load brings it back)"
    kit = "(the kit's own record of a run; no load brings it back)"
    counts = {r[0]: r[1] for r in listed.rows}
    for name in ("closed_release", "problem_declaration", "release_media", "delivery_bundle"):
        assert f"{name}: {counts[name]} {person}" in out
    for name in ("gate_run", "commit_flag", "release_audit", "excerpt", "design_finding"):
        assert f"{name}: {counts[name]} {kit}" in out
    assert "  commit: 14\n" in out
    assert "Copy the store first to keep these records. See Backups." in out


def test_restart_marks_each_record_type_no_load_brings_back() -> None:
    from cmkit.record import restart

    for name in (
        "closed_release",
        "problem_declaration",
        "declared_problem",
        "release_media",
        "delivery_bundle",
        "gate_run",
        "commit_flag",
        "release_audit",
        "excerpt",
        "design_finding",
    ):
        assert restart.kept_by_no_load(name), name
    assert not restart.kept_by_no_load("commit")
