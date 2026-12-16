"""The kit's records schema in the CM database, and the numbered migrations that make it.

ADR 0001 makes the CM database the one system of record. The kit's decisions and loaded facts
live in the schema `records`, beside the CMDB's `cm` and the warehouse's `wh`. Each change to
the schema is a numbered migration below, applied by `cm database upgrade`.
"""

from kitcore.schema_migrations import SchemaMigration, checked

SCHEMA = "records"
KIT = "cm-kit"

MIGRATIONS: tuple[SchemaMigration, ...] = checked(
    [
        # The schema and its migration table alone; the records' tables follow, module by
        # module, as Phase 9 of the restructure moves each module out of record.db.
        SchemaMigration(1, "records schema"),
    ]
)
