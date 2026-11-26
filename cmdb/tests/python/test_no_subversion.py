"""The kit holds nothing for Subversion: the conversion to Git is a script outside it."""

import dataclasses
import json
from pathlib import Path

from cmdbkit.exchange import commands, sheets

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "schema" / "uaf"
DATA = MODEL / "data"


def _records(file: str) -> list[dict[str, object]]:
    path = DATA / file
    return json.loads(path.read_text()) if path.exists() else []


def test_the_exchange_writes_no_people_sheet_and_no_sheet_is_optional() -> None:
    assert not hasattr(sheets, "people")
    assert "people.csv" not in {writer({}).file for writer in commands.WRITERS}
    assert "optional" not in {f.name for f in dataclasses.fields(sheets.Sheet)}


def test_the_model_has_no_repository_kind_and_no_kind_or_uuid() -> None:
    structure = json.loads((MODEL / "schema-structure.json").read_text())
    attributes = json.loads((MODEL / "schema-attributes.json").read_text())
    assert [t["name"] for t in structure if t["name"] == "Repository Kind"] == []
    assert "Repository Kind" not in attributes
    assert {"kind", "uuid"} & set(attributes["Repository"]) == set()


def test_the_model_names_subversion_nowhere() -> None:
    for file in ("schema-structure.json", "schema-attributes.json"):
        assert "subversion" not in (MODEL / file).read_text().casefold(), file


def test_the_sample_records_hold_nothing_for_subversion() -> None:
    assert not (DATA / "repository-kind.json").exists()
    named = [
        ("account-type.json", "Subversion"),
        ("account-access.json", "aabernathy on Subversion"),
        ("account-access.json", "bbellweather on Subversion"),
        ("repository.json", "PLN/pln"),
        ("controlled-branch.json", "PLN/pln branches/7.0.5"),
        ("actual-person.json", "Dev One"),
        ("actual-person.json", "Dev Two"),
        ("actual-post.json", "Software Engineer-Developer (Dev One)"),
        ("actual-post.json", "Software Engineer-Developer (Dev Two)"),
        ("fills-post.json", "Dev One in Software Engineer-Developer (Dev One)"),
        ("fills-post.json", "Dev Two in Software Engineer-Developer (Dev Two)"),
        ("actual-responsibility.json", "Software Engineer-Developer, Dev One"),
        ("actual-responsibility.json", "Software Engineer-Developer, Dev Two"),
        ("release.json", "PLN 5.0.5.1"),
        ("release.json", "PLN 5.0.5.2"),
    ]
    assert [(f, n) for f, n in named if n in {r["Name"] for r in _records(f)}] == []
    left = [p.name for p in DATA.glob("*.json") if "subversion" in p.read_text().casefold()]
    assert left == []
