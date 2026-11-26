"""Change references on board decisions, and software approvals listed by when they lapse."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from cmdbkit import cli, model
from cmdbkit.records import approvals, check, files

ROOT = Path(__file__).resolve().parents[2]
KIT_MODEL = ROOT / "schema" / "uaf"
TODAY = date(2026, 11, 15)


def kit_model() -> model.Model:
    return model.load(KIT_MODEL)


def test_the_model_keeps_a_change_s_number_and_class_and_approves_a_software_version() -> None:
    found = kit_model()
    decision = found.attributes["Board Decision"]
    assert decision["changeReference"]["type"] == 0
    assert decision["changeClass"]["referenceType"] == "Change Class"
    classes = json.loads((KIT_MODEL / "data" / "change-class.json").read_text())
    assert [c["Name"] for c in classes] == ["Class I", "Class II"]
    assert "Version" in found.attributes["Authorization"]["subject"]["referenceType"]
    kinds = json.loads((KIT_MODEL / "data" / "authorization-type.json").read_text())
    assert "Software approval" in [k["Name"] for k in kinds]


def records(**extra: list[dict[str, Any]]) -> files.Found:
    base: dict[str, list[dict[str, Any]]] = {
        "Actual Organization": [{"Name": "Vendor One"}, {"Name": "Program Office"}],
        "Actual Person": [{"Name": "Pat Official"}],
        "Software": [{"Name": "Viewer", "vendor": "Vendor One"}, {"Name": "Agent"}],
        "Version": [
            {"Name": "Viewer 2.1", "of": "Viewer", "versionNumber": "2.1"},
            {
                "Name": "Agent 5.8",
                "of": "Agent",
                "versionNumber": "5.8",
                "supplier": "Program Office",
            },
            {"Name": "Agent 6.0", "of": "Agent", "versionNumber": "6.0"},
            {"Name": "Platform 1.0", "of": "Agent", "versionNumber": "1.0"},
        ],
        "Actual Resource": [{"Name": "Host 1"}],
        "Baseline": [
            {
                "Name": "Q4 baseline",
                "status": "Approved",
                "componentInstances": ["Viewer 2.1", "Agent 5.8", "Agent 6.0"],
            },
            {"Name": "Old baseline", "status": "Superseded", "componentInstances": ["Agent 6.0"]},
        ],
    }
    for name, rows in extra.items():
        base[name.replace("_", " ")] = rows
    return files.Found(base)


def approval(name: str, subject: str, expires: str | None, **more: str) -> dict[str, Any]:
    found: dict[str, Any] = {
        "Name": name,
        "subject": subject,
        "authorizationType": "Software approval",
        "authorizingOfficial": "Pat Official",
        "issueDate": "2026-01-01",
        "reference": f"REF-{name}",
    }
    if expires:
        found["expirationDate"] = expires
    return {**found, **more}


def test_a_software_approval_of_no_version_or_with_no_expiration_date_is_a_finding() -> None:
    found = records(
        Authorization=[
            approval("A1", "Host 1", "2027-01-01"),
            approval("A2", "Viewer 2.1", None),
        ]
    )
    rules = [
        (f.name, f.rule) for f in check.findings(kit_model(), found) if f.type == "Authorization"
    ]
    assert ("A1", "software approval of no version") in rules
    assert ("A2", "software approval with no expiration date") in rules


def test_expiring_lists_the_lapsed_and_the_soon_soonest_first_with_their_baselines() -> None:
    found = records(
        Authorization=[
            approval("Lapsed", "Viewer 2.1", "2026-11-01"),
            approval("Soon", "Agent 5.8", "2026-12-05"),
            approval("Later", "Agent 6.0", "2027-06-03"),
        ]
    )
    rows = approvals.expiring(kit_model(), found, TODAY, 30)
    assert [(r.version, r.days_left) for r in rows] == [("Viewer 2.1", -14), ("Agent 5.8", 20)]
    assert rows[0].software == "Viewer" and rows[0].vendor == "Vendor One"
    assert rows[1].vendor == "Program Office"
    assert rows[0].baselines == ("Q4 baseline",) and rows[0].reference == "REF-Lapsed"


def test_an_approval_with_no_expiration_date_is_left_out_and_the_later_of_two_is_read() -> None:
    found = records(
        Authorization=[
            approval("Open", "Viewer 2.1", None),
            approval("First", "Agent 5.8", "2026-11-20"),
            approval("Renewed", "Agent 5.8", "2027-11-20"),
        ]
    )
    assert approvals.expiring(kit_model(), found, TODAY, 30) == []


def test_missing_names_each_baseline_version_with_no_approval_that_stands() -> None:
    found = records(
        Authorization=[
            approval("Viewer ok", "Viewer 2.1", "2027-11-20"),
            approval("Agent lapsed", "Agent 5.8", "2026-10-01"),
            approval("Agent ended", "Agent 6.0", "2027-11-20", authorizationStatus="Expired"),
        ]
    )
    missing = approvals.missing(kit_model(), found, TODAY)
    assert [(m.version, m.baselines) for m in missing] == [
        ("Agent 5.8", ("Q4 baseline",)),
        ("Agent 6.0", ("Q4 baseline",)),
    ]


def started(tmp_path: Path) -> Path:
    folder = tmp_path / "workspace"
    arguments = ["start", str(folder), "--model", str(KIT_MODEL)]
    arguments += ["--name", "local", "--network", "unclassified"]
    assert cli.main([*arguments, "--server", "127.0.0.1", "--database", "CM"]) == 0
    return folder


def test_the_command_exits_1_with_a_row_0_with_none_and_2_on_a_bad_window(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    workspace = ["--workspace", str(folder), "records", "approvals"]
    assert cli.main([*workspace, "--expiring", "30", "--today", "2026-11-15"]) == 0
    capsys.readouterr()
    data = folder / "model" / "data"
    (data / "authorization.json").write_text(
        json.dumps(
            [
                {
                    "Name": "Soon",
                    "subject": "Agent 5.8",
                    "authorizationType": "Software approval",
                    "authorizingOfficial": "Pat Official",
                    "issueDate": "2026-01-01",
                    "expirationDate": "2026-12-05",
                    "reference": "REF-1",
                },
            ]
        )
    )
    for name, rows in (
        ("software", [{"Name": "Agent"}]),
        ("version", [{"Name": "Agent 5.8", "of": "Agent", "versionNumber": "5.8"}]),
        ("actual-person", [{"Name": "Pat Official"}]),
    ):
        path = data / f"{name}.json"
        held = json.loads(path.read_text()) if path.exists() else []
        path.write_text(json.dumps(held + rows))
    as_json = ["--workspace", str(folder), "--json", "records", "approvals"]
    assert cli.main([*as_json, "--expiring", "30", "--today", "2026-11-15"]) == 1
    printed = json.loads(capsys.readouterr().out)
    assert printed["expiring"][0]["version"] == "Agent 5.8"
    assert printed["expiring"][0]["days_left"] == 20
    assert cli.main([*workspace, "--expiring", "soon"]) == 2
