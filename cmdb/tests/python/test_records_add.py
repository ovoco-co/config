"""`cmdb records add` enters a person's decisions from their files, adding only."""

import json
from pathlib import Path
from typing import Any

import pytest

from cmdbkit import model
from cmdbkit.records import add, files

ROOT = Path(__file__).resolve().parents[2]
MODEL = model.load(ROOT / "schema" / "uaf")
LISTS = files.read(MODEL, ROOT / "schema" / "uaf" / "data").records
RECORDED = "2026-11-19T14:05:00+00:00"


def existing(**more: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Return the kit's records with a person, an account, a repository, a branch, and a release."""
    records = {t: list(r) for t, r in LISTS.items()}
    records["Actual Person"] = [*records["Actual Person"], {"Name": "Avery Quill"}]
    records["Account Access"] = [
        *records["Account Access"],
        {
            "Name": "avery.quill on EXAMPLE",
            "accountFor": "Actual Person: Avery Quill",
            "domain": "EXAMPLE",
            "accountName": "avery.quill",
            "accountType": records["Account Type"][0]["Name"],
        },
    ]
    records["Repository"] = [*records["Repository"], {"Name": "Route-Planner"}]
    records["Controlled Branch"] = [
        *records["Controlled Branch"],
        {"Name": "Route-Planner main", "repository": "Route-Planner", "branchName": "main"},
    ]
    records["Release"] = [*records["Release"], {"Name": "route-planner-8.0.1"}]
    for type_name, listed in more.items():
        records[type_name] = [*records.get(type_name, []), *listed]
    return records


def decision(name: str, type_name: str, **attributes: Any) -> add.Decision:
    """Return one decision file's content, recorded by Avery's account."""
    return add.Decision(
        f"{name}.json", name, type_name, RECORDED, "EXAMPLE\\avery.quill", attributes
    )


def acceptance(name: str = "acceptance-route-planner-000000000001", **more: Any) -> add.Decision:
    """Return an acceptance proposed on the route planner's main branch."""
    stated = {
        "acceptanceNumber": "A-1",
        "branchAsWritten": "Route-Planner/main",
        "acceptanceClass": "Minor",
        "description": "A test left failing",
        "proposedByAsWritten": "EXAMPLE\\avery.quill",
        "decision": "Proposed",
    }
    return decision(name, "Acceptance", **(stated | more))


def outcomes(planned: add.Planned) -> list[tuple[str, str]]:
    """Return each file's name and result."""
    return [(o.name, o.result) for o in planned.outcomes]


def test_a_decision_goes_in_with_its_written_values_and_the_records_they_resolve_to() -> None:
    planned = add.planned(MODEL, existing(), [acceptance()])
    assert outcomes(planned) == [("acceptance-route-planner-000000000001", "added")]
    [record] = planned.added["Acceptance"]
    assert record["branch"] == "Route-Planner main"
    assert record["branchAsWritten"] == "Route-Planner/main"
    assert record["proposedBy"] == "Avery Quill"
    assert record["recordedAt"] == RECORDED
    assert record["recordedByAsWritten"] == "EXAMPLE\\avery.quill"
    assert record["decisionOrigin"] == "Recorded"
    assert planned.unresolved == []
    assert planned.code == 0


def test_a_tag_resolves_to_its_release() -> None:
    declared = decision(
        "declaration-route-planner-000000000002",
        "Problem Declaration",
        releaseAsWritten="route-planner-8.0.1",
        declaredOn="2026-11-18",
        declaredOnSource="Tagged",
    )
    planned = add.planned(MODEL, existing(), [declared])
    assert planned.added["Problem Declaration"][0]["release"] == "route-planner-8.0.1"


def test_an_account_no_access_record_names_is_kept_as_text_and_reported() -> None:
    unknown = acceptance(proposedByAsWritten="EXAMPLE\\nobody")
    planned = add.planned(MODEL, existing(), [unknown])
    [record] = planned.added["Acceptance"]
    assert record["proposedByAsWritten"] == "EXAMPLE\\nobody"
    assert "proposedBy" not in record
    assert [(u.attribute, u.value, u.target) for u in planned.unresolved] == [
        ("proposedByAsWritten", "EXAMPLE\\nobody", "Actual Person")
    ]
    assert planned.code == 1


def test_a_file_whose_type_the_model_lacks_is_refused_naming_the_type() -> None:
    planned = add.planned(MODEL, existing(), [decision("waiver-x", "Waiver", description="x")])
    [refused] = planned.outcomes
    assert (refused.result, refused.reason) == ("refused", "the model has no type Waiver")
    assert planned.added == {}
    assert planned.code == 1


def test_a_file_with_an_attribute_the_type_lacks_is_refused() -> None:
    planned = add.planned(MODEL, existing(), [acceptance(colour="red")])
    assert planned.outcomes[0].result == "refused"
    assert "colour" in planned.outcomes[0].reason


def test_a_decision_named_by_no_record_and_no_file_is_refused() -> None:
    later = acceptance("acceptance-route-planner-000000000003", supersedes="no-such-acceptance")
    planned = add.planned(MODEL, existing(), [later])
    assert planned.outcomes[0].result == "refused"
    assert "no-such-acceptance" in planned.outcomes[0].reason


def test_a_record_comes_after_the_record_it_supersedes_whatever_the_file_order() -> None:
    first = acceptance()
    decided = acceptance(
        "acceptance-route-planner-000000000004",
        supersedes=first.name,
        decision="Approved",
        decidedByAsWritten="EXAMPLE\\avery.quill",
        decisionDate="2026-11-19",
    )
    planned = add.planned(MODEL, existing(), [decided, first])
    assert [r["Name"] for r in planned.added["Acceptance"]] == [first.name, decided.name]
    assert {r for _, r in outcomes(planned)} == {"added"}


def test_a_file_that_references_a_refused_file_is_refused_naming_it() -> None:
    first = acceptance(colour="red")
    later = acceptance("acceptance-route-planner-000000000005", supersedes=first.name)
    planned = add.planned(MODEL, existing(), [first, later])
    assert outcomes(planned) == [(first.name, "refused"), (later.name, "refused")]
    assert first.name in planned.outcomes[1].reason


def test_a_second_run_finds_each_file_unchanged_and_adds_nothing() -> None:
    first = add.planned(MODEL, existing(), [acceptance()])
    again = add.planned(MODEL, existing(**first.added), [acceptance()])
    assert outcomes(again) == [("acceptance-route-planner-000000000001", "unchanged")]
    assert again.added == {}
    assert again.code == 0


def test_a_second_run_is_unchanged_though_a_person_was_added_between_runs() -> None:
    unknown = acceptance(proposedByAsWritten="EXAMPLE\\later")
    first = add.planned(MODEL, existing(), [unknown])
    person = {"Name": "Later Person"}
    account = {
        "Name": "later on EXAMPLE",
        "accountFor": "Actual Person: Later Person",
        "domain": "EXAMPLE",
        "accountName": "later",
    }
    again = add.planned(
        MODEL,
        existing(**first.added, **{"Actual Person": [person], "Account Access": [account]}),
        [unknown],
    )
    assert outcomes(again) == [(unknown.name, "unchanged")]


def test_a_name_on_record_with_other_values_is_refused() -> None:
    first = add.planned(MODEL, existing(), [acceptance()])
    changed = acceptance(description="Another reason")
    again = add.planned(MODEL, existing(**first.added), [changed])
    assert again.outcomes[0].result == "refused"
    assert "other values" in again.outcomes[0].reason
    assert again.added == {}


def test_a_number_another_chain_has_is_refused_naming_the_number() -> None:
    first = acceptance()
    other = acceptance("acceptance-route-planner-000000000006", description="Another lead's")
    planned = add.planned(MODEL, existing(), [first, other])
    assert outcomes(planned) == [(first.name, "added"), (other.name, "refused")]
    assert "A-1" in planned.outcomes[1].reason


def test_the_records_of_one_chain_share_their_number() -> None:
    first = acceptance()
    decided = acceptance(
        "acceptance-route-planner-000000000007", supersedes=first.name, decision="Approved"
    )
    planned = add.planned(MODEL, existing(), [first, decided])
    assert {r for _, r in outcomes(planned)} == {"added"}


def test_a_received_transfer_brings_an_item_and_a_verification_for_each_file() -> None:
    received = decision(
        "transfer-settings-000000000008",
        "Transfer",
        reference="T-12",
        transferState="Received",
        description="The quarterly baseline",
    )
    received = add.Decision(
        received.file,
        received.name,
        received.type,
        received.recorded,
        received.recorded_by,
        received.attributes,
        [
            {
                "path": "baseline.zip",
                "size": 2048,
                "sourceHash": "ab",
                "destinationHash": "ab",
                "result": "intact",
            }
        ],
    )
    planned = add.planned(MODEL, existing(), [received])
    [item] = planned.added["Transfer Item"]
    [verification] = planned.added["Transfer Verification"]
    assert (item["transfer"], item["itemAsStated"], item["size"]) == (
        received.name,
        "baseline.zip",
        "2048",
    )
    assert (verification["sourceHash"], verification["hashAlgorithm"], verification["outcome"]) == (
        "ab",
        "SHA-256",
        "intact",
    )


def test_the_folder_s_files_are_read_and_a_file_that_is_not_a_decision_is_refused(
    tmp_path: Path,
) -> None:
    (tmp_path / "good.json").write_text(
        json.dumps(
            {
                "name": "acceptance-route-planner-000000000001",
                "type": "Acceptance",
                "recorded": RECORDED,
                "recordedBy": "EXAMPLE\\avery.quill",
                "attributes": {"acceptanceNumber": "A-1"},
            }
        )
    )
    (tmp_path / "bad.json").write_text('{"name": "x"}')
    (tmp_path / "notes.txt").write_text("not read")
    read, refused = add.read_folder(tmp_path)
    assert [d.name for d in read] == ["acceptance-route-planner-000000000001"]
    assert [(o.file, o.result, o.reason) for o in refused] == [
        (
            "bad.json",
            "refused",
            "not a decision file: it lacks type, recorded, recordedBy, attributes",
        )
    ]


def test_a_folder_that_is_not_there_cannot_be_read(tmp_path: Path) -> None:
    with pytest.raises(files.Unreadable):
        add.read_folder(tmp_path / "missing")


def test_the_data_files_are_written_together_or_not_at_all(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files.write(tmp_path, "Acceptance", [])
    files.write(tmp_path, "Accepted Commit", [])
    before = {p.name: p.read_text() for p in tmp_path.iterdir()}
    real = Path.write_text
    calls = []

    def failing(self: Path, *args: Any, **kwargs: Any) -> int:
        calls.append(self)
        if len(calls) == 2:
            raise OSError("disk full")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", failing)
    with pytest.raises(OSError):
        add.write_together(
            tmp_path, {"Acceptance": [{"Name": "a"}], "Accepted Commit": [{"Name": "b"}]}
        )
    monkeypatch.setattr(Path, "write_text", real)
    assert {p.name: p.read_text() for p in tmp_path.iterdir()} == before


def test_the_data_files_written_together_have_the_records(tmp_path: Path) -> None:
    add.write_together(tmp_path, {"Acceptance": [{"Name": "a"}]})
    assert files.parsed(tmp_path / "acceptance.json") == [{"Name": "a"}]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["acceptance.json"]
