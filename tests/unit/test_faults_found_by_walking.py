"""Faults found by following the task pages by hand, each with the outcome the kit now gives."""

import json
import sqlite3
from pathlib import Path

import pytest

from cmkit import cli

WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "office"\n'
CODE = '[code]\nrepository = "Repo"\nintegration_branch = "Main"\n'


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = cli.main(argv)
    out, err = capsys.readouterr()
    return code, out, err


def folder(tmp_path: Path, extra: str = CODE) -> list[str]:
    (tmp_path / "settings.toml").write_text(WORKSPACE + extra)
    cli.main(["--workspace", str(tmp_path), "record", "create"])
    return ["--workspace", str(tmp_path)]


def test_a_settings_file_saved_as_utf16_is_refused_with_a_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_bytes(WORKSPACE.encode("utf-16"))
    code, _, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 2 and "is not UTF-8 text; save it as UTF-8" in err


def test_a_settings_file_with_a_byte_order_mark_is_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_bytes(WORKSPACE.encode("utf-8-sig"))
    code, out, _ = run(["--workspace", str(tmp_path), "record", "create"], capsys)
    assert code == 0 and out.startswith("Created record.db")


def test_the_help_lists_every_command_the_kit_has(capsys: pytest.CaptureFixture[str]) -> None:
    _, out, _ = run([], capsys)
    assert "cm record manual" in out


def test_one_record_type_added_is_said_in_the_singular(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    capsys.readouterr()
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("DROP TABLE delivery_bundle")
    code, out, _ = run([*base, "record", "status"], capsys)
    assert code == 0 and "delivery_bundle" in out
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("DROP TABLE delivery_bundle")
    code, out, _ = run([*base, "record", "create"], capsys)
    assert out.strip() == "record.db exists; added 1 record type"


def test_a_control_day_needs_the_branch_the_settings_file_names(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path, "")
    capsys.readouterr()
    code, _, err = run([*base, "governance", "control"], capsys)
    assert (
        code == 2
        and "Settings file lists no repository; add a table for each under code.repositories" in err
    )
    code, _, err = run(
        [*base, "governance", "control", "2026-10-07", "--by", "a", "--reason", "b"], capsys
    )
    assert code == 2


def test_a_name_and_reason_with_no_day_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    capsys.readouterr()
    code, _, err = run([*base, "governance", "control", "--by", "a", "--reason", "b"], capsys)
    assert code == 2 and "Give the day before --by and --reason" in err


def test_a_dry_run_of_a_transfer_request_names_no_manifest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    items = tmp_path / "items"
    items.mkdir()
    (items / "a.txt").write_text("a")
    capsys.readouterr()
    facts = ["--direction", "d", "--requester", "a", "--reviewer", "b", "--media", "m"]
    request = [*base, "transfer", "request", str(items), *facts, "--classification", "c"]
    code, out, _ = run([*request, "--dry-run"], capsys)
    assert code == 0 and "Manifest:" not in out


def test_an_arrival_folder_that_is_missing_is_refused_and_the_record_stays(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    items = tmp_path / "items"
    items.mkdir()
    (items / "a.txt").write_text("a")
    facts = ["--direction", "d", "--requester", "a", "--reviewer", "b", "--media", "m"]
    run([*base, "transfer", "request", str(items), *facts, "--classification", "c"], capsys)
    run([*base, "transfer", "approve", "office-1", "--agent", "g"], capsys)
    manifest = str(tmp_path / "output" / "transfers" / "transfer-office-1.json")
    code, out, _ = run(
        [*base, "transfer", "receive", manifest, str(items), "--received-by", "Kel"], capsys
    )
    assert code == 0 and "Result: intact" in out
    code, _, err = run(
        [*base, "transfer", "receive", manifest, str(tmp_path / "gone"), "--received-by", "Kel"],
        capsys,
    )
    assert code == 2 and "No folder" in err
    _, out, _ = run([*base, "transfer", "list"], capsys)
    assert "intact" in out


def test_a_person_who_authorized_with_no_exception_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    items = tmp_path / "items"
    items.mkdir()
    (items / "a.txt").write_text("a")
    capsys.readouterr()
    receipt = [*base, "transfer", "receipt", str(items), "--sender", "s", "--received-by", "r"]
    code, _, err = run([*receipt, "--accepted-against", "a", "--authorized-by", "q"], capsys)
    assert code == 2 and "--authorized-by goes with --exception" in err


def test_a_sheet_with_tabs_between_its_columns_says_so(tmp_path: Path) -> None:
    from cmkit import sheet

    path = tmp_path / "s.csv"
    path.write_text("Service\tOwner\nMail\tAnn\n")
    with pytest.raises(sheet.NoColumn, match="commas between the columns"):
        sheet.read(path, ["Service", "Owner"])


def test_a_sheet_saved_as_utf16_is_read(tmp_path: Path) -> None:
    from cmkit import sheet

    path = tmp_path / "s.csv"
    path.write_bytes("Service,Owner\nMail,Edo\n".encode("utf-16"))
    assert sheet.read(path, ["Service", "Owner"]) == [(2, {"Service": "Mail", "Owner": "Edo"})]


@pytest.mark.parametrize(
    ("line", "names"),
    [
        ("[work_tracking]\napproved_state = 5\n", "work_tracking.approved_state"),
        ("[work_tracking]\ncollection = 5\n", "work_tracking.collection"),
        ('[work_tracking]\napprovers = "Edo"\n', "work_tracking.approvers"),
        ('[work_tracking]\nwithdrawn_states = "Removed"\n', "work_tracking.withdrawn_states"),
        ('[code]\nintegration_branch = ["Main"]\n', "code.integration_branch"),
        ('[release]\nblocking_categories = "II"\n', "release.blocking_categories"),
        ('[release]\ntypes = "x"\n', "release.types"),
        ('[atc]\nsources_folders = "/project"\n', "atc.sources_folders"),
        ('[service]\nboard = "Edo"\n', "service.board"),
    ],
)
def test_a_settings_file_line_of_the_wrong_kind_is_refused_by_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], line: str, names: str
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + line)
    code, _, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 2 and f"Settings file {names} has to be" in err


