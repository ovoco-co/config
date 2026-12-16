# The CMDB schema: how it works, what changed, and where it's going

Status: architect's record, 2026-12-15. It's taken from the code in
`packages/cmdb/src/cmdbkit/`. Related: ADR 0001 (SQL Server as the system of record),
`restructure-plan.md` (Phases 9 and the CMDB naming), and `review-2026-12.md`.

## What the CMDB is

The CMDB module (`cmdb-kit`, run as `cm cmdb`) keeps the configuration records of a program
in a SQL Server database, the **CM database**, under the schema `cm`. The records cover
capabilities, systems, software and versions, sites and fielded systems, people, posts,
organizations, contracts, documents, baselines, transfers and more. The types follow the
**UAF 1.3** domain metamodel: each type is a UAF element, a specialization of one, or an
extension, and its description says which.

## The model: the schema as data

The schema isn't written as SQL. It's **data**, the model, shipped in the package at
`cmdbkit/data/schema/uaf/` and copied into each workspace by `cm cmdb start`:

| File | What it holds |
| --- | --- |
| `schema-structure.json` | 268 entries, each a type or a branch, with its parent branch and description |
| `schema-attributes.json` | each type's attributes: a kind (text, number, flag or date), or a reference to one type or several, a description, and, where it applies, its place in the type's **identity** |
| `data/` | 251 files: the vocabularies (lists such as Readiness Kind or Security Level) and the sample records |
| `collection-owners.json` | the team that keeps each type, which the workbooks read |
| `attestation-cycles.json` | how often each team confirms its records |
| `uaf-names.json` | the UAF 1.3 names that `cm cmdb model check` holds the model to |
| `removed.json` | the types and attributes a release of the kit removed, by release (empty since phase 1b) |

`cm cmdb model check` checks the model's own consistency. `cm cmdb model describe` writes a
readable page of types. `cm cmdb model upgrade` brings a workspace's copy of the model up to
the kit's.

```mermaid
flowchart LR
    kit["The package's model<br/>cmdbkit/data/schema/uaf"] -- "cm cmdb start" --> ws["The workspace's model<br/>cmdb/model"]
    kit -- "cm cmdb model upgrade" --> ws
    ws -- "plan(model)" --> plan["Table plan<br/>tables, links, keys, indexes"]
    plan -- "cm cmdb tables check / script / apply" --> db[("CM database<br/>schema cm")]
    removed["removed.json"] -. "drops what a release removed" .-> db
```

## From the model to tables

`cmdbkit/tables/plan.py` turns the model into a table plan (`plan(model)`):
- **one table for each type** that has attributes, named from the type, such as
  `actual_resource_relationship`, with:
  - `id`, `name`, and the `created_at` and `updated_at` stamps;
  - one column for each single-valued attribute, `<attribute>_id` for a reference;
  - a foreign key for each reference;
  - a unique index on `name` (`ux_<table>__name`);
  - a unique index on the identity attributes (`ux_<table>__identity`), where the model gives
    an identity;
- **one link table for each many-valued reference**, `<type>__<attribute>`;
- **the attributes that map to no column**, listed as "unmapped", so the plan can refuse an
  unready model.

Every table, column, key and index is named, never left to SQL Server to name.

```mermaid
erDiagram
    actual_resource ||--o{ actual_resource_relationship : "from_id"
    actual_resource ||--o{ actual_resource_relationship : "to_id"
    relationship_kind ||--o{ actual_resource_relationship : "relationship_kind_id"
    actual_resource_relationship {
        int id PK
        nvarchar name "unique: ux_actual_resource_relationship__name"
        int from_id FK "identity"
        int to_id FK "identity"
        int relationship_kind_id FK "identity"
        datetime2 created_at
        datetime2 updated_at
    }
```

An example from the UAF model: Actual Resource Relationship's identity is its from, to and
kind, held by the unique index `ux_actual_resource_relationship__identity`.

## How the schema changes: state-based

The CMDB changes its schema by **comparing states**, not by numbered migrations:
- `cm cmdb tables plan` prints the tables the model needs;
- `cm cmdb tables script` writes the SQL the database lacks;
- `cm cmdb tables check` compares the model with the database;
- `cm cmdb tables apply` runs the difference: new tables, columns and indexes, then drops what
  a release removed, from `removed.json`.

That's the state-based approach, the one SQL Server's own SSDT and DACPAC take. Alembic
represents the other, migration-based approach. **The CMDB keeps the state-based approach, and
that's the right call here**: the model is data a CM lead may change in their workspace, such
as fitting it to a site in a trial, so there's no fixed list of steps for a numbered migration
to follow. The schema is whatever the model says.

**The kit's own records schema** (ADR 0001) is the opposite case. Its shape is fixed by the
kit's code and changes only with a release, so it uses **numbered migrations**, recorded in the
database and reviewed like code. Both live in the one CM database, each in its own schema.

## Where the records live: files, then the database

The CMDB has a deliberate lifecycle, and it keeps **one authority at a time**, as ADR 0001
requires:

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Files: cm cmdb start
    Files: Files are the master
    Files --> Files: trial, workbooks, records check, records load
    Files --> Database: cm cmdb cutover record
    Database: The database is the master
    Database --> Set: cm cmdb sets export
    Set: A working set, checked out
    Set --> Database: cm cmdb sets amend, if guard passes
    Database --> Files: cm cmdb cutover clear
