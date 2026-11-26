import json
from pathlib import Path

from cmdbkit import model, settings
from cmdbkit.records import files

ROOT = Path(__file__).resolve().parents[2]
KIT_MODEL = ROOT / "schema" / "uaf"


def small_model(tmp_path: Path) -> model.Model:
    structure = [{"name": "Product Status"}, {"name": "Product Component"}]
    attributes = {"Product Status": {}, "Product Component": {"note": {"type": 0}}}
    return model.Model(tmp_path, structure, attributes)


def write(folder: Path, name: str, content: object) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(content), encoding="utf-8")


def test_a_type_s_file_is_its_name_in_lower_case_with_hyphens() -> None:
    assert files.file_of("Product Component") == "product-component.json"
    assert files.file_of("SS Document/Part-List") == "ss-document-part-list.json"
    assert files.file_of("CDRL") == "cdrl.json"


def test_a_type_with_no_file_has_no_records(tmp_path: Path) -> None:
    write(tmp_path, "product-status.json", [{"Name": "Active"}])
    found = files.read(small_model(tmp_path), tmp_path)
    assert found.records["Product Component"] == []
    assert found.records["Product Status"] == [{"Name": "Active"}]
    assert found.findings == []


def test_the_types_of_schema_uaf_with_no_file_read_as_none() -> None:
    found = files.read(model.load(KIT_MODEL), KIT_MODEL / "data")
    assert found.records["Import Run"] == []
    assert found.count == sum(
        len(json.loads(p.read_text())) for p in (KIT_MODEL / "data").glob("*.json")
    )
    assert found.findings == []


def test_a_file_that_is_not_a_list_or_a_record_not_an_object_is_not_a_list(tmp_path: Path) -> None:
    write(tmp_path, "product-status.json", {"Name": "Active"})
    write(tmp_path, "product-component.json", [{"Name": "Ok"}, "Loose"])
    found = files.read(small_model(tmp_path), tmp_path)
    assert [(f.type, f.rule) for f in found.findings] == [
        ("Product Status", "not-a-list"),
        ("Product Component", "not-a-list"),
    ]
    assert found.records["Product Component"] == [{"Name": "Ok"}]


def test_a_file_named_for_no_type_is_no_type(tmp_path: Path) -> None:
    write(tmp_path, "product-colour.json", [])
    found = files.read(small_model(tmp_path), tmp_path)
    assert [(f.name, f.rule) for f in found.findings] == [("product-colour.json", "no-type")]


def test_the_data_folder_is_model_data_or_data_under_the_model(tmp_path: Path) -> None:
    (tmp_path / "model" / "data").mkdir(parents=True)
    text = (
        '[workspace]\nname = "T"\nnetwork = "unclassified"\n[database]\nserver = "s"\n'
        'name = "D"\n[model]\nfolder = "model"\n'
    )
    (tmp_path / "settings.toml").write_text(text)
    assert settings.load(tmp_path).data_folder == tmp_path / "model" / "data"
    (tmp_path / "records").mkdir()
    (tmp_path / "settings.toml").write_text(text + 'data = "records"\n')
    assert settings.load(tmp_path).data_folder == tmp_path / "records"


def test_a_working_set_s_manifest_is_not_read_as_a_data_file(tmp_path: Path) -> None:
    write(tmp_path, "manifest.json", {"database": "D"})
    assert files.read(small_model(tmp_path), tmp_path).findings == []