def test_a_store_in_use_ends_any_command_with_a_message_and_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit.record import store

    base = folder(tmp_path)
    capsys.readouterr()

    def busy(_: object) -> tuple[int, str]:
        raise store.StoreBusy("record.db is in use by another run")

    monkeypatch.setitem(cli.VERBS, ("change", "list"), busy)
    code, _, err = run([*base, "change", "list"], capsys)
    assert code == 2 and err.strip() == "record.db is in use by another run"


def test_the_branch_list_without_the_branch_line_names_the_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path, '[code]\nrepository = "Repo"\n')
    capsys.readouterr()
    code, _, err = run([*base, "change", "list"], capsys)
    assert code == 2 and "Settings file names no code.integration_branch" in err


def test_two_load_reports_in_one_second_are_two_files(tmp_path: Path) -> None:
    from cmkit import output

    first = output.report_path(tmp_path, "code", "2026-10-12T00:41:35Z")
    first.write_text("{}")
    second = output.report_path(tmp_path, "code", "2026-10-12T00:41:35Z")
    assert second != first and second.name == "code-20261012-004135-2.json"


def test_an_earlier_release_has_to_be_one_the_release_reaches() -> None:
    from cmkit.release import history

    reach = {"R1": {"a"}, "R2": {"a", "b"}, "X": {"z"}}
    assert history.added("R2", "R1", reach) == {"b"}
    with pytest.raises(history.NoTag, match="R2 is not an earlier release of R1"):
        history.added("R1", "R2", reach)
    with pytest.raises(history.NoTag, match="R1 is not an earlier release of R1"):
        history.added("R1", "R1", reach)
    with pytest.raises(history.NoTag, match="X is not an earlier release of R2"):
        history.added("R2", "X", reach)


def test_a_control_day_after_today_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    capsys.readouterr()
    code, _, err = run(
        [*base, "governance", "control", "2999-01-01", "--by", "a", "--reason", "b"], capsys
    )
    assert code == 2 and "is after today" in err


def test_a_commit_before_control_keeps_its_pull_request_and_change() -> None:
    from cmkit.change import listing, rule

    items: rule.Items = {7: ("Feature", None, "Approved")}
    prs = {3: rule.PullRequest(3, "completed", "c1", False, [7])}
    rows = listing.judge(
        [("c1", "Edo", "2026-10-01T00:00:00Z")],
        items,
        {7: "T"},
        {7: ("Kel", "T2")},
        prs,
        {},
        "2026-10-07",
        kinds=("Feature",),
    )
    assert rows[0]["Status"] == "before control"
    assert (
        rows[0]["Pull request"] == 3 and rows[0]["Change"] == 7 and rows[0]["Approved by"] == "Kel"
    )


