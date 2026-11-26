from pathlib import Path
from typing import Any

from cmdbkit import model
from cmdbkit.records.held import Held
from cmdbkit.sets import rebuild, reconcile, remove
from cmdbkit.tables import plan
from cmdbkit.tables.listing import Listed, Listing

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Part": {
        "status": {"type": 1, "referenceType": "Status", "required": True},
        "parent": {"type": 1, "referenceType": "Part"},
        "places": {"type": 1, "referenceType": ["Status", "Site"], "max": -1},
    },
    "Status": {},
    "Site": {},
}
MODEL = model.Model(Path("."), [{"name": n} for n in ATTRIBUTES], ATTRIBUTES)


def test_the_removal_deletes_links_clears_references_then_rows_in_reverse_load_order() -> None:
    held = Held(ids={"part": {"P1": 1, "P2": 2}, "status": {"Old": 7}, "site": {}})
    found = remove.statements(MODEL, plan.plan(MODEL), held, {"part": ["P2"], "status": ["Old"]})
    assert found == [
        ("DELETE FROM [cm].[part__places] WHERE [source_id] IN (%s);", (2,)),
        ("DELETE FROM [cm].[part__places] WHERE [status_id] IN (%s);", (7,)),
        ("UPDATE [cm].[part] SET [parent_id] = NULL WHERE [id] IN (%s);", (2,)),
        ("DELETE FROM [cm].[part] WHERE [id] IN (%s);", (2,)),
        ("DELETE FROM [cm].[status] WHERE [id] IN (%s);", (7,)),
    ]


def test_many_ids_are_removed_in_batches_the_server_takes() -> None:
    names = [f"P{i}" for i in range(2500)]
    held = Held(ids={"part": {n: i for i, n in enumerate(names)}, "status": {}, "site": {}})
    deletes = [
        s
        for s in remove.statements(MODEL, plan.plan(MODEL), held, {"part": names})
        if s[0].startswith("DELETE FROM [cm].[part] ")
    ]
    assert [len(values) for _, values in deletes] == [1000, 1000, 500]


def test_a_type_whose_counts_differ_is_named_with_both_counts() -> None:
    assert reconcile.differences(
        {"Part": 3, "Site": 1, "Status": 0}, {"Part": 3, "Site": 2, "Status": 0}
    ) == [("Site", 1, 2)]


def test_the_backup_names_the_file_with_checksum_and_the_verify_reads_it() -> None:
    path, backup, verify = rebuild.backup_statements("CM", "D:\\Backups", "20261014T220000", "\\")
    assert path == "D:\\Backups\\CM_20261014T220000.bak"
    assert backup == (
        "BACKUP DATABASE [CM] TO DISK = N'D:\\Backups\\CM_20261014T220000.bak' WITH INIT, CHECKSUM;"
    )
    assert verify == (
        "RESTORE VERIFYONLY FROM DISK = N'D:\\Backups\\CM_20261014T220000.bak' WITH CHECKSUM;"
    )


def test_the_drop_removes_every_key_of_the_schema_before_any_table() -> None:
    listing = Listing(
        {"cm"},
        {
            "part": Listed(keys={"fk_part__status"}),
            "status": Listed(),
            "part__places": Listed(keys={"fk_x"}),
        },
    )
    found = rebuild.drop_statements(listing)
    assert found[:2] == [
        "ALTER TABLE [cm].[part] DROP CONSTRAINT [fk_part__status];",
        "ALTER TABLE [cm].[part__places] DROP CONSTRAINT [fk_x];",
    ]
    assert sorted(found[2:]) == [
        "DROP TABLE [cm].[part];",
        "DROP TABLE [cm].[part__places];",
        "DROP TABLE [cm].[status];",
    ]
