from typing import Any

import pytest
from toml_text import toml_string

from cmdbkit import library

LISTING = {
    "result": "intact",
    "rows": [
        {"Item": "a.txt", "Size": 40, "Result": "intact"},
        {"Item": "b.txt", "Size": 2, "Result": "intact"},
    ],
}
SUMS = "aaa111  PLN-6.0.0.zip\nbbb222  reports/contents.csv\n"
RECEIPT = {
    "Receipt": "south-R1",
    "Sender": "Example Integrator Two",
    "Received by": "Teagan Upton",
    "Accepted against": "The delivery manifest",
    "Checks": "virus scan: pass; manifest: 2 of 2",
    "Exception": "",
    "Authorized by": "",
    "Items": 2,
    "Received at": "2026-11-01T06:49:37Z",
}
ITEMS = [{"Item": "a.txt", "Size": 44, "Hash": "x"}, {"Item": "b.txt", "Size": 30, "Hash": "y"}]


def test_an_intact_listing_gives_the_count_and_the_size_in_bytes() -> None:
    assert library.listing_values(LISTING) == (2, 42)


def test_a_listing_that_differs_is_refused() -> None:
    with pytest.raises(library.Refused, match="differs"):
        library.listing_values({**LISTING, "result": "differs"})


def test_the_zips_hash_is_read_from_its_line_of_the_sums_file() -> None:
    assert library.zip_hash(SUMS, "PLN-6.0.0.zip") == "aaa111"


def test_a_sums_file_with_no_line_for_the_zip_is_refused() -> None:
    with pytest.raises(library.Refused, match="no line for other.zip"):
        library.zip_hash(SUMS, "other.zip")


def test_the_media_item_has_the_values_cm_kit_gives() -> None:
    assert library.media_item(2, 42, "aaa111", "PLN-6.0.0.zip", "PLN 6.0.0", "dml/x/build/") == {
        "libraryItemType": "Product Media",
        "productVersion": "PLN 6.0.0",
        "checksum": "sha256:aaa111",
        "digestFileName": "PLN-6.0.0.zip",
        "fileCount": 2,
        "totalSize": "42 bytes",
        "libraryLocation": "dml/x/build/",
    }


def test_the_receipt_of_a_reference_is_found_in_the_receipts() -> None:
    assert library.receipt_of([RECEIPT], "south-R1") is RECEIPT


def test_a_reference_not_in_the_receipts_is_refused() -> None:
    with pytest.raises(library.Refused, match="no receipt south-R9"):
        library.receipt_of([RECEIPT], "south-R9")


def test_the_items_give_the_count_and_the_size() -> None:
    assert library.items_values(ITEMS) == (2, 74)


def test_an_accepted_receipt_names_its_item_and_its_sender_where_the_sender_has_a_record() -> None:
    item, receipt, left = library.receipt_records(
        RECEIPT,
        ITEMS,
        "PLN delivery",
        "Product Media",
        "PLN 6.0.0",
        "dml/r/",
        {"Example Integrator Two"},
        set(),
    )
    assert item == {
        "libraryItemType": "Product Media",
        "productVersion": "PLN 6.0.0",
        "fileCount": 2,
        "totalSize": "74 bytes",
        "libraryLocation": "dml/r/",
        "receivedDate": "2026-11-01",
    }
    assert receipt == {
        "description": "Intake checks: virus scan: pass; manifest: 2 of 2.",
        "libraryItem": "PLN delivery",
        "receivedFrom": "Example Integrator Two",
        "receivedDate": "2026-11-01",
        "acceptedAgainst": "The delivery manifest",
        "outcome": "Accepted",
    }
    assert left == []


def test_a_receipt_with_an_exception_is_accepted_with_it_and_names_who_authorized_it() -> None:
    excepted = {**RECEIPT, "Exception": "no scan", "Authorized by": "Delaney Eastwick"}
    _, receipt, left = library.receipt_records(
        excepted,
        ITEMS,
        "PLN delivery",
        "Product Media",
        "PLN 6.0.0",
        "dml/r/",
        set(),
        {"Delaney Eastwick"},
    )
    assert receipt["outcome"] == "Accepted with exception"
    assert receipt["exception"] == "no scan"
    assert receipt["exceptionAuthorizedBy"] == "Delaney Eastwick"
    assert left == ["receivedFrom: Example Integrator Two, which has no Actual Organization record"]