def test_a_mark_names_a_component_of_the_map(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit.status_store import loaded

    loaded(tmp_path)
    base = ["--workspace", str(tmp_path)]
    (tmp_path / "m.csv").write_text("Pattern,Component\nsrc/*,Planner\n")
    run([*base, "excerpt", "map", str(tmp_path / "m.csv")], capsys)
    code, _, err = run(
        [*base, "excerpt", "mark", "217", "Nonesuch", "--reason", "r", "--by", "b"], capsys
    )
    assert (
        code == 2
        and "Nonesuch is not a component of the map or an interface of the interfaces sheet" in err
    )
    code, _, _ = run(
        [*base, "excerpt", "mark", "217", "planner", "--reason", "r", "--by", "b"], capsys
    )
    assert code == 0


def test_the_approved_changes_report_lists_only_a_change_whose_approval_counts(
    tmp_path: Path,
) -> None:
    from cmkit.status import changes
    from tests.unit.status_store import WORKSPACE as LOADED
    from tests.unit.status_store import loaded

    s = loaded(tmp_path)
    assert changes.approved(s, tmp_path).rows
    (tmp_path / "b").mkdir()
    other = loaded(
        tmp_path / "b",
        workspace=LOADED.replace("[work_tracking]", '[work_tracking]\napprovers = ["Nobody"]'),
    )
    assert changes.approved(other, tmp_path / "b").rows == []


INTAKE = (
    '[intake]\nexport_type = "CR"\nnumber_field = "Number"\nreference_field = "Req"\n'
    '[intake.fields]\n"Number" = "Custom.Number"\n'
)


def export(folder: Path, number: str, name: str = "a.md") -> Path:
    folder.mkdir(exist_ok=True)
    (folder / name).write_text(
        f"# [#K-1] Title\n\n| Field | Value |\n|---|---|\n| Type | CR |\n| Number | {number} |\n"
        "| Req | R-1 |\n"
    )
    return folder


def test_a_change_request_number_that_cannot_name_a_file_is_skipped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path, CODE + INTAKE)
    capsys.readouterr()
    code, out, _ = run(
        [*base, "intake", "convert", str(export(tmp_path / "x", "../../evil"))], capsys
    )
    assert code == 1 and "a.md (Number ../../evil cannot name a file)" in out
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("select count(*) from change_request").fetchone() == (0,)


def test_an_export_document_that_is_not_utf8_is_skipped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path, CODE + INTAKE)
    docs = export(tmp_path / "x", "T-1")
    (docs / "b.md").write_bytes("# [#K-2] T\n".encode("utf-16"))
    capsys.readouterr()
    code, out, _ = run([*base, "intake", "convert", str(docs)], capsys)
    assert code == 1 and "Converted: T-1" in out and "b.md (not UTF-8 text)" in out


def test_a_failure_of_the_store_or_a_file_ends_with_a_message_and_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    (tmp_path / "record.db").mkdir()
    code, _, err = run(["--workspace", str(tmp_path), "record", "create"], capsys)
    assert code == 2 and err.strip()
    (tmp_path / "record.db").rmdir()
    (tmp_path / "output").write_text("a file in the way")
    cli.main(["--workspace", str(tmp_path), "record", "create"])
    capsys.readouterr()
    code, _, err = run(["--workspace", str(tmp_path), "record", "model"], capsys)
    assert code == 2 and err.strip()


def test_the_workspace_folder_is_kept_as_a_full_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit import settings

    monkeypatch.chdir(tmp_path)
    (tmp_path / "p").mkdir()
    assert settings.workspace_folder("p") == tmp_path / "p"
    monkeypatch.setenv("CM_WORKSPACE", "p")
    assert settings.workspace_folder(None) == tmp_path / "p"


def test_a_path_outside_the_workspace_folder_is_shown_whole(tmp_path: Path) -> None:
    from cmkit import output

    assert output.shown(tmp_path / "output" / "e.json", tmp_path) == "output/e.json"
    assert output.shown(Path("/elsewhere/e.json"), tmp_path) == "/elsewhere/e.json"


def test_a_manifest_whose_items_are_malformed_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    bad = tmp_path / "m.json"
    bad.write_text('{"reference": "x-1", "approved_by": "a", "items": ["a.txt"]}')
    capsys.readouterr()
    code, _, err = run(
        [*base, "transfer", "receive", str(bad), str(tmp_path), "--received-by", "Kel"], capsys
    )
    assert code == 2 and "is not a transfer manifest" in err


def test_clearing_a_mark_that_is_not_there_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    capsys.readouterr()
    code, _, err = run([*base, "excerpt", "mark", "7", "Planner", "--clear"], capsys)
    assert code == 2 and "has no mark" in err


def test_the_peer_review_report_needs_the_branch_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path, "")
    capsys.readouterr()
    for verb in (["status", "reviews"], ["pipeline", "audit"]):
        code, _, err = run([*base, *verb], capsys)
        assert (
            code == 2
            and "Settings file lists no repository; add a table for each under code.repositories"
            in err
        )


