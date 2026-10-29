import sqlite3
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.document import cdrls, submissions
from cmkit.record import store, types
from cmkit.status import evidence


def key_of(db: sqlite3.Connection, table: str) -> tuple[str, ...]:
    found = sorted((r[5], r[1]) for r in db.execute(f'PRAGMA table_info("{table}")') if r[5])
    return tuple(name for _, name in found)


def test_rekey_makes_a_table_again_where_its_key_differs_and_leaves_one_that_matches(
    tmp_path: Path,
) -> None:
    store.create(tmp_path)
    with sqlite3.connect(tmp_path / store.STORE_FILE) as db:
        db.execute("DROP TABLE contract_deliverable")
        db.execute(
            "CREATE TABLE contract_deliverable (cdrl_key TEXT, cdrl TEXT, PRIMARY KEY (cdrl))"
        )
        db.execute("INSERT INTO contract_deliverable VALUES ('a001', 'A001')")
    wanted = types.by_name("contract_deliverable").key
    with store.connect(tmp_path) as db:
        assert store.rekey(db, "contract_deliverable") is True
        assert key_of(db, "contract_deliverable") == wanted
        assert db.execute("SELECT COUNT(*) FROM contract_deliverable").fetchone()[0] == 0
        db.execute("INSERT INTO contract_deliverable (cdrl_key) VALUES ('a001')")
        assert store.rekey(db, "contract_deliverable") is False
        assert db.execute("SELECT COUNT(*) FROM contract_deliverable").fetchone()[0] == 1


WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n'
NEW_COLUMNS = "CDRL,Title,DID,Contract,Delivery Order,Direction,CLIN,Charge Code,DID Revision\n"
TWO = (
    NEW_COLUMNS + "A001,Meeting Minutes,DI-ADMN-81505,FAKE-1,0001,Owed,0002,F.1,\n"
    "A001,Meeting Minutes,DI-ADMN-81505,FAKE-2,0007,Owed,0002,F.2,\n"
    "A002,Development Plan,DI-IPSC-81427Z,FAKE-2,0007,Owed,0003,F.2,Z\n"
)


@pytest.fixture
def workspace(tmp_path: Path) -> settings_module.Settings:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    return settings_module.load(tmp_path)


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    return path


