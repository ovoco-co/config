import hashlib
import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.store import store
from cmkit.transfer import book, manifest


def workspace(folder: Path, network: str) -> settings_module.Settings:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "settings.toml").write_text(f'[workspace]\nname = "Demo"\nnetwork = "{network}"\n')
    store.create(folder)
    return settings_module.load(folder)


def items(folder: Path) -> Path:
    (folder / "sub").mkdir(parents=True)
    (folder / "a.txt").write_text("alpha\n", newline="\n")
    (folder / "sub" / "b.txt").write_text("beta\n", newline="\n")
    return folder


FACTS = {
    "direction": "north to south",
    "requester": "Riley",
    "reviewer": "Rue",
    "media": "Disc-7",
    "classification": "Internal",
}


def test_the_items_of_a_folder_have_their_path_size_and_hash(tmp_path: Path) -> None:
    found = manifest.items(items(tmp_path / "out"))
    assert found == [
        {"path": "a.txt", "size": 6, "sha256": hashlib.sha256(b"alpha\n").hexdigest()},
        {"path": "sub/b.txt", "size": 5, "sha256": hashlib.sha256(b"beta\n").hexdigest()},
    ]


def test_a_missing_or_empty_folder_raises_naming_it(tmp_path: Path) -> None:
    with pytest.raises(manifest.NoItems) as missing:
        manifest.items(tmp_path / "none")
    assert str(missing.value) == f"No folder: {tmp_path / 'none'}"
    (tmp_path / "empty").mkdir()
    with pytest.raises(manifest.NoItems) as empty:
        manifest.items(tmp_path / "empty")
    assert str(empty.value) == f"No file in {tmp_path / 'empty'}"


def test_compare_reads_intact_altered_missing_and_not_listed(tmp_path: Path) -> None:
    sent = manifest.items(items(tmp_path / "out"))
    arrived = tmp_path / "out"
    assert {r["Result"] for r in manifest.compare(sent, arrived)} == {"intact"}
    (arrived / "a.txt").write_text("changed\n")
    (arrived / "sub" / "b.txt").unlink()
    (arrived / "c.txt").write_text("new\n")
    (arrived / "transfer-x.json").write_text("{}")
    rows = manifest.compare(sent, arrived, ignore={"transfer-x.json"})
    assert [(r["Item"], r["Result"]) for r in rows] == [
        ("a.txt", "altered"),
        ("sub/b.txt", "missing"),
        ("c.txt", "not listed"),
    ]
    assert rows[0]["Hash before"] != rows[0]["Hash after"] != ""
    assert rows[1]["Hash after"] == "" and rows[2]["Hash before"] == ""
    assert list(rows[0]) == ["Item", "Size", "Hash before", "Hash after", "Result"]


def test_a_request_records_the_transfer_its_items_and_writes_the_manifest(tmp_path: Path) -> None:
    s = workspace(tmp_path / "sender", "north")
    made = book.request(s, items(tmp_path / "out"), FACTS, "2026-10-11T10:00:00Z", dry_run=False)
    assert made.reference == "north-1" and len(made.items) == 2
    path = tmp_path / "sender" / "output" / "transfers" / "transfer-north-1.json"
    assert made.manifest == path
    data = json.loads(path.read_text())
    assert data["reference"] == "north-1" and data["workspace"] == "Demo"
    assert (data["requester"], data["reviewer"], data["media"]) == ("Riley", "Rue", "Disc-7")
    assert data["approved_by"] is None and data["items"] == made.items
    row = book.rows(tmp_path / "sender")[0]
    assert (
        list(row)
        == book.COLUMNS
        == [
            "Transfer",
            "Direction",
            "Requester",
            "Reviewer",
            "Agent",
            "Media",
            "Classification",
            "Items",
            "State",
            "Result",
            "Requested at",
        ]
    )
    assert (row["Transfer"], row["State"], row["Items"], row["Agent"]) == (
        "north-1",
        "requested",
        2,
        "",
    )
    second = book.request(s, tmp_path / "out", FACTS, "2026-10-11T11:00:00Z", dry_run=False)
    assert second.reference == "north-2"
    assert [r["Transfer"] for r in book.rows(tmp_path / "sender")] == [
        "north-2",
        "north-1",
    ]


def test_a_request_whose_reviewer_is_the_requester_is_refused(tmp_path: Path) -> None:
    s = workspace(tmp_path / "sender", "north")
    with pytest.raises(book.Refused) as error:
        book.request(s, items(tmp_path / "out"), dict(FACTS, reviewer=" riley "), "T", False)
    assert str(error.value) == "The reviewer cannot be the requester"
    assert book.rows(tmp_path / "sender") == []


def test_a_dry_run_request_writes_no_record_and_no_manifest(tmp_path: Path) -> None:
    s = workspace(tmp_path / "sender", "north")
    made = book.request(s, items(tmp_path / "out"), FACTS, "T", dry_run=True)
    assert made.reference == "north-1" and len(made.items) == 2
    assert book.rows(tmp_path / "sender") == [] and not (tmp_path / "sender" / "output").exists()


