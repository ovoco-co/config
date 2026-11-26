import hashlib
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.release import command, history, shipping
from cmkit.transfer import manifest
from tests.unit.status_store import FR, WORKSPACE, loaded

SCANS = (
    "Tool,Category,Findings,Scanned On\n"
    "Static scan,I,0,2026-10-10\n"
    "Static scan,II,2,2026-10-10\n"
    "Network scan,III,7,2026-10-10\n"
)


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    return path


def media(folder: Path) -> Path:
    folder.mkdir()
    (folder / "disc1.iso").write_text("image one\n", newline="\n")
    (folder / "readme.txt").write_text("read me\n", newline="\n")
    return folder


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    return loaded(
        tmp_path, tags=True, workspace=WORKSPACE + '[release]\nblocking_categories = ["I", "II"]\n'
    )


def test_media_records_each_file_with_its_hash_and_a_second_record_replaces_the_first(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    made = shipping.record_media(ready, tmp_path, FR, media(tmp_path / "m"), "T1", dry_run=True)
    assert len(made) == 2 and shipping.media(tmp_path, FR) == []
    shipping.record_media(ready, tmp_path, FR, tmp_path / "m", "T1", dry_run=False)
    rows = shipping.media(tmp_path, FR)
    assert rows == [
        {"Item": "disc1.iso", "Size": 10, "Hash": hashlib.sha256(b"image one\n").hexdigest()},
        {"Item": "readme.txt", "Size": 8, "Hash": hashlib.sha256(b"read me\n").hexdigest()},
    ]
    (tmp_path / "m" / "readme.txt").unlink()
    shipping.record_media(ready, tmp_path, FR, tmp_path / "m", "T2", dry_run=False)
    assert [r["Item"] for r in shipping.media(tmp_path, FR)] == ["disc1.iso"]


def test_a_second_media_record_names_the_record_it_replaces(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    folder = str(media(tmp_path / "m"))
    code, first = command.medias(ready, FR, folder, dry_run=False, as_json=False)
    assert code == 0 and first.splitlines()[0] == f"Media of {FR} recorded"
    code, dry = command.medias(ready, FR, folder, dry_run=True, as_json=False)
    assert dry.splitlines()[0].startswith(f"Media of {FR} to record, in place of the record of ")
    code, second = command.medias(ready, FR, folder, dry_run=False, as_json=False)
    assert second.splitlines()[0].startswith(f"Media of {FR} recorded, in place of the record of ")
    assert shipping.recorded_at(tmp_path, FR)


def test_media_for_an_unknown_tag_or_an_empty_folder_raises(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with pytest.raises(history.NoTag, match="Tag v9 is not in the store"):
        shipping.record_media(ready, tmp_path, "v9", media(tmp_path / "m"), "T", False)
    with pytest.raises(manifest.NoItems):
        shipping.record_media(ready, tmp_path, FR, tmp_path / "none", "T", False)


def test_verify_compares_a_copy_with_the_recorded_media(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with pytest.raises(shipping.Refused, match=f"No media is recorded for {FR}"):
        shipping.verify(tmp_path, FR, tmp_path)
    shipping.record_media(ready, tmp_path, FR, media(tmp_path / "m"), "T", False)
    assert {r["Result"] for r in shipping.verify(tmp_path, FR, tmp_path / "m")} == {"intact"}
    (tmp_path / "m" / "disc1.iso").write_text("damaged\n")
    (tmp_path / "m" / "extra.txt").write_text("x\n")
    found = {r["Item"]: r["Result"] for r in shipping.verify(tmp_path, FR, tmp_path / "m")}
    assert found == {"disc1.iso": "altered", "readme.txt": "intact", "extra.txt": "not listed"}


def test_scans_equal_the_sheet_and_a_sheet_with_a_bad_row_leaves_the_stored_scans(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    report = shipping.load_scans(ready, tmp_path, FR, write(tmp_path, "s.csv", SCANS), "T", True)
    assert report.kept == 3 and shipping.scans(tmp_path, FR) == []
    shipping.load_scans(ready, tmp_path, FR, tmp_path / "s.csv", "T", dry_run=False)
    rows = shipping.scans(tmp_path, FR)
    assert rows[0] == {
        "Tool": "Network scan",
        "Category": "III",
        "Findings": 7,
        "Scanned on": "2026-10-10",
    }
    bad = (
        "Tool,Category,Findings,Scanned On\nStatic scan,I,none,2026-10-10\n,I,0,2026-10-10\n"
        "A,I,0,10 Oct\nB,I,1,2026-10-11\nb,i,2,2026-10-11\n"
    )
    report = shipping.load_scans(ready, tmp_path, FR, write(tmp_path, "b.csv", bad), "T", False)
    assert report.skipped == [
        (2, "Findings none is not a whole number"),
        (3, "no Tool"),
        (4, "date 10 Oct is not year-month-day"),
        (6, "B category I is on line 5 already"),
    ]
    assert not report.written
    assert [r["Tool"] for r in shipping.scans(tmp_path, FR)] == [
        "Network scan",
        "Static scan",
        "Static scan",
    ]


def test_the_scan_state_of_a_release() -> None:
    rows = [("I", 0, "sheet"), ("II", 2, "sheet"), ("III", 7, "sheet")]
    assert shipping.scan_state([], ["I", "II"], "") == ("not loaded", 0)
    assert shipping.scan_state(rows, ["I", "II"], "") == ("blocked", 2)
    assert shipping.scan_state(rows, ["I", "II"], "Jem") == ("exception", 2)
    assert shipping.scan_state(rows, ["I"], "") == ("clear", 0)
    assert shipping.scan_state(rows, [], "") == ("blocked", 9)
    assert shipping.scan_state([("i", 1, "sheet")], ["I"], "") == ("blocked", 1)


def test_a_sarif_level_is_judged_by_the_blocking_levels_and_a_sheet_by_the_categories() -> None:
    rows = [("I", 0, "sheet"), ("II", 1, "sheet"), ("error", 2, "sarif"), ("warning", 5, "sarif")]
    assert shipping.scan_state(rows, ["I", "II"], "", ["error"]) == ("blocked", 3)
    assert shipping.scan_state(rows, ["I"], "", ["error"]) == ("blocked", 2)
    assert shipping.scan_state(rows, ["I"], "", []) == ("blocked", 7)
    assert shipping.scan_state(rows, ["I"], "", ["note"]) == ("clear", 0)


def test_status_reads_the_scans_the_exception_the_media_and_the_promotion(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    rows = shipping.status(ready, tmp_path, FR)
    assert rows == [
        {"Check": "Scans", "State": "not loaded", "Detail": ""},
        {"Check": "Media", "State": "not recorded", "Detail": ""},
        {"Check": "Bill of materials", "State": "not recorded", "Detail": ""},
        {"Check": "Baseline", "State": "not confirmed", "Detail": ""},
        {"Check": "Problems", "State": "not declared", "Detail": ""},
        {"Check": "Promotion", "State": "not decided", "Detail": ""},
        {"Check": "Gate", "State": "not read", "Detail": ""},
        {"Check": "Branch", "State": "DevMaster", "Detail": "integration branch"},
    ]
    assert shipping.blocked(rows)
    shipping.load_scans(ready, tmp_path, FR, write(tmp_path, "s.csv", SCANS), "T", False)
    rows = shipping.status(ready, tmp_path, FR)
    assert rows[0] == {
        "Check": "Scans",
        "State": "blocked",
        "Detail": "2 findings in a blocking category",
    }
    assert shipping.blocked(rows)
    shipping.decide(ready, tmp_path, FR, "scan exception", "Jem", "Report 14", "T1", dry_run=True)
    assert shipping.status(ready, tmp_path, FR)[0]["State"] == "blocked"
    shipping.decide(ready, tmp_path, FR, "scan exception", "Jem", "Report 14", "T1", dry_run=False)
    shipping.decide(ready, tmp_path, FR, "promotion", "Fen", "Promote the increment", "T2", False)
    shipping.record_media(ready, tmp_path, FR, media(tmp_path / "m"), "T3", False)
    rows = shipping.status(ready, tmp_path, FR)
    assert rows == [
        {
            "Check": "Scans",
            "State": "exception",
            "Detail": "2 findings; exception by Jem: Report 14",
        },
        {"Check": "Media", "State": "recorded", "Detail": "2 files at T3"},
        {"Check": "Bill of materials", "State": "not recorded", "Detail": ""},
        {"Check": "Baseline", "State": "not confirmed", "Detail": ""},
        {"Check": "Problems", "State": "not declared", "Detail": ""},
        {"Check": "Promotion", "State": "decided", "Detail": "by Fen at T2: Promote the increment"},
        {"Check": "Gate", "State": "not read", "Detail": ""},
        {"Check": "Branch", "State": "DevMaster", "Detail": "integration branch"},
    ]
    assert not shipping.blocked([r for r in rows if r["Check"] != "Baseline"])
    with pytest.raises(history.NoTag):
        shipping.status(ready, tmp_path, "v9")


def test_a_later_decision_of_a_kind_replaces_the_earlier(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    shipping.decide(ready, tmp_path, FR, "promotion", "Fen", "Hold", "T1", False)
    shipping.decide(ready, tmp_path, FR, "promotion", "Fen", "Promote", "T2", False)
    rows = {r["Check"]: r["Detail"] for r in shipping.status(ready, tmp_path, FR)}
    assert rows["Promotion"] == "by Fen at T2: Promote"


def test_the_settings_read_the_blocking_categories(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '[release]\nblocking_categories = ["I", "II"]\n'
    )
    assert settings_module.load(tmp_path).release_blocking == ["I", "II"]
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    assert settings_module.load(tmp_path).release_blocking == []


def test_the_status_gives_the_newest_gate_step_reading_of_the_releases_repository(
    tmp_path: Path,
) -> None:
    from cmkit.store import store

    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO gate_step VALUES"
            " ('Example-Project', 'continues on error', 'PR build, cm.yml', 'T9')"
        )
    rows = {r["Check"]: r for r in shipping.status(s, tmp_path, FR)}
    assert rows["Gate"] == {
        "Check": "Gate",
        "State": "continues on error",
        "Detail": "PR build, cm.yml, read T9",
    }
