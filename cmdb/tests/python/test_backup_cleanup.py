from pathlib import Path

from backups import remove_backups


def test_a_test_s_backups_are_deleted_from_the_test_area_and_nothing_else(tmp_path: Path) -> None:
    for name in ("cmdbkit_sets_ab12_20261123T101500.bak", "cmdbkit_sets_ab12_20261123T101600.bak"):
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "cmdbkit_sets_cd34_20261123T101500.bak").write_bytes(b"")
    (tmp_path / "CM_20261014T220000.bak").write_bytes(b"")
    remove_backups(tmp_path, "cmdbkit_sets_ab12")
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "CM_20261014T220000.bak",
        "cmdbkit_sets_cd34_20261123T101500.bak",
    ]