def test_approve_records_the_agent_and_writes_it_into_the_manifest(tmp_path: Path) -> None:
    s = workspace(tmp_path / "sender", "north")
    made = book.request(s, items(tmp_path / "out"), FACTS, "2026-10-11T10:00:00Z", False)
    book.approve(s, made.reference, "Riley", "2026-10-11T10:30:00Z", dry_run=True)
    assert book.rows(tmp_path / "sender")[0]["State"] == "requested"
    assert json.loads(made.manifest.read_text())["approved_by"] is None
    book.approve(s, made.reference, "Riley", "2026-10-11T10:30:00Z", dry_run=False)
    row = book.rows(tmp_path / "sender")[0]
    assert (row["State"], row["Agent"]) == ("approved", "Riley")
    data = json.loads(made.manifest.read_text())
    assert (data["approved_by"], data["approved_at"]) == ("Riley", "2026-10-11T10:30:00Z")


def test_approve_refuses_an_unknown_transfer_and_one_not_in_the_requested_state(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path / "sender", "north")
    with pytest.raises(book.Refused, match="Transfer north-9 is not in the store"):
        book.approve(s, "north-9", "Fen", "T", False)
    made = book.request(s, items(tmp_path / "out"), FACTS, "T", False)
    book.approve(s, made.reference, "Fen", "T", False)
    with pytest.raises(book.Refused) as error:
        book.approve(s, made.reference, "Fen", "T", False)
    assert str(error.value) == "Transfer north-1 is approved, not requested"


def sent(tmp_path: Path) -> tuple[settings_module.Settings, Path, Path]:
    sender = workspace(tmp_path / "sender", "north")
    made = book.request(sender, items(tmp_path / "out"), FACTS, "2026-10-11T10:00:00Z", False)
    book.approve(sender, made.reference, "Fen", "2026-10-11T10:30:00Z", False)
    return workspace(tmp_path / "receiver", "south"), made.manifest, tmp_path / "out"


def test_receive_records_the_transfer_on_the_other_network_with_both_hashes(
    tmp_path: Path,
) -> None:
    receiver, manifest_file, arrived = sent(tmp_path)
    got = book.receive(
        receiver, manifest_file, arrived, "2026-10-12T09:00:00Z", dry_run=False, received_by="Kel"
    )
    assert (got.reference, got.result) == ("north-1", "intact")
    assert book.show(tmp_path / "receiver", "north-1").facts["Received by"] == "Kel"
    row = book.rows(tmp_path / "receiver")[0]
    assert (row["Transfer"], row["State"], row["Result"], row["Agent"]) == (
        "north-1",
        "received",
        "intact",
        "Fen",
    )
    shown = book.show(tmp_path / "receiver", "north-1")
    assert shown.facts["Received at"] == "2026-10-12T09:00:00Z"
    assert shown.facts["Requester"] == "Riley" and shown.facts["Direction"] == "north to south"
    assert [(r["Item"], r["Result"]) for r in shown.items] == [
        ("a.txt", "intact"),
        ("sub/b.txt", "intact"),
    ]
    assert shown.items[0]["Hash before"] == shown.items[0]["Hash after"] != ""


def test_receive_names_a_difference_and_a_second_check_replaces_the_first(tmp_path: Path) -> None:
    receiver, manifest_file, arrived = sent(tmp_path)
    (arrived / "a.txt").write_text("changed\n")
    (arrived / "transfer-north-1.json").write_text(manifest_file.read_text())
    got = book.receive(receiver, arrived / "transfer-north-1.json", arrived, "T1", False)
    assert got.result == "differs"
    assert [(r["Item"], r["Result"]) for r in got.rows] == [
        ("a.txt", "altered"),
        ("sub/b.txt", "intact"),
    ]
    (arrived / "a.txt").write_text("alpha\n", newline="\n")
    again = book.receive(receiver, manifest_file, arrived, "T2", False)
    assert again.result == "intact" and len(book.rows(tmp_path / "receiver")) == 1
    assert book.show(tmp_path / "receiver", "north-1").facts["Received at"] == "T2"


def test_receive_refuses_an_unapproved_manifest_and_a_file_that_is_no_manifest(
    tmp_path: Path,
) -> None:
    sender = workspace(tmp_path / "sender", "north")
    made = book.request(sender, items(tmp_path / "out"), FACTS, "T", False)
    receiver = workspace(tmp_path / "receiver", "south")
    with pytest.raises(book.Refused, match="Transfer north-1 has no approval"):
        book.receive(receiver, made.manifest, tmp_path / "out", "T", False)
    other = tmp_path / "other.json"
    other.write_text('{"x": 1}')
    with pytest.raises(book.Refused) as error:
        book.receive(receiver, other, tmp_path / "out", "T", False)
    assert str(error.value) == f"{other} is not a transfer manifest"
    other.write_text("not json")
    with pytest.raises(book.Refused, match="is not a transfer manifest"):
        book.receive(receiver, other, tmp_path / "out", "T", False)
    with pytest.raises(book.Refused, match="No file: "):
        book.receive(receiver, tmp_path / "gone.json", tmp_path / "out", "T", False)


