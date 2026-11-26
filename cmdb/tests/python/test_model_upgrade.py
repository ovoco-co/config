"""`cmdb model upgrade` takes a workspace's model to the kit's, keeping its records."""

import json
import shutil
from pathlib import Path

from toml_text import toml_string

from cmdbkit import cli, model_upgrade

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "schema" / "uaf"


def earlier(folder: Path) -> Path:
    """Return a workspace's model folder as an earlier kit left it: no Acceptance, no Decision
    Origin list, no Proposed outcome, and a record of the team's own."""
    model = folder / "model"
    model.mkdir(parents=True)
    for name in model_upgrade.MODEL_FILES:
        shutil.copy(KIT / name, model / name)
    shutil.copytree(KIT / "data", model / "data")
    structure = json.loads((model / "schema-structure.json").read_text())
    attributes = json.loads((model / "schema-attributes.json").read_text())
    for gone in ("Acceptance", "Decision Origin"):
        structure = [t for t in structure if t["name"] != gone]
        attributes.pop(gone)
        (model / "data" / f"{gone.lower().replace(' ', '-')}.json").unlink()
    for type_name in attributes:
        for attribute in [
            a
            for a, d in attributes[type_name].items()
            if d.get("referenceType")
            in (
                "Acceptance",
                "Decision Origin",
            )
        ]:
            del attributes[type_name][attribute]
    (model / "schema-structure.json").write_text(json.dumps(structure, indent=2))
    (model / "schema-attributes.json").write_text(json.dumps(attributes, indent=2))
    outcomes = model / "data" / "board-decision-outcome.json"
    held = [r for r in json.loads(outcomes.read_text()) if r["Name"] != "Proposed"]
    held.append({"Name": "Tabled", "description": "The team's own outcome"})
    outcomes.write_text(json.dumps(held, indent=2))
    people = model / "data" / "actual-person.json"
    people.write_text(json.dumps([{"Name": "Team Member"}]))
    return model


def test_the_upgrade_adds_the_kit_s_types_and_list_values_and_keeps_the_team_s(
    tmp_path: Path,
) -> None:
    model = earlier(tmp_path)
    planned = model_upgrade.planned(KIT, model)
    assert planned.lost == []
    assert {"Acceptance", "Decision Origin"} <= set(planned.types)
    assert planned.values["Board Decision Outcome"] == ["Proposed"]
    assert planned.values["Decision Origin"] == ["Recorded", "Moved"]
    model_upgrade.apply(planned, KIT, model)
    assert (model / "schema-structure.json").read_text() == (
        KIT / "schema-structure.json"
    ).read_text()
    outcomes = [
        r["Name"] for r in json.loads((model / "data" / "board-decision-outcome.json").read_text())
    ]
    assert "Proposed" in outcomes and "Tabled" in outcomes
    assert json.loads((model / "data" / "actual-person.json").read_text()) == [
        {"Name": "Team Member"}
    ]
    again = model_upgrade.planned(KIT, model)
    assert (again.types, again.attributes, again.values) == ([], [], {})


def test_a_type_or_attribute_the_kit_lacks_stops_the_upgrade(tmp_path: Path) -> None:
    model = earlier(tmp_path)
    attributes = json.loads((model / "schema-attributes.json").read_text())
    attributes["Board Decision"]["teamNote"] = {"type": 0, "description": "The team's own note."}
    (model / "schema-attributes.json").write_text(json.dumps(attributes))
    assert model_upgrade.planned(KIT, model).lost == ["Board Decision.teamNote"]


def workspace(folder: Path, model: Path) -> Path:
    (folder / "settings.toml").write_text(f"""
[workspace]
name = "local"
network = "unclassified"

[database]
server = "127.0.0.1"
port = 1
name = "CM"
user = "cmdbkit"

[model]
folder = {toml_string(model)}
""")
    return folder


def test_the_command_shows_the_plan_on_a_dry_run_and_upgrades_without_one(
    tmp_path: Path,
) -> None:
    model = earlier(tmp_path)
    folder = workspace(tmp_path, model)
    before = (model / "schema-structure.json").read_text()
    assert cli.main(["--workspace", str(folder), "model", "upgrade", "--dry-run"]) == 0
    assert (model / "schema-structure.json").read_text() == before
    assert cli.main(["--workspace", str(folder), "model", "upgrade"]) == 0
    assert cli.main(["--workspace", str(folder), "model", "check"]) == 0
    assert cli.main(["--workspace", str(folder), "model", "upgrade"]) == 0


def test_the_command_refuses_where_the_workspace_reads_the_kit_s_own_model(tmp_path: Path) -> None:
    folder = workspace(tmp_path, KIT)
    assert cli.main(["--workspace", str(folder), "model", "upgrade", "--dry-run"]) == 2


def test_the_command_refuses_naming_what_the_kit_lacks(tmp_path: Path) -> None:
    model = earlier(tmp_path)
    attributes = json.loads((model / "schema-attributes.json").read_text())
    attributes["Board Decision"]["teamNote"] = {"type": 0, "description": "The team's own note."}
    (model / "schema-attributes.json").write_text(json.dumps(attributes))
    folder = workspace(tmp_path, model)
    before = (model / "schema-attributes.json").read_text()
    assert cli.main(["--workspace", str(folder), "model", "upgrade"]) == 2
    assert (model / "schema-attributes.json").read_text() == before