def test_an_authorizer_with_no_person_record_is_left_for_the_cm_lead() -> None:
    excepted = {**RECEIPT, "Exception": "no scan", "Authorized by": "Someone Else"}
    _, receipt, left = library.receipt_records(
        excepted,
        ITEMS,
        "PLN delivery",
        "Product Media",
        "PLN 6.0.0",
        "dml/r/",
        {"Example Integrator Two"},
        set(),
    )
    assert "exceptionAuthorizedBy" not in receipt
    assert left == ["exceptionAuthorizedBy: Someone Else, which has no Actual Person record"]


def test_a_new_record_is_added_with_its_first_values() -> None:
    records, outcome = library.merged([], "M", {"fileCount": 2}, {"distributionStatus": "Held"})
    assert records == [{"Name": "M", "fileCount": 2, "distributionStatus": "Held"}]
    assert outcome == "new"


def test_a_record_of_the_same_name_takes_the_values_and_keeps_the_others() -> None:
    held: list[dict[str, Any]] = [
        {
            "Name": "M",
            "fileCount": 1,
            "acceptedBy": "Teagan Upton",
            "distributionStatus": "Releasable",
        }
    ]
    records, outcome = library.merged(held, "m", {"fileCount": 2}, {"distributionStatus": "Held"})
    assert records == [
        {
            "Name": "M",
            "fileCount": 2,
            "acceptedBy": "Teagan Upton",
            "distributionStatus": "Releasable",
        }
    ]
    assert outcome == "changed"


def test_a_record_that_already_has_the_values_is_unchanged() -> None:
    held: list[dict[str, Any]] = [{"Name": "M", "fileCount": 2}]
    records, outcome = library.merged(held, "M", {"fileCount": 2}, {"distributionStatus": "Held"})
    assert records == held
    assert outcome == "unchanged"


def library_workspace(tmp_path: Any) -> Any:
    import shutil
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    data = tmp_path / "data"
    shutil.copytree(root / "schema" / "uaf" / "data", data)
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "local"\nnetwork = "unclassified"\n\n'
        '[database]\nserver = "127.0.0.1"\nport = 1\nname = "CM"\nuser = "cmdbkit"\n\n'
        f"[model]\nfolder = {toml_string(root / 'schema' / 'uaf')}\ndata = {toml_string(data)}\n"
    )
    (tmp_path / "listing.json").write_text(json_text(LISTING))
    (tmp_path / "SHA256SUMS.txt").write_text(SUMS)
    (tmp_path / "receipts.json").write_text(json_text([RECEIPT]))
    (tmp_path / "items.json").write_text(json_text(ITEMS))
    return tmp_path


def json_text(value: Any) -> str:
    import json

    return json.dumps(value)


def run(folder: Any, *words: str) -> int:
    from cmdbkit import cli

    return cli.main(["--workspace", str(folder), "library", *words])


def media_words(folder: Any, version: str = "PLN 6.0.0") -> list[str]:
    return [
        "media",
        "PLN 6.0.0 FR-B1 release media",
        str(folder / "listing.json"),
        str(folder / "SHA256SUMS.txt"),
        "--zip",
        "PLN-6.0.0.zip",
        "--version",
        version,
        "--location",
        "dml/pln/scm-master-library/Release-6.0.0-FR-B1/build/",
    ]


def items_of(folder: Any, file: str) -> list[dict[str, Any]]:
    import json

    found: list[dict[str, Any]] = json.loads((folder / "data" / file).read_text())
    return found