def test_a_dry_run_receive_leaves_the_store_as_it_was(tmp_path: Path) -> None:
    receiver, manifest_file, arrived = sent(tmp_path)
    got = book.receive(receiver, manifest_file, arrived, "T", dry_run=True)
    assert got.result == "intact" and book.rows(tmp_path / "receiver") == []


def test_the_sending_store_can_check_its_own_transfer_back(tmp_path: Path) -> None:
    _, manifest_file, arrived = sent(tmp_path)
    sender = settings_module.load(tmp_path / "sender")
    book.receive(sender, manifest_file, arrived, "T9", False)
    row = book.rows(tmp_path / "sender")[0]
    assert (row["State"], row["Result"]) == ("received", "intact")


def test_show_an_unknown_transfer_raises(tmp_path: Path) -> None:
    workspace(tmp_path / "sender", "north")
    with pytest.raises(book.Refused, match="Transfer x-1 is not in the store"):
        book.show(tmp_path / "sender", "x-1")


def test_approve_refuses_when_the_manifest_file_is_gone(tmp_path: Path) -> None:
    s = workspace(tmp_path / "sender", "north")
    made = book.request(s, items(tmp_path / "out"), FACTS, "T", False)
    made.manifest.unlink()
    with pytest.raises(book.Refused, match="No file: "):
        book.approve(s, made.reference, "Fen", "T", False)
    assert book.rows(tmp_path / "sender")[0]["State"] == "requested"


RECEIPT = {
    "sender": "Partner Co",
    "received_by": "Riley",
    "accepted_against": "Agreement 7, clause 4",
    "checks": ["virus scan: pass", "licence file: present"],
    "exception": "",
    "authorized_by": "",
}


def test_a_receipt_records_the_sender_the_checks_and_each_file_with_its_hash(
    tmp_path: Path,
) -> None:
    from cmkit.transfer import receipts

    s = workspace(tmp_path / "sender", "north")
    made = receipts.record(s, items(tmp_path / "in"), RECEIPT, "2026-10-11T10:00:00Z", False)
    assert made.reference == "north-R1" and len(made.items) == 2
    rows = receipts.rows(tmp_path / "sender")
    assert (
        list(rows[0])
        == receipts.COLUMNS
        == [
            "Receipt",
            "Sender",
            "Received by",
            "Accepted against",
            "Checks",
            "Exception",
            "Authorized by",
            "Items",
            "Received at",
        ]
    )
    assert rows[0]["Checks"] == "virus scan: pass; licence file: present"
    assert (rows[0]["Receipt"], rows[0]["Items"], rows[0]["Sender"]) == (
        "north-R1",
        2,
        "Partner Co",
    )
    again = receipts.record(s, tmp_path / "in", RECEIPT, "2026-10-12T10:00:00Z", False)
    assert again.reference == "north-R2"
    assert [r["Receipt"] for r in receipts.rows(tmp_path / "sender")] == [
        "north-R2",
        "north-R1",
    ]
    shown = receipts.items(tmp_path / "sender", "north-R1")
    assert [(r["Item"], r["Size"]) for r in shown] == [("a.txt", 6), ("sub/b.txt", 5)]
    assert shown[0]["Hash"] == hashlib.sha256(b"alpha\n").hexdigest()


def test_a_receipt_with_an_exception_needs_the_person_who_authorized_it(tmp_path: Path) -> None:
    from cmkit.transfer import receipts

    s = workspace(tmp_path / "sender", "north")
    with pytest.raises(book.Refused) as error:
        receipts.record(s, items(tmp_path / "in"), dict(RECEIPT, exception="No scan"), "T", False)
    assert str(error.value) == "An exception needs --authorized-by"
    made = receipts.record(
        s, tmp_path / "in", dict(RECEIPT, exception="No scan", authorized_by="Fen"), "T", False
    )
    row = receipts.rows(tmp_path / "sender")[0]
    assert (row["Exception"], row["Authorized by"]) == ("No scan", "Fen") and made.reference


def test_a_dry_run_receipt_writes_no_record_and_an_unknown_receipt_raises(tmp_path: Path) -> None:
    from cmkit.transfer import receipts

    s = workspace(tmp_path / "sender", "north")
    made = receipts.record(s, items(tmp_path / "in"), RECEIPT, "T", dry_run=True)
    assert made.reference == "north-R1" and receipts.rows(tmp_path / "sender") == []
    with pytest.raises(book.Refused, match="Receipt x-R9 is not in the store"):
        receipts.items(tmp_path / "sender", "x-R9")
    with pytest.raises(manifest.NoItems):
        receipts.record(s, tmp_path / "none", RECEIPT, "T", False)
