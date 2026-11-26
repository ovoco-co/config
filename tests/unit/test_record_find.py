"""The record a file or a checksum is, found by its SHA-256."""

import hashlib
import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.record import find
from cmkit.store import store

WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n[atc]\nevidence_store = "evidence"\n'
CONTENT = b"the delivered report\n"
SHA = hashlib.sha256(CONTENT).hexdigest()


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    (tmp_path / "report.pdf").write_bytes(CONTENT)
    return settings_module.load(tmp_path)


def insert(folder: Path, sql: str, *values: object) -> None:
    with store.connect(folder) as db:
        db.execute(sql, values)
        db.commit()


def lines(s: settings_module.Settings, folder: Path) -> list[str]:
    return [find.text(m) for m in find.matches(s, folder, SHA)]


def test_a_file_matching_a_document_revision_names_it_and_its_submission(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    insert(
        tmp_path,
        "INSERT INTO document_revision (document_key, document, title, revision, file, sha256)"
        " VALUES ('sdd', 'SDD', 'Design', 'C', 'sdd.pdf', ?)",
        SHA,
    )
    insert(
        tmp_path,
        "INSERT INTO submission (deliverable_key, deliverable, document_key, document, revision,"
        " due, contract_key, delivery_order_key) VALUES ('a001', 'CDRL A001', 'sdd', 'SDD', 'C',"
        " '2026-11-01', 'c', 'o')",
    )
    assert lines(ready, tmp_path) == [
        "document revision SDD rev C",
        "submission CDRL A001 due 2026-11-01",
    ]


def test_a_file_matching_a_transfer_item_names_it_before_crossing_and_on_arrival(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    insert(
        tmp_path,
        "INSERT INTO transfer_item (reference, path, sha256, arrived_sha256)"
        " VALUES ('north-3', 'report.pdf', ?, ?)",
        SHA,
        SHA,
    )
    assert lines(ready, tmp_path) == [
        "transfer item north-3 report.pdf (before crossing)",
        "transfer item north-3 report.pdf (on arrival)",
    ]


def test_a_file_matching_a_receipt_item_names_it(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    insert(
        tmp_path,
        "INSERT INTO receipt_item (reference, path, sha256) VALUES ('south-1', 'r.pdf', ?)",
        SHA,
    )
    assert lines(ready, tmp_path) == ["receipt item south-1 r.pdf"]


def test_a_file_matching_a_release_media_file_names_it(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    insert(
        tmp_path,
        "INSERT INTO release_media (tag, path, sha256) VALUES ('Release-1', 'disc/r.pdf', ?)",
        SHA,
    )
    assert lines(ready, tmp_path) == ["release media Release-1 disc/r.pdf"]


def test_a_file_matching_a_delivery_bundle_names_it(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    insert(
        tmp_path,
        "INSERT INTO delivery_bundle (tag, file, sha256) VALUES ('Release-1', 'r1.bundle', ?)",
        SHA,
    )
    assert lines(ready, tmp_path) == ["delivery bundle Release-1 r1.bundle"]


def test_a_file_an_atc_run_record_lists_names_the_run_and_the_file(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    run = tmp_path / "evidence" / "Example-Proto" / "17" / "216"
    run.mkdir(parents=True)
    record = {"run": {}, "evidence": {"files": [{"path": "reports/r.html", "sha256": SHA}]}}
    (run / "run.json").write_text(json.dumps(record))
    insert(tmp_path, "INSERT INTO atc_run (folder) VALUES ('Example-Proto/17/216')")
    assert lines(ready, tmp_path) == ["ATC run Example-Proto/17/216: reports/r.html"]


def test_a_sixty_four_letter_hexadecimal_value_is_taken_as_the_checksum(tmp_path: Path) -> None:
    assert find.checksum_of(SHA.upper()) == SHA
    assert find.checksum_of(str(tmp_path / "missing.pdf")) is None
    (tmp_path / "x.pdf").write_bytes(CONTENT)
    assert find.checksum_of(str(tmp_path / "x.pdf")) == SHA


def test_a_file_matching_nothing_matches_no_record_and_the_command_exits_1(
    ready: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    assert find.matches(ready, tmp_path, SHA) == []
    assert (
        cli.main(["--workspace", str(tmp_path), "record", "find", str(tmp_path / "report.pdf")])
        == 1
    )
    assert capsys.readouterr().out.strip() == f"{SHA} matches no record"


def test_a_value_that_is_neither_a_file_nor_a_checksum_is_refused(
    ready: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    assert cli.main(["--workspace", str(tmp_path), "record", "find", "nothing-here"]) == 2
    assert "nothing-here is neither a file nor a SHA-256 checksum" in capsys.readouterr().err
