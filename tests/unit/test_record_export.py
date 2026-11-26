import csv
import hashlib
import json
from pathlib import Path

import pytest

from cmkit.record import export
from cmkit.store import store, types


def stocked(folder: Path) -> Path:
    store.create(folder)
    with store.connect(folder) as db:
        db.execute(
            "insert into work_item (id, rev, type, title, state, parent_id, created, changed)"
            " values (7, 2, 'Feature', 'Second, with a comma', 'Approved', null, 'a', 'c')"
        )
        db.execute(
            "insert into work_item (id, rev, type, title, state, parent_id, created, changed)"
            " values (7, 1, 'Feature', 'First', 'New', 3, 'a', 'b')"
        )
        db.commit()
    return folder


def read(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.reader(handle))


def test_a_file_per_type_with_its_fields_and_its_rows_by_key(tmp_path: Path) -> None:
    out = tmp_path / "out"
    export.write(stocked(tmp_path), out, [], "Demo", "high")
    assert sorted(p.name for p in out.glob("*.csv")) == sorted(
        f"{t.name}.csv" for t in types.RECORD_TYPES if t.exported
    )
    rows = read(out / "work_item.csv")
    fields = next(t for t in types.RECORD_TYPES if t.name == "work_item").fields
    assert rows[0] == [f.name for f in fields]
    assert rows[1] == ["7", "1", "Feature", "First", "New", "3", "a", "b", *[""] * 11]
    assert rows[2] == [
        "7",
        "2",
        "Feature",
        "Second, with a comma",
        "Approved",
        "",
        "a",
        "c",
        *[""] * 11,
    ]
    assert read(out / "install.csv") == [[f.name for f in types.by_name("install").fields]]


def test_the_types_named_limit_the_files(tmp_path: Path) -> None:
    out = tmp_path / "out"
    export.write(stocked(tmp_path), out, ["work_item", "install"], "Demo", "high")
    assert sorted(p.name for p in out.iterdir()) == [
        "install.csv",
        "manifest.json",
        "work_item.csv",
    ]


def test_a_name_that_is_no_record_type_is_refused(tmp_path: Path) -> None:
    with pytest.raises(export.Refused, match="Not a record type: nothing"):
        export.write(stocked(tmp_path), tmp_path / "out", ["work_item", "nothing"], "Demo", "high")


def test_the_manifest_states_each_files_rows_size_and_hash(tmp_path: Path) -> None:
    out = tmp_path / "out"
    export.write(stocked(tmp_path), out, ["work_item", "install"], "Demo", "high")
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert (manifest["workspace"], manifest["network"]) == ("Demo", "high")
    assert manifest["exported_at"].endswith("Z")
    by_type = {f["type"]: f for f in manifest["files"]}
    assert set(by_type) == {"work_item", "install"}
    entry = by_type["work_item"]
    data = (out / "work_item.csv").read_bytes()
    assert entry["file"] == "work_item.csv"
    assert entry["fields"] == [f.name for f in types.by_name("work_item").fields]
    assert (entry["rows"], entry["size"]) == (2, len(data))
    assert entry["sha256"] == hashlib.sha256(data).hexdigest()
    assert by_type["install"]["rows"] == 0


def test_a_second_export_writes_the_same_bytes(tmp_path: Path) -> None:
    out = tmp_path / "out"
    export.write(stocked(tmp_path), out, [], "Demo", "high")
    first = {p.name: p.read_bytes() for p in out.glob("*.csv")}
    export.write(tmp_path, out, [], "Demo", "high")
    assert {p.name: p.read_bytes() for p in out.glob("*.csv")} == first


def test_an_earlier_export_s_file_this_one_does_not_write_is_removed(tmp_path: Path) -> None:
    out = tmp_path / "out"
    export.write(stocked(tmp_path), out, [], "Demo", "high")
    export.write(tmp_path, out, ["install"], "Demo", "high")
    assert sorted(p.name for p in out.iterdir()) == ["install.csv", "manifest.json"]


def test_a_folder_with_another_file_is_refused_and_kept(tmp_path: Path) -> None:
    out = tmp_path / "out"
    export.write(stocked(tmp_path), out, ["install"], "Demo", "high")
    (out / "notes.txt").write_text("mine")
    with pytest.raises(
        export.Refused, match="has notes.txt, which no export wrote; move it out of the folder"
    ):
        export.write(tmp_path, out, [], "Demo", "high")
    assert (out / "notes.txt").read_text() == "mine"


def test_a_record_type_s_file_no_export_wrote_is_refused_and_kept(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / "commit.csv").write_text("mine")
    with pytest.raises(
        export.Refused, match="has commit.csv, which no export wrote; move it out of the folder"
    ):
        export.write(stocked(tmp_path), out, ["install"], "Demo", "high")
    assert (out / "commit.csv").read_text() == "mine"


def test_a_manifest_no_export_wrote_is_refused_and_kept(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / "manifest.json").write_text('{"items": []}')
    with pytest.raises(
        export.Refused, match="has manifest.json, which no export wrote; move it out of the folder"
    ):
        export.write(stocked(tmp_path), out, ["install"], "Demo", "high")
    assert (out / "manifest.json").read_text() == '{"items": []}'