def test_the_media_command_writes_a_held_product_media_item(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    assert run(folder, *media_words(folder)) == 0
    item = next(
        i
        for i in items_of(folder, "library-item.json")
        if i["Name"] == "PLN 6.0.0 FR-B1 release media"
    )
    assert item["checksum"] == "sha256:aaa111"
    assert item["fileCount"] == 2
    assert item["distributionStatus"] == "Held"
    assert "Library Item PLN 6.0.0 FR-B1 release media: new" in capsys.readouterr().out


def test_a_second_run_of_the_media_command_changes_nothing(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    run(folder, *media_words(folder))
    before = (folder / "data" / "library-item.json").read_text()
    assert run(folder, *media_words(folder)) == 0
    assert (folder / "data" / "library-item.json").read_text() == before
    assert "release media: unchanged" in capsys.readouterr().out


def test_a_dry_run_writes_nothing(tmp_path: Any, capsys: pytest.CaptureFixture[str]) -> None:
    folder = library_workspace(tmp_path)
    before = (folder / "data" / "library-item.json").read_text()
    assert run(folder, *media_words(folder), "--dry-run") == 0
    assert (folder / "data" / "library-item.json").read_text() == before
    assert "Dry run: nothing written" in capsys.readouterr().out


def test_a_version_with_no_record_is_refused_and_nothing_is_written(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    before = (folder / "data" / "library-item.json").read_text()
    assert run(folder, *media_words(folder, "PLN 9.9.9")) == 2
    assert (folder / "data" / "library-item.json").read_text() == before
    assert "No Version record: PLN 9.9.9" in capsys.readouterr().err


def test_the_receipt_command_writes_the_item_and_its_receipt(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    words = [
        "receipt",
        "south-R1",
        str(folder / "receipts.json"),
        str(folder / "items.json"),
        "--item",
        "PLN 6.0.0 south delivery",
        "--version",
        "PLN 6.0.0",
        "--location",
        "dml/pln/scm-baseline-library/received/south-R1/",
    ]
    assert run(folder, *words) == 0
    receipt = next(r for r in items_of(folder, "library-receipt.json") if r["Name"] == "south-R1")
    assert receipt["libraryItem"] == "PLN 6.0.0 south delivery"
    assert receipt["receivedFrom"] == "Example Integrator Two"
    out = capsys.readouterr().out
    assert "Library Item PLN 6.0.0 south delivery: new" in out
    assert "Library Receipt south-R1: new" in out


def test_a_type_the_list_does_not_have_is_refused(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    words = [
        "receipt",
        "south-R1",
        str(folder / "receipts.json"),
        str(folder / "items.json"),
        "--item",
        "X",
        "--version",
        "PLN 6.0.0",
        "--location",
        "dml/x/",
        "--type",
        "Box",
    ]
    assert run(folder, *words) == 2
    assert "No Library Item Type: Box" in capsys.readouterr().err


def test_a_sender_with_no_record_is_left_for_the_cm_lead_and_the_command_exits_1(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    (folder / "receipts.json").write_text(json_text([{**RECEIPT, "Sender": "Unknown Sender"}]))
    words = [
        "receipt",
        "south-R1",
        str(folder / "receipts.json"),
        str(folder / "items.json"),
        "--item",
        "PLN 6.0.0 south delivery",
        "--version",
        "PLN 6.0.0",
        "--location",
        "dml/x/",
    ]
    assert run(folder, *words) == 1
    assert "Left for you: receivedFrom: Unknown Sender" in capsys.readouterr().out


def test_a_listing_written_with_a_byte_order_mark_is_read(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    (folder / "listing.json").write_text(json_text(LISTING), encoding="utf-8-sig")
    assert run(folder, *media_words(folder)) == 0


def test_a_receipt_that_names_another_item_is_refused_and_kept(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    words = [
        "receipt",
        "south-R1",
        str(folder / "receipts.json"),
        str(folder / "items.json"),
        "--version",
        "PLN 6.0.0",
        "--location",
        "dml/x/",
        "--item",
    ]
    assert run(folder, *words, "First item") == 0
    before = (folder / "data" / "library-receipt.json").read_text()
    assert run(folder, *words, "Second item") == 2
    assert (folder / "data" / "library-receipt.json").read_text() == before
    assert "Library Receipt south-R1 names First item" in capsys.readouterr().err


def test_a_receipt_with_no_record_of_its_reference_has_no_conflict() -> None:
    assert library.receipt_conflict([], "south-R1", "A") is None


def test_a_receipt_that_names_the_item_already_has_no_conflict() -> None:
    assert (
        library.receipt_conflict([{"Name": "south-R1", "libraryItem": "A"}], "south-R1", "a")
        is None
    )


def test_a_sums_line_in_binary_mode_or_with_a_dot_folder_gives_the_hash_in_small_letters() -> None:
    assert library.zip_hash("AAA111 *PLN-6.0.0.zip\n", "PLN-6.0.0.zip") == "aaa111"
    assert library.zip_hash("aaa111  ./PLN-6.0.0.zip\n", "PLN-6.0.0.zip") == "aaa111"


def test_a_receipt_with_no_day_it_was_received_is_refused() -> None:
    with pytest.raises(library.Refused, match="no day"):
        library.receipt_records(
            {**RECEIPT, "Received at": None}, ITEMS, "X", "Product Media", "V", "p/", set(), set()
        )


def test_a_listing_that_is_not_cm_kits_verify_output_is_refused(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    (folder / "listing.json").write_text(json_text([{"Item": "a"}]))
    assert run(folder, *media_words(folder)) == 2
    assert "is not the output cm-kit writes" in capsys.readouterr().err


def test_a_version_given_in_other_capitals_is_written_as_its_record_spells_it(
    tmp_path: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = library_workspace(tmp_path)
    assert run(folder, *media_words(folder, "pln 6.0.0")) == 0
    item = next(
        i
        for i in items_of(folder, "library-item.json")
        if i["Name"] == "PLN 6.0.0 FR-B1 release media"
    )
    assert item["productVersion"] == "PLN 6.0.0"
