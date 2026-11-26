import hashlib
import json
import re
from pathlib import Path

import pytest

from cmkit.errors import Failure
from cmkit.record import export as record_export
from cmkit.store import store
from cmkit.warehouse import export

TYPES = ["work_item", "work_item_state", "install"]


def written(folder: Path) -> Path:
    """Return the folder of an export the kit writes from a store with one row of each type."""
    store.create(folder)
    with store.connect(folder) as db:
        db.execute(
            "insert into work_item (id, rev, type, title, state, parent_id, created, changed)"
            " values (7, 1, 'Feature', 'First', 'New', null, 'a', 'b')"
        )
        db.execute(
            "insert into work_item_state (work_item_id, rev, state, changed_by, changed_at)"
            " values (7, 1, 'New', 'Kel', '2026-10-01T09:00:00Z')"
        )
        db.commit()
    out = folder / "records"
    record_export.write(folder, out, TYPES, "Demo", "south")
    return out


def test_a_folder_with_no_manifest_is_refused_naming_the_path(tmp_path: Path) -> None:
    with pytest.raises(Failure, match=f"No manifest: {re.escape(str(tmp_path / 'manifest.json'))}"):
        export.read(tmp_path)


@pytest.mark.parametrize("text", ["not json", '{"workspace": "Demo"}', "[]"])
def test_a_manifest_that_is_not_json_or_lists_no_files_is_refused_naming_it(
    tmp_path: Path, text: str
) -> None:
    (tmp_path / "manifest.json").write_text(text)
    with pytest.raises(Failure, match="^manifest.json: "):
        export.read(tmp_path)


def edit_manifest(folder: Path, change: object) -> None:
    path = folder / "manifest.json"
    manifest = json.loads(path.read_text())
    change(manifest)  # type: ignore[operator]
    path.write_text(json.dumps(manifest))


@pytest.mark.parametrize("missing", TYPES)
def test_a_manifest_that_lists_no_type_the_load_reads_is_refused_naming_its_export(
    tmp_path: Path, missing: str
) -> None:
    out = written(tmp_path)
    edit_manifest(out, lambda m: m.update(files=[f for f in m["files"] if f["type"] != missing]))
    with pytest.raises(Failure, match=f"cm record export --type {missing}"):
        export.read(out)


def test_a_file_the_manifest_lists_and_the_folder_lacks_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    out = written(tmp_path)
    (out / "install.csv").unlink()
    with pytest.raises(
        Failure, match="^install.csv: the manifest lists it and the folder lacks it"
    ):
        export.read(out)


def test_a_file_whose_size_differs_from_the_manifest_is_refused_naming_it(tmp_path: Path) -> None:
    out = written(tmp_path)
    path = out / "work_item.csv"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(Failure, match="^work_item.csv: its size differs from the manifest"):
        export.read(out)


def test_a_file_whose_hash_differs_from_the_manifest_is_refused_naming_it(tmp_path: Path) -> None:
    out = written(tmp_path)
    path = out / "work_item_state.csv"
    path.write_bytes(path.read_bytes().replace(b"Kel", b"Pam"))
    with pytest.raises(Failure, match="^work_item_state.csv: its hash differs from the manifest"):
        export.read(out)


def stated_rows(folder: Path, type_name: str, change: int) -> None:
    def adjust(manifest: dict[str, list[dict[str, object]]]) -> None:
        entry = next(f for f in manifest["files"] if f["type"] == type_name)
        entry["rows"] = int(str(entry["rows"])) + change

    edit_manifest(folder, adjust)


@pytest.mark.parametrize("change", [-1, 1])
def test_a_file_with_a_row_more_or_fewer_than_the_manifest_states_is_refused(
    tmp_path: Path, change: int
) -> None:
    out = written(tmp_path)
    stated_rows(out, "work_item", change)
    with pytest.raises(Failure, match="^work_item.csv: has 1 rows and the manifest states"):
        export.read(out)


def test_a_file_with_the_rows_the_manifest_states_loads(tmp_path: Path) -> None:
    out = written(tmp_path)
    stated_rows(out, "work_item", 0)
    assert len(export.read(out).records["work_item"]) == 1


def rewritten(folder: Path, name: str, old: bytes, new: bytes) -> None:
    """Change a file and its manifest entry together, so only the change itself differs."""
    path = folder / name
    data = path.read_bytes().replace(old, new)
    path.write_bytes(data)

    def adjust(manifest: dict[str, list[dict[str, object]]]) -> None:
        entry = next(f for f in manifest["files"] if f["file"] == name)
        entry.update(size=len(data), sha256=hashlib.sha256(data).hexdigest())

    edit_manifest(folder, adjust)


def test_a_file_whose_header_lacks_a_field_the_load_reads_is_refused_naming_both(
    tmp_path: Path,
) -> None:
    out = written(tmp_path)
    rewritten(out, "work_item.csv", b"id,rev,type", b"id,revision,type")
    with pytest.raises(Failure, match="^work_item.csv: lacks the field rev"):
        export.read(out)


def test_the_load_reads_the_export_by_the_names_the_record_types_give() -> None:
    from cmkit.store import types

    assert export.MANIFEST == record_export.MANIFEST
    for type_name, fields in export.WANTED.items():
        assert set(fields) <= {f.name for f in types.by_name(type_name).fields}, type_name


def test_the_record_types_the_manifest_lists_and_the_load_does_not_read_are_named(
    tmp_path: Path,
) -> None:
    out = written(tmp_path)
    assert export.read(out).not_loaded == []
    record_export.write(tmp_path, out, [*TYPES, "gate_run", "commit"], "Demo", "south")
    assert export.read(out).not_loaded == ["commit", "gate_run"]


def test_the_export_is_named_by_its_workspace_and_time_and_an_empty_field_is_no_value(
    tmp_path: Path,
) -> None:
    found = export.read(written(tmp_path))
    manifest = json.loads((tmp_path / "records" / "manifest.json").read_text())
    assert found.run == f"Demo {manifest['exported_at']}"
    (work_item,) = found.records["work_item"]
    assert (work_item["id"], work_item["parent_id"]) == ("7", None)


def test_an_export_the_kit_wrote_loads_with_no_refusal(tmp_path: Path) -> None:
    found = export.read(written(tmp_path))
    assert [len(found.records[t]) for t in TYPES] == [1, 1, 0]


def test_an_export_file_with_no_lines_is_refused_naming_it_and_the_field_it_lacks(
    tmp_path: Path,
) -> None:
    out = written(tmp_path)
    rewritten(out, "install.csv", (out / "install.csv").read_bytes(), b"")
    with pytest.raises(Failure, match=r"^install\.csv: lacks the field id$"):
        export.read(out)


def test_a_work_item_file_whose_header_lacks_the_parent_is_refused_naming_both(
    tmp_path: Path,
) -> None:
    out = written(tmp_path)
    rewritten(out, "work_item.csv", b",parent_id,", b",parent,")
    with pytest.raises(Failure, match=r"^work_item\.csv: lacks the field parent_id$"):
        export.read(out)


def test_the_exports_network_is_the_one_its_manifest_states(tmp_path: Path) -> None:
    out = written(tmp_path)
    assert export.read(out).network == "south"
    edit_manifest(out, lambda m: m.update(network="north"))
    assert export.read(out).network == "north"


def test_an_export_whose_manifest_names_no_network_has_none(tmp_path: Path) -> None:
    out = written(tmp_path)
    edit_manifest(out, lambda m: m.pop("network"))
    assert export.read(out).network == ""