def test_a_folder_is_not_made_when_there_is_no_store(tmp_path: Path) -> None:
    out = tmp_path / "out"
    with pytest.raises(store.NoStore):
        export.write(tmp_path, out, ["install"], "Demo", "high")
    assert not out.exists()


def test_a_name_in_the_manifest_that_leaves_the_folder_is_not_the_export_s(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (tmp_path / "x.csv").write_text("mine")
    files = [{"file": "../x.csv"}, {"file": "..\\\\x.csv"}, {"file": "sub/x.csv"}]
    (out / "manifest.json").write_text(json.dumps({"files": files}))
    export.write(stocked(tmp_path), out, ["install"], "Demo", "high")
    assert (tmp_path / "x.csv").read_text() == "mine"


def test_a_folder_inside_the_export_s_folder_is_refused_and_kept(tmp_path: Path) -> None:
    out = tmp_path / "out"
    (out / "sub").mkdir(parents=True)
    with pytest.raises(
        export.Refused, match="has sub, which no export wrote; move it out of the folder"
    ):
        export.write(stocked(tmp_path), out, ["install"], "Demo", "high")
    assert (out / "sub").is_dir()


def test_a_link_named_like_the_export_s_file_is_refused_and_its_target_kept(tmp_path: Path) -> None:
    out = tmp_path / "out"
    export.write(stocked(tmp_path), out, ["install"], "Demo", "high")
    target = tmp_path / "elsewhere.txt"
    target.write_text("mine")
    (out / "install.csv").unlink()
    try:
        (out / "install.csv").symlink_to(target)
    except OSError:
        pytest.skip("Windows makes a symbolic link only in Developer Mode or for an administrator")
    with pytest.raises(export.Refused, match="has install.csv, which no export wrote"):
        export.write(tmp_path, out, ["install"], "Demo", "high")
    assert target.read_text() == "mine"


def test_the_export_carries_each_revisions_values_the_states_and_the_iterations(
    tmp_path: Path,
) -> None:
    folder = stocked(tmp_path)
    with store.connect(folder) as db:
        db.execute(
            "update work_item set area_path = 'P\\Team A', story_points = 2.5,"
            " severity = '2 - High', state_category = 'Proposed' where rev = 2"
        )
        db.execute("insert into work_item_state_category values ('Bug', 'Resolved', 'Resolved')")
        db.execute("insert into iteration values ('P\\Iteration 1', '2026-10-05', '2026-10-16')")
        db.commit()
    out = tmp_path / "out"
    export.write(folder, out, [], "Demo", "north")
    items = read(out / "work_item.csv")
    second = dict(zip(items[0], items[2], strict=True))
    assert (second["area_path"], second["story_points"], second["severity"]) == (
        "P\\Team A",
        "2.5",
        "2 - High",
    )
    assert second["state_category"] == "Proposed"
    assert read(out / "work_item_state_category.csv")[1] == ["Bug", "Resolved", "Resolved"]
    assert read(out / "iteration.csv")[1] == ["P\\Iteration 1", "2026-10-05", "2026-10-16"]


def test_an_export_with_no_type_named_leaves_out_the_accounts_and_their_groups(
    tmp_path: Path,
) -> None:
    out = tmp_path / "out"
    written = export.write(stocked(tmp_path), out, [], "Demo", "high")
    assert not (out / "account.csv").exists() and not (out / "group_member.csv").exists()
    assert {"account", "group_member"}.isdisjoint(w.type for w in written)
    listed = {e["type"] for e in json.loads((out / "manifest.json").read_text())["files"]}
    assert {"account", "group_member"}.isdisjoint(listed)


def test_the_accounts_and_their_groups_are_written_where_a_type_names_them(
    tmp_path: Path,
) -> None:
    out = tmp_path / "out"
    folder = stocked(tmp_path)
    with store.connect(folder) as db:
        db.execute("insert into account values ('EXAMPLE\\ana.diaz', 'Ana Diaz')")
        db.execute("insert into group_member values ('Readers', 'EXAMPLE\\ana.diaz')")
        db.commit()
    export.write(folder, out, ["account", "group_member", "work_item"], "Demo", "high")
    assert sorted(p.name for p in out.glob("*.csv")) == [
        "account.csv",
        "group_member.csv",
        "work_item.csv",
    ]
    assert read(out / "account.csv")[1] == ["EXAMPLE\\ana.diaz", "Ana Diaz"]


def test_the_account_types_alone_are_kept_out_of_an_export_that_names_no_type() -> None:
    assert [t.name for t in types.RECORD_TYPES if not t.exported] == ["account", "group_member"]


def test_the_warehouse_load_reads_no_file_of_a_type_the_export_leaves_out() -> None:
    from cmkit.warehouse import export as warehouse_export

    read_types = {*warehouse_export.WANTED, *warehouse_export.OPTIONAL}
    assert [t.name for t in types.RECORD_TYPES if not t.exported and t.name in read_types] == []
