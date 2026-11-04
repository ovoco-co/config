"""The acceptance scenarios of finding the record a file is."""

import hashlib
import json
from pathlib import Path

import pytest

from cmkit import cli
from cmkit.record import store

WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n[atc]\nevidence_store = "evidence"\n'
DOCUMENT = b"the software design description, revision C\n"
REPORT = b"the run's trace report\n"


def sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """A store with a registered revision and its submission, a transfer, and an ATC run."""
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    (tmp_path / "sdd.pdf").write_bytes(DOCUMENT)
    (tmp_path / "trace.html").write_bytes(REPORT)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO document_revision (document_key, document, title, revision, file, sha256)"
            " VALUES ('sdd', 'SDD', 'Design', 'C', 'sdd.pdf', ?)",
            (sha(DOCUMENT),),
        )
        db.execute(
            "INSERT INTO submission (deliverable_key, deliverable, document_key, document,"
            " revision, due, contract_key, delivery_order_key) VALUES ('a001', 'CDRL A001',"
            " 'sdd', 'SDD', 'C', '2026-11-01', 'c', 'o')"
        )
        db.execute(
            "INSERT INTO transfer_item (reference, path, sha256, arrived_sha256)"
            " VALUES ('north-3', 'trace.html', ?, ?)",
            (sha(REPORT), sha(REPORT)),
        )
        db.execute("INSERT INTO atc_run (folder) VALUES ('Example-Proto/17/216')")
        db.commit()
    run = tmp_path / "evidence" / "Example-Proto" / "17" / "216"
    run.mkdir(parents=True)
    listed = {"evidence": {"files": [{"path": "reports/trace.html", "sha256": sha(REPORT)}]}}
    (run / "run.json").write_text(json.dumps(listed))
    return tmp_path


def found(folder: Path, value: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), "record", "find", value])
    return code, capsys.readouterr().out


def test_a_registered_documents_file_names_the_document_revision_and_submission(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = found(folder, str(folder / "sdd.pdf"), capsys)
    assert code == 0
    assert out.splitlines() == [
        "document revision SDD rev C",
        "submission CDRL A001 due 2026-11-01",
    ]


def test_a_file_held_by_several_records_names_each_of_them(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = found(folder, str(folder / "trace.html"), capsys)
    assert code == 0
    assert out.splitlines() == [
        "transfer item north-3 trace.html (before crossing)",
        "transfer item north-3 trace.html (on arrival)",
        "ATC run Example-Proto/17/216: reports/trace.html",
    ]


def test_an_edited_copy_matches_no_record_and_exits_1(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    edited = folder / "sdd-edited.pdf"
    edited.write_bytes(DOCUMENT + b"one more line\n")
    code, out = found(folder, str(edited), capsys)
    assert (code, out.strip()) == (1, f"{sha(edited.read_bytes())} matches no record")


def test_a_checksum_in_place_of_the_file_gives_the_same_answer(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    by_file = found(folder, str(folder / "sdd.pdf"), capsys)
    by_checksum = found(folder, sha(DOCUMENT), capsys)
    assert by_checksum == by_file
