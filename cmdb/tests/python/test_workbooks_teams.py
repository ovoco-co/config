import json
from pathlib import Path

from cmdbkit import model
from cmdbkit.workbooks import teams

ROOT = Path(__file__).resolve().parents[2]


def test_a_type_s_team_is_its_own_then_its_branch_s_then_the_default(tmp_path: Path) -> None:
    structure = [
        {"name": "Product CMDB"},
        {"name": "Part", "parent": "Product CMDB"},
        {"name": "Build", "parent": "Part"},
        {"name": "Lookup Types"},
        {"name": "Status", "parent": "Lookup Types"},
        {"name": "Directory"},
        {"name": "Person", "parent": "Directory"},
    ]
    attributes = {"Part": {}, "Build": {}, "Status": {}, "Person": {}}
    (tmp_path / "collection-owners.json").write_text(
        json.dumps(
            {
                "default": "Configuration Management",
                "byBranch": {"Product CMDB": "Systems Engineering"},
                "byType": {"Build": "Software Development"},
            }
        )
    )
    found = teams.load(model.Model(tmp_path, structure, attributes))
    assert found.team_of("Build") == "Software Development"
    assert found.team_of("Part") == "Systems Engineering"
    assert found.team_of("Person") == "Configuration Management"
    assert found.is_lookup("Status") and not found.is_lookup("Part")
    assert found.types_of("Systems Engineering") == ["Part"]


def test_the_teams_of_schema_uaf_keep_every_type() -> None:
    found_model = model.load(ROOT / "schema" / "uaf")
    found = teams.load(found_model)
    kept = [t for team in found.teams() for t in found.types_of(team)]
    assert sorted(kept) == sorted(found_model.types())
