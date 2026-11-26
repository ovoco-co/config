from pathlib import Path

from cmdbkit.workbooks import provenance


def test_each_record_s_source_is_added_to_what_the_file_held_and_a_new_one_replaces_it() -> None:
    held = {"Kestrel": "old.xlsx, row 2", "Egret": "Products.xlsx, row 3"}
    assert provenance.updated(held, {"Kestrel": "Products.xlsx, row 2", "Merlin": "row 9"}) == {
        "Egret": "Products.xlsx, row 3",
        "Merlin": "row 9",
        "Kestrel": "Products.xlsx, row 2",
    }


def test_the_file_is_read_as_empty_when_absent_and_written_in_name_order(tmp_path: Path) -> None:
    assert provenance.held(tmp_path, "Product") == {}
    path = provenance.write(tmp_path, "Product", {"Kestrel": "a", "Egret": "b"})
    assert path == tmp_path / "provenance" / "product.json"
    assert provenance.held(tmp_path, "Product") == {"Egret": "b", "Kestrel": "a"}
    assert path.read_text().index("Egret") < path.read_text().index("Kestrel")