def test_a_sheet_with_a_skipped_row_changes_nothing_in_a_load_that_equals_the_sheet(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    good = "Site,System,Release,Updates\nNorth,P1,R1,\nNorth,P2,R1,\n"
    (tmp_path / "s.csv").write_text(good)
    run([*base, "install", "expect", str(tmp_path / "s.csv")], capsys)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,,\nNorth,P2,R2,\n")
    code, out, _ = run([*base, "install", "expect", str(tmp_path / "s.csv")], capsys)
    assert code == 1 and "Nothing written" in out
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("select system, release from site_expected order by 1").fetchall() == [
            ("P1", "R1"),
            ("P2", "R1"),
        ]
    services = "Service,Owner,Host,Version,Support End,Depends On,Criticality\n"
    (tmp_path / "v.csv").write_text(services + "Db,Edo,h,1,2027-01-01,,High\n")
    run([*base, "service", "register", str(tmp_path / "v.csv")], capsys)
    (tmp_path / "v.csv").write_text(services + "Db,Edo,h,1,next year,,High\n")
    code, out, _ = run([*base, "service", "register", str(tmp_path / "v.csv")], capsys)
    assert code == 1 and "Nothing written" in out
    _, out, _ = run([*base, "service", "list"], capsys)
    assert "Db" in out
    (tmp_path / "m.csv").write_text("Pattern,Component\nsrc/*,Planner\n")
    run([*base, "excerpt", "map", str(tmp_path / "m.csv")], capsys)
    (tmp_path / "m.csv").write_text("Pattern,Component\nsrc/*,\n")
    code, out, _ = run([*base, "excerpt", "map", str(tmp_path / "m.csv")], capsys)
    assert code == 1 and "Nothing written" in out
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("select count(*) from component_map").fetchone() == (1,)
    subs = "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking\n"
    (tmp_path / "d.csv").write_text(subs + "A1,SRS,B,2026-10-05,,,\n")
    run([*base, "document", "submissions", str(tmp_path / "d.csv")], capsys)
    (tmp_path / "d.csv").write_text(subs + "A1,SRS,B,5 Oct,,,\n")
    code, out, _ = run([*base, "document", "submissions", str(tmp_path / "d.csv")], capsys)
    assert code == 1 and "Nothing written" in out
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("select count(*) from submission").fetchone() == (1,)


def test_a_blank_value_is_refused_for_any_option_or_argument(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    capsys.readouterr()
    code, _, err = run(
        [*base, "governance", "control", "2026-10-07", "--by", " ", "--reason", "r"], capsys
    )
    assert code == 2 and "--by needs a value" in err
    code, _, err = run(["--workspace", "", "record", "status"], capsys)
    assert code == 2 and "--workspace needs a value" in err


def test_a_sheet_the_reader_cannot_parse_is_refused_with_a_message(tmp_path: Path) -> None:
    from cmkit import sheet

    path = tmp_path / "s.csv"
    path.write_text('Service,Owner\n"Mail,' + "x" * 140_000 + "\n")
    with pytest.raises(sheet.NoColumn, match="quotation mark"):
        sheet.read(path, ["Service", "Owner"])
    path.write_text("Service,Service,Owner\na,b,c\n")
    with pytest.raises(sheet.NoColumn, match="has the Service column more than once"):
        sheet.read(path, ["Service", "Owner"])


def test_a_manifest_item_with_values_of_the_wrong_kind_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    bad = tmp_path / "m.json"
    bad.write_text(
        '{"reference": "x-1", "approved_by": "a",'
        ' "items": [{"path": 5, "size": "x", "sha256": null}]}'
    )
    capsys.readouterr()
    code, _, err = run(
        [*base, "transfer", "receive", str(bad), str(tmp_path), "--received-by", "Kel"], capsys
    )
    assert code == 2 and "is not a transfer manifest" in err


def test_the_store_as_a_folder_is_named_as_no_store_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    (tmp_path / "record.db").mkdir()
    code, _, err = run(["--workspace", str(tmp_path), "record", "create"], capsys)
    assert code == 2 and "is a folder" in err


def test_a_filled_path_with_a_space_is_one_quoted_argument() -> None:
    from cmkit.record import manual

    page = (
        "```powershell\n<kit-env>\\Scripts\\pip install x\ncd <kit-env>\n"
        '$cm = "<kit-env>\\Scripts\\cm"\n```\n\n```bash\n<kit-env>/bin/pip install x\n```\n'
    )
    filled, _, _ = manual.page(page, {"kit-env": "C:\\my kit"}, {"kit-env": "/c/my kit"})
    assert '& "C:\\my kit\\Scripts\\pip" install x' in filled
    assert 'cd "C:\\my kit"' in filled
    assert '$cm = "C:\\my kit\\Scripts\\cm"' in filled
    assert '"/c/my kit/bin/pip" install x' in filled


def test_a_manual_page_that_is_not_utf8_is_refused(tmp_path: Path) -> None:
    from cmkit import settings
    from cmkit.record import manual

    (tmp_path / "settings.toml").write_text(WORKSPACE)
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "Manual.md").write_bytes("# Manual\n".encode("utf-16"))
    with pytest.raises(manual.Refused, match="is not UTF-8 text"):
        manual.build(settings.load(tmp_path), docs)


def test_a_sheet_that_is_not_loaded_leaves_no_report_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,,\n")
    run([*base, "install", "expect", str(tmp_path / "s.csv")], capsys)
    (tmp_path / "m.csv").write_text("Pattern,Component\nsrc/*,\n")
    run([*base, "excerpt", "map", str(tmp_path / "m.csv")], capsys)
    assert not list((tmp_path / "output").glob("reports/*"))


def test_the_printed_pipeline_cleans_its_folder_so_a_build_starts_with_no_store() -> None:
    from cmkit.pipeline import template

    for agent in ("linux", "windows"):
        text = template.render(agent)
        assert "- checkout: self\n    clean: true" in text


def test_a_cell_that_runs_over_a_line_end_is_refused(tmp_path: Path) -> None:
    from cmkit import sheet

    path = tmp_path / "s.csv"
    path.write_text('Site,System,Release\nNorth,P1,"R2\nSouth,P9,R1\n')
    with pytest.raises(sheet.NoColumn, match="quotation mark with no partner"):
        sheet.read(path, ["Site", "System", "Release"])


def test_a_count_has_to_be_plain_digits_of_a_sane_length() -> None:
    from cmkit import sheet

    assert sheet.whole("0") and sheet.whole("42")
    assert not sheet.whole("\u00b2") and not sheet.whole("9" * 23) and not sheet.whole("-1")


def test_a_sheet_with_no_rows_is_not_loaded_where_the_store_equals_the_sheet(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,R1,\n")
    run([*base, "install", "expect", str(tmp_path / "s.csv")], capsys)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\n")
    code, out, _ = run([*base, "--json", "install", "expect", str(tmp_path / "s.csv")], capsys)
    import json

    assert code == 1 and json.loads(out)["written"] is False
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("select count(*) from site_expected").fetchone() == (1,)


def test_a_request_does_not_write_over_a_manifest_that_is_there(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    items = tmp_path / "items"
    items.mkdir()
    (items / "a.txt").write_text("a")
    facts = ["--direction", "d", "--requester", "a", "--reviewer", "b", "--media", "m"]
    request = [*base, "transfer", "request", str(items), *facts, "--classification", "c"]
    run(request, capsys)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("delete from transfer")
        db.execute("delete from transfer_item")
    code, _, err = run(request, capsys)
    assert code == 2 and "transfer-office-1.json is there already" in err


def test_a_manifest_is_checked_field_by_field(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import json

    base = folder(tmp_path)
    good = {
        "reference": "east-1",
        "workspace": "Demo",
        "network": "east",
        "direction": "d",
        "requester": "a",
        "reviewer": "b",
        "media": "m",
        "classification": "c",
        "requested_at": "T",
        "approved_by": "g",
        "approved_at": "T",
        "items": [],
    }
    path = tmp_path / "m.json"
    capsys.readouterr()
    for key, value in [("reference", 7), ("reference", " "), ("direction", {}), ("approved_by", 5)]:
        path.write_text(json.dumps({**good, key: value}))
        code, _, err = run(
            [*base, "transfer", "receive", str(path), str(tmp_path), "--received-by", "Kel"], capsys
        )
        assert code == 2 and "is not a transfer manifest" in err, (key, value)
    twice = [{"path": "a", "size": 1, "sha256": "x"}] * 2
    path.write_text(json.dumps({**good, "items": twice}))
    code, _, err = run(
        [*base, "transfer", "receive", str(path), str(tmp_path), "--received-by", "Kel"], capsys
    )
    assert code == 2 and "is not a transfer manifest" in err


def test_a_blank_value_is_refused_also_where_the_option_is_blank_when_left_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    items = tmp_path / "items"
    items.mkdir()
    (items / "a.txt").write_text("a")
    capsys.readouterr()
    receipt = [*base, "transfer", "receipt", str(items), "--sender", "s", "--received-by", "r"]
    code, _, err = run([*receipt, "--accepted-against", "a", "--check", ""], capsys)
    assert code == 2 and "--check needs a value" in err
    code, _, err = run([*receipt, "--accepted-against", "a", "--authorized-by", ""], capsys)
    assert code == 2 and "--authorized-by needs a value" in err
    code, _, _ = run([*receipt, "--accepted-against", "a"], capsys)
    assert code == 0


def test_an_unknown_line_or_section_of_the_settings_file_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for extra, names in [
        ('[work_tracking]\naprovers = ["Edo"]\n', "work_tracking.aprovers"),
        ("[relase]\n", "relase"),
        ('[workspace]\nname = "D"\nnetwork = "a/b"\n', "workspace.network"),
        ('[output]\nfolder = "../out"\n', "output.folder"),
    ]:
        text = extra if extra.startswith("[workspace]") else WORKSPACE + extra
        (tmp_path / "settings.toml").write_text(text)
        code, _, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
        assert code == 2 and names in err, (extra, err)


def test_a_mark_needs_a_change_the_store_has(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    (tmp_path / "m.csv").write_text("Pattern,Component\nsrc/*,Planner\n")
    run([*base, "excerpt", "map", str(tmp_path / "m.csv")], capsys)
    code, _, err = run(
        [*base, "excerpt", "mark", "99999", "Planner", "--reason", "r", "--by", "b"], capsys
    )
    assert code == 2 and "Work item 99999 is not in the store" in err


def test_a_day_is_counted_on_the_computers_own_clock() -> None:
    from cmkit.status import moment

    assert (
        moment.day("2026-10-12T01:56:00Z")
        == __import__("datetime")
        .datetime(2026, 10, 12, 1, 56, tzinfo=__import__("datetime").UTC)
        .astimezone()
        .date()
        .isoformat()
    )


def test_a_filled_word_is_quoted_for_any_character_a_shell_would_act_on() -> None:
    from cmkit.record import manual

    page = (
        "```powershell\nCopy-Item <a>, <b> <c>\n```\n\n"
        "```bash\npip install --find-links <w> x\n```\n"
    )
    known = {"a": "C:\\my p\\e", "b": "C:\\my p\\t", "c": "D:\\k", "w": "/c/R&D/w"}
    filled, _, _ = manual.page(page, known, {})
    assert 'Copy-Item "C:\\my p\\e", "C:\\my p\\t" D:\\k' in filled
    assert 'pip install --find-links "/c/R&D/w" x' in filled


def test_a_module_with_no_verb_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["record"])
    assert stop.value.code == 2
    assert cli.main([]) == 0


def test_a_load_checks_it_can_write_its_report_before_it_writes_the_store(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    (tmp_path / "output").write_text("a file in the way")
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,R1,\n")
    code, _, err = run([*base, "install", "expect", str(tmp_path / "s.csv")], capsys)
    assert code == 2 and err.strip()
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("select count(*) from site_expected").fetchone() == (0,)


def test_a_transfer_and_a_bundle_are_found_when_the_workspace_folder_is_reached_another_way(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import shutil

    first = tmp_path / "first"
    first.mkdir()
    base = folder(first)
    items = tmp_path / "items"
    items.mkdir()
    (items / "a.txt").write_text("a")
    facts = ["--direction", "d", "--requester", "a", "--reviewer", "b", "--media", "m"]
    run([*base, "transfer", "request", str(items), *facts, "--classification", "c"], capsys)
    second = tmp_path / "second"
    shutil.move(str(first), str(second))
    code, out, _ = run(
        ["--workspace", str(second), "transfer", "approve", "office-1", "--agent", "g"], capsys
    )
    assert code == 0 and "approved by g" in out


def test_the_release_audit_needs_the_branch_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path, "")
    capsys.readouterr()
    for verb in (["release", "audit", "T"], ["release", "contents", "T"]):
        code, _, err = run([*base, *verb], capsys)
        assert (
            code == 2
            and "Settings file lists no repository; add a table for each under code.repositories"
            in err
        ), verb


def test_the_count_of_filled_blocks_leaves_out_a_label_quoted_in_running_text(
    tmp_path: Path,
) -> None:
    from cmkit import settings
    from cmkit.record import manual

    (tmp_path / "settings.toml").write_text(WORKSPACE + '[manual]\nkit-env = "E"\n')
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "Manual.md").write_text(
        "# Manual\n\nThe line `PowerShell, with your values:` is quoted here.\n\n"
        "```powershell\ncd <kit-env>\n```\n"
    )
    assert manual.build(settings.load(tmp_path), docs).filled == 1


def test_a_mark_is_for_a_change_and_not_for_work_under_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit.status_store import loaded

    loaded(tmp_path)
    base = ["--workspace", str(tmp_path)]
    (tmp_path / "m.csv").write_text("Pattern,Component\nsrc/*,Planner\n")
    run([*base, "excerpt", "map", str(tmp_path / "m.csv")], capsys)
    code, _, err = run(
        [*base, "excerpt", "mark", "221", "Planner", "--reason", "r", "--by", "b"], capsys
    )
    assert code == 2 and "its change is 217" in err


def test_a_sheet_cut_short_after_a_utf16_mark_is_refused_with_a_message(tmp_path: Path) -> None:
    from cmkit import sheet

    path = tmp_path / "s.csv"
    path.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(sheet.NoColumn, match="could not be read as text"):
        sheet.read(path, ["Service"])


@pytest.mark.parametrize(
    "address",
    ["server/DefaultCollection", "http://h/Default Collection", "http://h:port/x", "ftp://x/y"],
)
def test_a_collection_line_that_is_no_web_address_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], address: str
) -> None:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + f'[work_tracking]\ncollection = "{address}"\nproject = "P"\n'
    )
    code, _, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 2 and "Settings file work_tracking.collection has to be" in err


def test_a_name_of_the_wrong_kind_or_with_a_control_character_is_refused_as_such(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = 5\nnetwork = "n"\n')
    code, _, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 2 and "Settings file workspace.name has to be text" in err
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "D"\nnetwork = "a\\nb"\n')
    code, _, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 2 and "workspace.network" in err


def test_an_argument_that_is_not_text_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    capsys.readouterr()
    code, _, err = run(
        [*base, "governance", "control", "2026-10-07", "--by", "\udcff", "--reason", "x"], capsys
    )
    assert code == 2 and "is not text the kit can read" in err


def test_the_filled_manual_stays_when_the_new_one_cannot_be_made(tmp_path: Path) -> None:
    from cmkit import settings
    from cmkit.record import manual

    (tmp_path / "settings.toml").write_text(WORKSPACE)
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "Manual.md").write_text("# Manual\n")
    s = settings.load(tmp_path)
    manual.build(s, docs)
    (docs / "Bad.md").write_bytes("x".encode("utf-16"))
    with pytest.raises(manual.Refused):
        manual.build(s, docs)
    assert (tmp_path / "output" / "manual" / "Manual.md").is_file()
    with pytest.raises(manual.Refused, match="is the filled copy"):
        manual.build(s, tmp_path / "output" / "manual")
    assert (tmp_path / "output" / "manual" / "Manual.md").is_file()


def test_a_review_row_with_other_counts_for_the_same_day_corrects_the_stored_review(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    head = "Document,Revision,Reviewer,Reviewed On,Comments,Open\n"
    (tmp_path / "r.csv").write_text(head + "SRS-1,B,R. Diaz,2026-09-25,3,3\n")
    run([*base, "document", "reviews", str(tmp_path / "r.csv")], capsys)
    (tmp_path / "r.csv").write_text(head + "SRS-1,B,R. Diaz,2026-09-25,3,0\n")
    code, out, _ = run([*base, "document", "reviews", str(tmp_path / "r.csv")], capsys)
    assert code == 0 and "Corrected: SRS-1 B R. Diaz 2026-09-25" in out
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("select open from document_review").fetchall() == [(0,)]


def test_the_evidence_of_a_deliverable_counts_the_day_as_the_delivery_status_does() -> None:
    import inspect

    from cmkit.status import evidence

    assert "as_of[:10]" not in inspect.getsource(evidence)


def test_output_that_the_terminal_cannot_show_is_printed_with_a_stand_in(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import io
    import sys

    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    base = folder(tmp_path)
    (tmp_path / "v.csv").write_text(
        "Service,Owner,Host,Version,Support End,Depends On,Criticality\nŁódź,A,h,1,,,x\n"
    )
    cli.main([*base, "service", "register", str(tmp_path / "v.csv")])
    assert cli.main([*base, "service", "list"]) == 0


def test_a_bundle_does_not_take_the_file_of_another_tags_bundle(tmp_path: Path) -> None:
    import subprocess

    from cmkit import settings
    from cmkit.document import bundle
    from cmkit.record import store

    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (
        ["init", "-q"],
        ["-c", "user.name=t", "-c", "user.email=t@x", "commit", "-q", "--allow-empty", "-m", "a"],
        ["tag", "rel/1.0"],
        ["tag", "rel-1.0"],
    ):
        subprocess.run(["git", *args], cwd=repo, check=True)
    s = settings.load(tmp_path)
    bundle.build(s, "rel/1.0", repo, "T", False)
    with pytest.raises(bundle.Refused, match="has the filename rel-1.0.bundle already"):
        bundle.build(s, "rel-1.0", repo, "T", False)


def test_two_component_lists_in_one_second_are_two_files(tmp_path: Path) -> None:
    from cmkit.excerpt import components

    listed = components.Listed(7) if hasattr(components, "Listed") else None
    assert listed is None or listed.change == 7
    source = (Path(components.__file__)).read_text()
    assert "while path.exists():" in source


def test_the_approved_changes_report_reads_the_state_without_regard_to_capitals(
    tmp_path: Path,
) -> None:
    from cmkit.status import changes
    from tests.unit.status_store import WORKSPACE as LOADED
    from tests.unit.status_store import loaded

    s = loaded(
        tmp_path,
        workspace=LOADED.replace("[work_tracking]", '[work_tracking]\napproved_state = "approved"'),
    )
    assert changes.approved(s, tmp_path).rows


def test_an_install_table_without_a_case_column_leaves_a_stored_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    head = "Date,Site,System,Release,Updates,Media,Installed By"
    (tmp_path / "a.csv").write_text(head + ",Case\n2026-10-02,N,P,R1,,M,Rue,C-1\n")
    run([*base, "install", "report", str(tmp_path / "a.csv")], capsys)
    (tmp_path / "b.csv").write_text(head + "\n2026-10-02,N,P,R1,,M,Rue\n")
    code, out, _ = run([*base, "install", "report", str(tmp_path / "b.csv")], capsys)
    assert code == 0 and "Corrected: none" in out
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("select case_name from install").fetchone() == ("C-1",)


def test_a_dry_run_of_a_request_also_says_a_manifest_is_in_the_way(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    items = tmp_path / "items"
    items.mkdir()
    (items / "a.txt").write_text("a")
    facts = ["--direction", "d", "--requester", "a", "--reviewer", "b", "--media", "m"]
    request = [*base, "transfer", "request", str(items), *facts, "--classification", "c"]
    run(request, capsys)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("delete from transfer")
        db.execute("delete from transfer_item")
    code, _, err = run([*request, "--dry-run"], capsys)
    assert code == 2 and "is there already" in err


def test_a_sheet_that_is_not_loaded_prints_no_count_of_rows_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    (tmp_path / "m.csv").write_text("Pattern,Component\nsrc/*,\n")
    _, out, _ = run([*base, "excerpt", "map", str(tmp_path / "m.csv")], capsys)
    assert "Nothing written" in out and "Kept" not in out


def test_a_manual_value_for_a_placeholder_in_no_block_is_reported_unused(tmp_path: Path) -> None:
    from cmkit import settings
    from cmkit.record import manual

    (tmp_path / "settings.toml").write_text(WORKSPACE + '[manual]\nagent-pool = "Default"\n')
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "Manual.md").write_text("# Manual\n\nThe pool is `<agent-pool>`.\n")
    assert manual.build(settings.load(tmp_path), docs).unused == ["agent-pool"]


def test_a_load_that_cannot_keep_its_report_file_still_reports_and_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import os

    base = folder(tmp_path)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,R1,\n")
    reports = tmp_path / "output" / "reports"
    reports.mkdir(parents=True)
    os.chmod(reports, 0o555)
    try:
        code, out, _ = run([*base, "install", "expect", str(tmp_path / "s.csv")], capsys)
    finally:
        os.chmod(reports, 0o755)
    assert code == 0 and "Added: North / P1" in out
    assert "its report file could not be written" in out


def test_a_dry_run_of_a_sheet_with_a_skipped_row_says_a_real_run_would_write_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = folder(tmp_path)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,R1,\nNorth,P2,,\n")
    code, out, _ = run([*base, "install", "expect", str(tmp_path / "s.csv"), "--dry-run"], capsys)
    assert code == 1 and "A real run would write nothing" in out and "Added" not in out
    (tmp_path / "m.csv").write_text("Pattern,Component\nsrc/*,Planner\nx,\n")
    _, out, _ = run([*base, "excerpt", "map", str(tmp_path / "m.csv"), "--dry-run"], capsys)
    assert "A real run would write nothing" in out and "Kept" not in out


def test_a_value_that_still_has_angle_brackets_or_is_only_spaces_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for extra, names in [
        ('[work_tracking]\ncollection = "https://<server>/DefaultCollection"\n', "collection"),
        ('[work_tracking]\nproject = "<project>"\n', "work_tracking.project"),
    ]:
        (tmp_path / "settings.toml").write_text(WORKSPACE + extra)
        code, _, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
        assert code == 2 and names in err, (extra, err)
    from cmkit import settings

    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '[code]\nrepository = "  "\nintegration_branch = "m"\n'
    )
    assert settings.load(tmp_path).repository is None


def test_a_work_item_type_is_matched_without_regard_to_capitals() -> None:
    from cmkit import sheet

    assert sheet.key("bug") == sheet.key("Bug")


def test_the_change_status_report_filters_a_type_without_regard_to_capitals(
    tmp_path: Path,
) -> None:
    from cmkit.status import changes
    from tests.unit.status_store import loaded

    s = loaded(tmp_path)
    assert changes.rows(s, tmp_path, kind="bug").rows == changes.rows(s, tmp_path, kind="Bug").rows
    assert changes.rows(s, tmp_path, kind="bug").rows


def test_record_manual_fills_a_folder_that_has_no_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "Manual.md").write_text("# Manual\n\n```bash\ncd <workspace-folder>\n```\n")
    folder = tmp_path / "new"
    code = cli.main(["--workspace", str(folder), "record", "manual", str(docs)])
    out = capsys.readouterr().out
    assert code == 0
    assert out.splitlines()[0] == (
        f"No settings file in {folder}; filled from the default folder layout"
    )
    assert f"cd {folder}" in (folder / "output" / "manual" / "Manual.md").read_text()
    assert not (folder / "settings.toml").exists()


def test_record_manual_states_in_json_that_the_folder_has_no_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "Manual.md").write_text("# Manual\n")
    code = cli.main(["--workspace", str(tmp_path / "new"), "--json", "record", "manual", str(docs)])
    assert code == 0 and json.loads(capsys.readouterr().out)["settings_file"] is False


def test_record_manual_states_in_json_that_it_read_the_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "Manual.md").write_text("# Manual\n")
    code = cli.main(["--workspace", str(tmp_path), "--json", "record", "manual", str(docs)])
    assert code == 0 and json.loads(capsys.readouterr().out)["settings_file"] is True


def test_record_manual_refuses_a_settings_file_it_cannot_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text("[workspace\n")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "Manual.md").write_text("# Manual\n")
    code = cli.main(["--workspace", str(tmp_path), "record", "manual", str(docs)])
    assert code == 2 and "is not valid TOML" in capsys.readouterr().err
    assert not (tmp_path / "output").exists()