```

1. **Before the cutover, the data files are the master.** Records are written as JSON files in
   the workspace: drafted from source files in a trial (`cm cmdb trial ...`), filled in through
   team workbooks (`cm cmdb workbooks write` and `read`), or edited by hand. They're checked
   with `cm cmdb records check` and loaded with `cm cmdb records load`.
2. **`cm cmdb cutover record` makes the database the master**, stored as a database property
   (`cm_cutover`) with the date and who recorded it.
3. **After the cutover, the files are working sets.**
   - `cm cmdb sets export` writes the database's records into a set, with a manifest.
   - `cm cmdb sets amend` brings the database to an edited set.
   - `cm cmdb sets reconcile` compares a set with the database.
   - The guard (`sets/guard.py`) refuses an amend when the database changed after the set was
     exported, or when there's no backup since the last write.

That's a check-out and check-in pattern: the database stays the one authority, and a set is a
short-lived copy that can only be checked back in whole and current. It's not the kind of
second authority `record.db` was, so it stays.

```mermaid
sequenceDiagram
    participant Lead as CM lead
    participant Kit as cm cmdb sets amend
    participant DB as CM database
    Lead->>Kit: amend from an edited working set
    Kit->>DB: read held rows, cutover, last write, last backup
    Kit->>Kit: changes: added, changed, renamed, removed
    Kit->>Kit: guard: set still current? backup since last write?
    alt the guard refuses
        Kit-->>Lead: refused, naming why
    else the guard passes
        Kit->>DB: one transaction: renames, values, references, links, removals, stamp
        Kit-->>Lead: counts of each change
    end
```

## What changed on 2026-12-15

| Change | Why | Where |
| --- | --- | --- |
| `cm cmdb adopt` removed | It moved CMDB workspaces from before 0.18.0, and no one runs one | phase 1b |
| `removed.json` emptied; the drop mechanism kept | Its history named removals no database ever had; future releases still need the mechanism | phase 1b |
| `tables apply` keeps a removed table the plan has again | It used to drop such a table, before the cutover even with rows | phase 5, `tables/removed.py` |
| A removal clears only the references the delete order needs | Clearing every optional reference made removed rows alike and broke the identity index | phase 5, `sets/remove.py` |
| A rename keeps its row | A record renamed in the files, or whose identity reappears under a new Name, is updated in place and keeps its id; it used to collide with the old row and roll back | phase 5, `records/changes.py` and `load.py` |
| The backup guard reads backup times in UTC by the offset in force when they ran, and ignores backups to `NUL` | The guard could pass a write as backed up when it wasn't | phase 5, `sets/guard.py` |
| A SQL login with no certificate line is refused; `certificate = "none"` accepts an unencrypted connection | The password crossed the network in the clear | phase 5, `kitcore/sqlserver.py` |
| The assistant rules ship as `assistant-rules.md` | As `agents.md`, coding assistants took them as rules for editing the kit itself | phase 5 |
| The model ships inside the package (`cmdbkit/data/schema/uaf`) | It used to be installed under `share/` and found by searching three places; CI now proves the wheel carries it | phase 4b |
| Integration tests against SQL Server 2022 | The whole UAF plan is made in an empty database and compared, and amends, renames and the backup guard run on a real server | `tests/integration/` |

## Where it's going

1. **The kit stops copying the CMDB (ADR 0001, Phase 9 step 3).** Six of `record.db`'s types
   are copies of CMDB data: release values, expected installs, document revisions, contract
   deliverables, interfaces and services. They go. The kit reads them through the CMDB module,
   which is already the only code that reads the `cm` tables for the warehouse.
2. **One database, schemas side by side.** The kit's own records (decisions and loaded facts)
   go into their own schema in the CM database, beside `cm`, with numbered migrations. The
   warehouse stays in `wh`. A decision can then refer to a CMDB record in the same database,
   rather than to a copy of it.
3. **The CMDB's code takes the kit's module shape (the CMDB naming).** Today `cmdbkit/cli.py`
   dispatched and `cmdbkit/commands.py` parsed, the opposite of `cmkit`'s names (Phase 10 made them `cli.py`, `arguments.py` and each noun's `handlers.py`). The CMDB
   moves to `cli.py` for verbs and arguments, `handlers.py` for one function per verb, and
   plain modules for the logic.
4. **The same engineering rules** (`how-we-build.md`): the CMDB's logic reaches SQL Server
   through repositories and a unit of work, with fakes for unit tests. Every change to the
   table plan or the amend is proven by an integration test against SQL Server.

## Open points

- **`model upgrade` and removals.** With `removed.json` empty, an upgrade can't yet tell a type
  the kit removed from one a workspace never had. The mechanism is there, and the first release
  that removes a type must list it.
- **Collation.** Renames and identities match without regard to capitals, as SQL Server's
  default collation does. The tests check that the test server's default collation ignores
  case, but a CM database created with a case-sensitive collation isn't refused. `cm cmdb
  tables check` should report the database's collation and refuse a case-sensitive one.