def test_the_cdrl_list_keys_a_cdrl_by_contract_order_and_number_and_keeps_the_new_columns(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    report = cdrls.load(workspace, write(tmp_path, "c.csv", TWO), tmp_path, False)
    assert (report.kept, report.skipped, report.written) == (3, [], True)
    with store.connect(tmp_path) as db:
        found = db.execute(
            "SELECT contract_key, delivery_order_key, cdrl_key, contract, clin, charge_code,"
            " did_revision FROM contract_deliverable ORDER BY 1, 3"
        ).fetchall()
    assert found == [
        ("fake-1", "0001", "a001", "FAKE-1", "0002", "F.1", ""),
        ("fake-2", "0007", "a001", "FAKE-2", "0002", "F.2", ""),
        ("fake-2", "0007", "a002", "FAKE-2", "0003", "F.2", "Z"),
    ]
    again = TWO + "a001,Again,,fake-2,0007,,,,\n" + "A001,Other order,,FAKE-2,0008,,,,\n"
    report = cdrls.load(workspace, write(tmp_path, "c.csv", again), tmp_path, False)
    assert report.skipped == [(5, "fake-2 0007 a001 is on line 3 already")]
    old = "CDRL,Title\nA001,Meeting Minutes\nB001,Other\n"
    report = cdrls.load(workspace, write(tmp_path, "c.csv", old), tmp_path, False)
    assert (report.kept, report.skipped) == (2, [])
    with store.connect(tmp_path) as db:
        blank = db.execute(
            "SELECT contract, delivery_order, clin, charge_code, did_revision"
            " FROM contract_deliverable"
        ).fetchall()
    assert set(blank) == {("", "", "", "", "")}
    report = cdrls.load(workspace, write(tmp_path, "c.csv", old + "a001,Again\n"), tmp_path, False)
    assert report.skipped == [(4, "a001 is on line 2 already")]


def test_a_cdrl_table_keyed_by_number_is_made_again_with_the_three_part_key_and_a_dry_run_leaves_it(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    with sqlite3.connect(tmp_path / store.STORE_FILE) as db:
        db.execute("DROP TABLE contract_deliverable")
        db.execute(
            "CREATE TABLE contract_deliverable (cdrl_key TEXT, cdrl TEXT, title TEXT, did TEXT,"
            " contract TEXT, delivery_order TEXT, direction TEXT, loaded_at TEXT,"
            " PRIMARY KEY (cdrl_key))"
        )
        db.execute("INSERT INTO contract_deliverable VALUES ('a001','A001','','','','','','t')")
    store.create(tmp_path)
    report = cdrls.load(workspace, write(tmp_path, "c.csv", TWO), tmp_path, True)
    assert (report.kept, report.skipped, report.written) == (3, [], False)
    with store.connect(tmp_path) as db:
        assert key_of(db, "contract_deliverable") == ("cdrl_key",)
        assert db.execute("SELECT cdrl FROM contract_deliverable").fetchall() == [("A001",)]
    report = cdrls.load(workspace, write(tmp_path, "c.csv", TWO), tmp_path, False)
    assert (report.kept, report.skipped, report.written) == (3, [], True)
    with store.connect(tmp_path) as db:
        assert key_of(db, "contract_deliverable") == types.by_name("contract_deliverable").key
        assert db.execute("SELECT COUNT(*) FROM contract_deliverable").fetchone()[0] == 3


def test_a_row_matches_one_cdrl_none_or_several_by_the_contract_and_order_it_gives() -> None:
    listed = {
        "a001": [("FAKE-1", "0001"), ("FAKE-2", "0007"), ("FAKE-2", "0008")],
        "a002": [("FAKE-2", "0007")],
    }

    def row(deliverable: str, contract: str = "", order: str = "") -> dict[str, str]:
        return {"Deliverable": deliverable, "Contract": contract, "Delivery Order": order}

    assert submissions.matched(row("A002"), listed) == ("FAKE-2", "0007", None)
    assert submissions.matched(row(" a001 ", "fake-1"), listed) == ("FAKE-1", "0001", None)
    assert submissions.matched(row("A001", "FAKE-2", "0008"), listed) == ("FAKE-2", "0008", None)
    assert submissions.matched(row("A002", "FAKE-1"), listed) == (
        "FAKE-1",
        "",
        "A002 of FAKE-1 is not on the CDRL list",
    )
    assert submissions.matched(row("A0O2"), listed)[2] == "A0O2 is not on the CDRL list"
    assert submissions.matched(row("A001", "FAKE-2"), listed)[2] == (
        "A001 is on the CDRL list under FAKE-2 0007 and FAKE-2 0008;"
        " give its Contract and Delivery Order"
    )
    assert submissions.matched(row("A001"), listed)[2] == (
        "A001 is on the CDRL list under FAKE-1 0001, FAKE-2 0007, and FAKE-2 0008;"
        " give its Contract and Delivery Order"
    )
    assert submissions.matched({"Deliverable": "A009"}, None) == ("", "", None)
    assert submissions.matched(row("A009", " FAKE-3 ", "1"), None) == ("FAKE-3", "1", None)


SUBMITTED = "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking,Contract,Delivery Order\n"


def test_the_submissions_load_keeps_the_contract_and_keys_a_submission_by_it(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    with sqlite3.connect(tmp_path / store.STORE_FILE) as db:
        db.execute("DROP TABLE submission")
        db.execute(
            "CREATE TABLE submission (deliverable_key TEXT, deliverable TEXT, document_key TEXT,"
            " document TEXT, revision TEXT, due TEXT, submitted TEXT, letter TEXT, tracking TEXT,"
            " loaded_at TEXT, decision TEXT, decided TEXT, PRIMARY KEY (deliverable_key, due))"
        )
    store.create(tmp_path)
    cdrls.load(workspace, write(tmp_path, "c.csv", TWO), tmp_path, False)
    sheet = (
        SUBMITTED + "A001,MIN-1,A,2026-10-05,,,,fake-1,\n"
        "A001,MIN-2,A,2026-10-05,,,,FAKE-2,\n"
        "A002,SDP-1,Z,2026-10-05,,,,,\n"
    )
    report = submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    assert (report.kept, report.skipped) == (3, [])
    with store.connect(tmp_path) as db:
        assert key_of(db, "submission") == types.by_name("submission").key
        found = db.execute(
            "SELECT contract_key, contract, delivery_order_key, delivery_order, deliverable"
            " FROM submission ORDER BY 1, 5"
        ).fetchall()
    assert found == [
        ("fake-1", "FAKE-1", "0001", "0001", "A001"),
        ("fake-2", "FAKE-2", "0007", "0007", "A001"),
        ("fake-2", "FAKE-2", "0007", "0007", "A002"),
    ]
    sheet += "A001,MIN-3,A,2026-11-05,,,,,\n" + "a001,MIN-2,A,2026-10-05,,,,Fake-2,0007\n"
    report = submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    assert report.skipped == [
        (
            5,
            "A001 is on the CDRL list under FAKE-1 0001 and FAKE-2 0007;"
            " give its Contract and Delivery Order",
        ),
        (6, "A001 of FAKE-2 0007 due 2026-10-05 is on line 3 already"),
    ]
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM submission").fetchone()[0] == 3


def test_a_report_takes_the_option_then_the_settings_files_contract_then_all() -> None:
    assert submissions.chosen("FAKE-1", "all") is None
    assert submissions.chosen("FAKE-1", "ALL") is None
    assert submissions.chosen("FAKE-1", " FAKE-2 ") == "FAKE-2"
    assert submissions.chosen("FAKE-1", None) == "FAKE-1"
    assert submissions.chosen("", None) is None


def as_of(folder: Path, day: str) -> None:
    with store.connect(folder) as db:
        db.execute(f"UPDATE load_run SET finished = '{day}T08:00:00Z' WHERE loader = 'submissions'")


def test_deliveries_list_one_contract_or_all_and_flag_by_contract_order_and_number(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    cdrls.load(workspace, write(tmp_path, "c.csv", TWO), tmp_path, False)
    sheet = (
        SUBMITTED.rstrip("\n") + ",Decision,Decided\n"
        "A001,MIN-1,A,2026-09-05,2026-09-04,,,FAKE-1,,disapproved,2026-09-10\n"
        "A001,MIN-2,A,2026-10-05,2026-10-04,,,FAKE-2,,,\n"
    )
    submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    as_of(tmp_path, "2026-10-11")
    assert submissions.COLUMNS[:4] == ["Deliverable", "Contract", "Delivery Order", "Document"]
    every = submissions.deliveries(tmp_path, None).rows
    assert [(r["Contract"], r["Delivery Order"], r["Document"]) for r in every] == [
        ("FAKE-1", "0001", "MIN-1"),
        ("FAKE-2", "0007", "MIN-2"),
    ]
    assert list(every[0]) == submissions.COLUMNS
    assert submissions.flagged(every)
    one = submissions.deliveries(tmp_path, "fake-2").rows
    assert [r["Document"] for r in one] == ["MIN-2"]
    assert not submissions.flagged(one)


def test_the_evidence_picks_the_contract_names_an_ambiguous_number_and_gives_the_cdrl_row(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = (
        SUBMITTED + "A001,MIN-1,A,2026-09-05,2026-09-04,L-1,,FAKE-1,0001\n"
        "A001,MIN-2,A,2026-10-05,2026-10-04,L-2,,FAKE-2,0007\n"
        "A002,SDP-1,Z,2026-10-05,2026-10-04,L-3,,FAKE-2,0007\n"
    )
    submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    found = evidence.rows(tmp_path, "A002")
    assert found.rows[-1] == {"Item": "CDRL", "State": "not checked", "Detail": ""}
    cdrls.load(workspace, write(tmp_path, "c.csv", TWO), tmp_path, False)
    with pytest.raises(evidence.Ambiguous) as caught:
        evidence.rows(tmp_path, "a001")
    assert str(caught.value) == (
        "Deliverable a001 is on FAKE-1 0001 and FAKE-2 0007; give --contract"
    )
    found = evidence.rows(tmp_path, "A001", "fake-2")
    assert (found.contract, found.delivery_order) == ("FAKE-2", "0007")
    assert found.rows[0]["Detail"].startswith("due 2026-10-05, submitted 2026-10-04, letter L-2")
    assert found.rows[-1] == {
        "Item": "CDRL",
        "State": "listed",
        "Detail": "FAKE-2 0007 A001 Meeting Minutes, DID DI-ADMN-81505, CLIN 0002,"
        " charge code F.2, Owed",
    }
    assert evidence.rows(tmp_path, "A002").rows[-1]["Detail"] == (
        "FAKE-2 0007 A002 Development Plan, DID DI-IPSC-81427Z revision Z, CLIN 0003,"
        " charge code F.2, Owed"
    )
    with pytest.raises(evidence.NoDeliverable):
        evidence.rows(tmp_path, "A002", "FAKE-1")
    cdrls.load(workspace, write(tmp_path, "c.csv", TWO.replace("A002,", "A003,")), tmp_path, False)
    unlisted = evidence.rows(tmp_path, "A002").rows[-1]
    assert unlisted == {"Item": "CDRL", "State": "not listed", "Detail": "FAKE-2 0007 A002"}
    assert evidence.GAPS["CDRL"] == ("not listed",)
    assert evidence.flagged([unlisted])


def test_the_evidence_takes_an_order_where_a_number_is_on_two_orders_of_one_contract(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = (
        SUBMITTED + "A001,MIN-1,A,2026-09-05,2026-09-04,L-1,,FAKE-2,0007\n"
        "A001,MIN-2,A,2026-10-05,2026-10-04,L-2,,FAKE-2,0008\n"
    )
    submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    with pytest.raises(evidence.Ambiguous) as caught:
        evidence.rows(tmp_path, "A001", "FAKE-2")
    assert str(caught.value) == ("Deliverable A001 is on FAKE-2 0007 and FAKE-2 0008; give --order")
    found = evidence.rows(tmp_path, "A001", "FAKE-2", " 0007 ")
    assert (found.delivery_order, found.rows[0]["Detail"][:14]) == ("0007", "due 2026-09-05")
