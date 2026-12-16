"""The kit's records schema in the CM database, and the numbered migrations that make it.

ADR 0001 makes the CM database the one system of record. The kit's decisions and loaded facts
live in the schema `records`, beside the CMDB's `cm` and the warehouse's `wh`. Each change to
the schema is a numbered migration below, applied by `cm database upgrade`.
"""

from importlib import resources

from kitcore.schema_migrations import SchemaMigration, checked

SCHEMA = "records"
KIT = "cm-kit"


def script(name: str) -> tuple[str, ...]:
    """Return a migration file's statements, the batches between its GO lines, comments left out.

    The files are in cmkit/database/migrations, shipped with the package, one per migration.
    """
    text = (resources.files("cmkit.database") / "migrations" / name).read_text(encoding="utf-8")
    batches: list[list[str]] = [[]]
    for line in text.splitlines():
        if line.strip().upper() == "GO":
            batches.append([])
        elif not line.lstrip().startswith("--"):
            batches[-1].append(line)
    return tuple(s for s in ("\n".join(b).strip() for b in batches) if s)


MIGRATIONS: tuple[SchemaMigration, ...] = checked(
    [
        # The schema and its migration table alone.
        SchemaMigration(1, "records schema"),
        SchemaMigration(2, "governance records", script("0002_governance_records.sql")),
        SchemaMigration(3, "release records", script("0003_release_records.sql")),
        SchemaMigration(4, "transfer records", script("0004_transfer_records.sql")),
        SchemaMigration(5, "excerpt records", script("0005_excerpt_records.sql")),
        SchemaMigration(6, "document checksums", script("0006_document_checksums.sql")),
        SchemaMigration(7, "work item facts", script("0007_work_item_facts.sql")),
        SchemaMigration(8, "code facts", script("0008_code_facts.sql")),
        SchemaMigration(9, "tag facts", script("0009_tag_facts.sql")),
        SchemaMigration(10, "more facts", script("0010_more_facts.sql")),
    ]
)
