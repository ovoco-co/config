# Phase 9: SQL Server as the system of record, step by step

Status: the architect's plan, 2026-12-15. It carries out ADR 0001
(`adr-0001-sql-server-system-of-record.md`), under the rules in `how-we-build.md`, with the
research in `research-2026-12-15.md` (sections 11 to 14). Step 1 is done. This document is the
design for the rest, and it's updated as each step lands.

## Where it starts and where it ends

Today the kit keeps 69 record types in `record.db`, a SQLite file in each workspace, and 70
modules of `cmkit` reach it directly. When Phase 9 ends, every record lives in the CM database,
reached only through repositories and a unit of work, and `record.db` is gone.

```mermaid
flowchart LR
    subgraph before["Before"]
        direction TB
        b_ado["Azure DevOps, builds, scanners"] --> b_rdb[("record.db<br/>per workspace")]
        b_people(["Decisions"]) --> b_rdb
        b_cm[("CM database: cm")] -- "copied" --> b_rdb
        b_rdb -- "CSV" --> b_wh[("CM database: wh")]
    end
    subgraph after["After"]
        direction TB
        a_ado["Azure DevOps, builds, scanners"] --> a_rec
        a_people(["Decisions"]) --> a_rec
        subgraph a_db["CM database"]
            a_rec[("records")]
            a_cm[("cm")]
            a_wh[("wh")]
            a_rec --> a_wh
            a_cm --> a_wh
        end
    end
    before ~~~ after
```

## What moves: the record types by module and kind

From the code (`cmkit/database/types/`, `cmkit/store/types/` when this was written). An asterisk marks a type the export writes only when
asked.

| Module | Decisions | Copies of the CMDB | Facts | Bookkeeping |
| --- | --- | --- | --- | --- |
| governance | finding, control_change, commit_acceptance, closed_release, acceptance | | | commit_flag |
| release | release_decision, problem_declaration | release_value | release_audit, release_media, release_scan, design_object, design_finding, release_sbom, release_package, release_sbom_file, release_advisory | declared_problem |
| transfer | transfer, transfer_item, receipt, receipt_item | | | |
| excerpt | excerpt_mark | interface | component_map, excerpt | |
| install | | site_expected | install | |
| document | | document_revision, contract_deliverable | document_review, submission, delivery_bundle | |
| service | | service | | |
| intake | | | change_request | |
| pipeline | | | gate_run, gate_step, atc_run, atc_evidence, atc_verification, atc_design, atc_test_total, atc_source_trace, atc_implementation, atc_authorship, atc_requirement_parent, atc_measure | |
| record | | | work_item, work_item_state, commit, managed_repository, pull_request, pull_request_work_item, pull_request_vote, pull_request_commit, tag, tag_commit, commit_file, commit_scan, work_item_field, work_item_state_category, iteration, work_item_release, pi_objective, account*, group_member* | closed_commit, load_run |

## Design

### The shape of a module once it has moved

Each module follows *Architecture Patterns with Python*: its rules are plain Python, its
storage needs are repository protocols, and SQL Server sits behind an adapter.

```mermaid
classDiagram
    class UnitOfWork {
        <<Protocol>>
        +commit()
        +rollback()
    }
    class Acceptances {
        <<Protocol>>
        +on_branch(repository, branch) list~Acceptance~
        +add(acceptance)
    }
    class SqlServerUnitOfWork {
        +connection
        +commit()
        +rollback()
    }
    class SqlServerAcceptances {
        +on_branch(repository, branch)
        +add(acceptance)
    }
    class FakeAcceptances {
        +items: list
        +on_branch(repository, branch)
        +add(acceptance)
    }
    UnitOfWork <|.. SqlServerUnitOfWork
    Acceptances <|.. SqlServerAcceptances
    Acceptances <|.. FakeAcceptances
    SqlServerAcceptances --> SqlServerUnitOfWork : reads and writes through its connection
```

- **Files in a moved module:**
  - `ports.py` holds the repository protocols and the plain data classes they pass;
  - `sqlserver.py` holds the SQL Server repositories;
  - the domain modules hold the logic, and know neither of them.
- **Fakes** live in `tests/fakes/<module>.py`. They're in-memory repositories that behave like
  the real ones, and the module's unit tests use them.
- **The composition root** is the handler of each verb. It builds the unit of work from the
  settings, gives the repositories its connection, calls the logic, and commits. No other code
  opens a connection.
- **Reading another module's records:** only through that module's repository protocol, never
  by SQL against its tables. This keeps modules apart, and it lets a moved module and one not
  yet moved work together during the transition.

### A command that records a decision

```mermaid
sequenceDiagram
    participant H as handler (cm governance accept)
    participant U as SqlServerUnitOfWork
    participant R as SqlServerAcceptances
    participant L as governance logic
    participant DB as CM database
    H->>U: open, from the settings' CM database
    H->>R: built on the unit's connection
    H->>L: accept(finding, by, reason, repositories)
    L->>R: on_branch(repository, branch)
    R->>DB: SELECT ... FROM records.acceptance
    L->>L: decide: refuse, or a new acceptance
    L->>R: add(acceptance)
    R->>DB: INSERT INTO records.acceptance
    H->>U: commit
    U->>DB: COMMIT
```

### The records session

**Design call, made in step 2a-iii.** Passing a repository explicitly from each command down
to the code that uses it would thread it through a dozen functions in eight modules (12 callers
of `listing.rows` alone), and again for every port after it. Instead, the repositories of a
command form a **records session**, `cmkit/database/records.py`, held in a context variable.
That's the unit-of-work pattern as SQLAlchemy's scoped session is commonly used.
- **Only the composition root sets it.** `cli.main` gives every command a `SqlServerRecords`
  that opens the CM database on the first repository asked for, so a command that reads no
  records never connects. A build's gate replaces it with the decisions file's records once
  `settle.apply` has read the file. Tests set fakes.
- **Code asks, never builds.** It calls `records.current().acceptances`, and calls
  `records.current().commit()` when its change is whole. Anything not committed is rolled back
  when the command ends.
- **A command with no session is refused** (`NoRecords`), so code can't reach for records
  outside a command.

```mermaid
flowchart LR
    main["cli.main<br/>composition root"] -- "using(SqlServerRecords)" --> cmd["the command"]
    cmd --> code["governance, change, release ..."]
    code -- "records.current()" --> session{{"the records session"}}
    session -.-> sql["SqlServerRecords<br/>a workspace"]
    session -.-> file["FileRecords<br/>a build, from cm-decisions.json"]
    session -.-> fake["FakeRecords<br/>unit tests"]
```

### Ports shared by modules live in `cmkit/database`

A port that more than one module reads sits in `cmkit/database`, layer 0. The acceptances are
the first: governance (layer 4) decides them, and the change listing (layer 2) reads which
commits they cover. A port kept in governance would make `change` import upward. The rules a
port carries, such as which acceptances are in effect, are plain functions beside it, not SQL.

### Contract tests keep the fakes honest

Each port has one set of contract tests in `tests/contracts/`. The unit tests run them against
the fake, and the integration tests run the same ones against the SQL Server adapter. A fake
that drifts from the real adapter fails the same test the adapter passes.

```mermaid
flowchart LR
    contract["tests/contracts/acceptances.py<br/>what any adapter must do"]
    contract --> fake["FakeAcceptances<br/>unit tests"]
    contract --> sql["SqlServerAcceptances<br/>integration tests, SQL Server 2022"]
    contract --> file["DecisionsFileAcceptances<br/>builds, read-only (2a-iii)"]
```

### Builds: settled in step 4's design

A pipeline's gate runs on a build agent that may not reach the CM database.
- **Decisions:** the decisions file's read-only records, from step 2a-iii.
- **Facts:** the build loads them itself from Azure DevOps, as it always has, but into an
  **in-memory** adapter of the facts ports that lasts for the run. That's the same shape as
  the fakes the tests use. The loaders write through the ports, so the composition root
  decides where the facts go: SQL Server for a workspace or a scheduled job, memory for a
  build. See "Step 4's design" below.

### The records schema's tables

- **One table for each record type**, named as the type, in the `records` schema, made by a
  numbered migration in `cmkit/database/schema.py`. Each module's step adds its tables in one
  migration.
- **Column types:**
  - integers are `bigint`;
  - text is `nvarchar(450)` where it's part of a key or index, else `nvarchar(max)`;
  - numbers with fractions are `float`;
  - times are `datetime2`.
- **Keys:** a surrogate `id bigint IDENTITY` is each table's primary key, and the record
  type's key is a unique index (`ux_<table>__key`).
  - Design call, made in step 2a: repository, branch and tag together pass SQL Server's
    900-byte limit for a clustered key. A nonclustered unique index allows 1,700 bytes.
  - Temporal tables need a primary key anyway.
  - Every constraint and index is named (`pk_`, `ux_`, `ix_`, `fk_`, `df_`, `ck_`).
- **Migrations are `.sql` files**, one per migration, in `cmkit/database/migrations/`
  (`0002_governance_records.sql` and so on), shipped as package data. Statements are separated
  by `GO` lines, as in SQL Server's own tools. A migration's file never changes once released.
- **Days a person gives are `date`, and times are `datetime2`.** The database then refuses a
  value that isn't one, as well as the code. The repositories convert at the boundary.
- **Facts carry their source in their key.** A work item, commit or pull request is keyed by
  the `collection` it came from as well as its own key. Then repositories in several
  collections share one database without their ids meeting. This is what lets one workspace
  cover a program spread across collections (Phase 7).
- **Decisions are SQL Server system-versioned temporal tables.** SQL Server then keeps every
  earlier version of a decision row in a history table, `records_history.<table>`, with the
  time it held. Each decision row also carries `recorded_by`, the account that made it, and
  `recorded_at`. That gives an audit trail of who decided what and when, with no code of the
  kit's own to keep it. Temporal tables are a SQL Server feature since 2016, and every
  supported version has them.
- **The `network` column goes from the records.** Each network runs its own SQL Server
  (ADR 0001), so a row's network is its database's. The `transfer` module still carries
  records between networks. The warehouse keeps `network` and `workspace` on its facts and
  dimensions, where reports may bring networks together.

### Facts: loading straight into SQL Server

A loader reads its source and writes the rows in one unit of work.
- **Small loads:** the repository's `MERGE` (or `UPDATE` then `INSERT`) by key.
- **Large loads**, such as every work item revision: the rows go into a `#staging` temporary
  table in the same transaction, then one set-based `MERGE` into the table. That's the
  inside-the-database staging Redgate and Microsoft describe, with no file in between.

`load_run`, the kit's record of each load and its watermark, moves with the first loader.

### Copies of the CMDB: read, don't copy

The six copies (release_value, site_expected, document_revision, contract_deliverable,
interface, service) stop being loaded from exchange sheets into `record.db`. Their modules read
them through `cmdbkit.access`, the CMDB module's read interface, which the warehouse already
uses.

**Design call:** cm-kit depends on cmdb-kit, no longer as an option. The CM database is the
system of record, so the kit can't work without the code that reads it.

### The warehouse

The warehouse is built inside the CM database, by set-based SQL from `records` and `cm` into
`wh`. `cm warehouse facts` stops reading CSV files. `cm record export` goes as an internal hop.
If CSV files are still wanted for people, that's a separate, plain export of a query, not a
step in loading the warehouse.

### What stays a file, and why

`cm governance decisions` writes the decisions of a repository's integration branch to a file
on that branch, and the pipeline gate reads that file in the build. A build agent may have no
access to the CM database, and the file is how the gate reads the decisions there. It stays. It
isn't a second authority, because it's generated from the database, read-only, and its content
is checked by its hash. That's the "system of reference" the research distinguishes from a
source of truth.

## The steps

Each step is a short-lived branch, merged into `main` when its checks and CI pass, with the kit
working throughout. No data moves between stores, since no one runs the kit yet: each module
switches over.

```mermaid
flowchart LR
    s1["1. The frame<br/>(done)"] --> s2a["2a. governance"]
    s2a --> s2b["2b. release decisions"]
    s2b --> s2c["2c. transfer"]
    s2c --> s2d["2d. excerpt mark"]
    s2d --> s3["3. Copies become<br/>CMDB reads"]
    s3 --> s4["4. Facts, loader<br/>by loader"]
    s4 --> s5["5. The warehouse<br/>in SQL"]
    s5 --> s6["6. record.db goes"]
```

### Step 1: the frame (done)
`kitcore.schema_migrations`, `cmkit.database` (the records schema, the unit of work, and
`cm database status` and `upgrade`), with unit tests and SQL Server integration tests.

### Step 2: decisions, the records that exist nowhere else
- **2a governance**, in parts:
  - **2a-i (done):** the six tables, as migration 2, tested against SQL Server: temporal
    history kept, a non-date refused, the key unique.
  - **2a-ii (done):** the acceptances port, `cmkit/database/acceptances.py`, with its SQL
    Server adapter, its fake, and one contract test both pass.
  - **2a-iii (done):** every caller of acceptances switched to the port in one step:
    governance's acceptance, approvals, settle, policy and measures, the change listing, the
    release audit, and the gate. The decisions file has its own read-only adapter for builds
    (`governance/decisions_file.py`). The earlier-kit path is gone, and `record.db` no longer
    holds the two types.
  - **2a-iv (control days, done):** the `Controls` port (`get`, `put`) in
    `cmkit/database/controls.py`, on the records session, with its fake, contract and SQL
    Server test. The decisions file gives builds a read-only `FileControls`.
  - **2a-v (closed releases, done):** the `ClosedReleases` port (`get`, `on_branch`,
    `in_repository`, `put`) and the rule `newest`, in `cmkit/database/closed_releases.py`.
    The tag load now asks only for the repositories it loaded: in a CM database that several
    teams share, comparing every close by tag name alone would be wrong.
  - **2a-vi (findings, done):** the `Findings` port (`get`, `of_release`, `in_repository`,
    `put`) in `cmkit/database/findings.py`.
    **Design call:** findings are kept for the repository the settings name, and the table's
    key is (repository, tag, finding). Migration 2 was corrected in place rather than amended
    by a migration 3: no CM database outside CI has run it, and the kit has no users yet. From
    the first real `cm database upgrade` on, migrations are never edited, only added.
  - **2a-vii (commit flags, done):** the `CommitFlags` port (`on_branch`, `put`) in
    `cmkit/database/commit_flags.py`. **Design call:** a build keeps the flags it notes for
    its command alone (`BuildCommitFlags`), as it did in its throwaway `record.db`. A build's
    flags measure nothing, and the build may not reach the CM database.

  **2a is done:** `record.db` holds no governance record. Where each now lives:

```mermaid
flowchart LR
    subgraph workspace["In a workspace: people and scheduled jobs"]
        cmd["cm governance ...<br/>cm change list<br/>cm release audit"]
    end
    subgraph build["In a build"]
        gate["cm pipeline gate"]
    end
    cmd -->|"read and write"| sql[("CM database<br/>records schema:<br/>acceptances, control days,<br/>closed releases, findings,<br/>commit flags")]
    cmd -->|"cm governance decisions<br/>writes"| file["cm-decisions.json<br/>on the branch"]
    file -->|"read-only"| gate
    gate -.->|"flags it notes,<br/>kept for the run only"| mem["memory"]
```

  A person's decision goes to SQL Server. The decisions file carries it to builds, which read
  it and change nothing.

  It covers finding, control_change, commit_acceptance, closed_release, acceptance,
  and the bookkeeping commit_flag. Repositories `Findings`, `Acceptances`, `Controls`,
  `ClosedReleases` and `CommitFlags`; the decision tables temporal; `cm governance assign`,
  `accept`, `control`, `settle`, `close` and `decisions` through the unit of work.
  `pipeline gate` and the `status` reports read decisions through the repositories.
- **2b release:** release_decision, problem_declaration, and the bookkeeping declared_problem.
  `cm release promote`, `problems` and `confirm`.
  - **2b-i (done):** the three tables, as migration 3. Each carries the repository in its key,
    as findings do: `record.db` keyed them by tag alone, which can't hold in a CM database
    several teams share. A release decision's kind is checked by the table.
  - **2b-ii (release decisions, done):** the `ReleaseDecisions` port (`of_release`,
    `in_repository`, `put`) in `cmkit/database/release_decisions.py`. **Design call:** a
    release's records (its decisions, and its findings, changed here to match) are kept for
    the **tag's repository**, as the release audit already reads it: the repository the store's
    tag names, else the one the settings name (`baseline.repository_of`). A workspace with
    several repositories then keeps each release under its own. The decisions file carries
    baseline confirmations alone, as before: a build promotes nothing.
  - **2b-iii (problem declarations, done):** the `ProblemDeclarations` port (`of_release`,
    `add`, `withdraw`) and the rule `standing`, in `cmkit/database/problem_declarations.py`.
    A declaration and the problems it lists are added in one transaction. A build reads no
    declaration, as before.

  **2b is done:** `record.db` holds no release decision.
- **2c transfer:** transfer, transfer_item, receipt, receipt_item. `cm transfer request`,
  `approve`, `receive`, `receipt`, `list` and `show`.
  - **2c-i (done):** the four tables, as migration 4, all temporal. A reference names its
    network, so these need no repository. A transfer's state and results are checked by the
    table, and hashes are `varchar(64)`, not `char(64)`, so an item not listed keeps its empty
    hash empty rather than 64 spaces.
  - **2c-ii (done):** the `Transfers` and `Receipts` ports in `cmkit/database/transfers.py`.
    A transfer is kept whole, with exactly its items: receiving replaces the items requested
    with the items checked. A request is kept, and its manifest file written, in one unit of
    work: if the file can't be written, nothing is committed. A build's records refuse
    transfers.
    Migration 4 was corrected in place: it lacked `transfer.requested_account`,
    `received_account` and `receipt.accepted_against`. A new test,
    `test_migrations_cover_the_types.py`, now holds each table against its record type while
    the type is still in `record.db`'s catalog.

  **2c is done:** `record.db` holds no transfer or receipt.
- **2d excerpt (done):** excerpt_mark, as migration 5 with the `ExcerptMarks` port in
  `cmkit/database/excerpt_marks.py`. `cm excerpt mark` and `--clear` go through the session.
  **Design call:** a mark is kept for the Azure DevOps **collection**, the change and the
  component. Work item numbers are unique only within a collection, and the program's teams
  work in several, so change 42 in one collection is not change 42 in another. A cleared mark
  is deleted, and the temporal table keeps it.

**Step 2 is done.** Every record a person decides lives in the CM database, and `record.db`
holds only facts (47 types), copies of the CMDB (6) and bookkeeping (2):

```mermaid
flowchart LR
    subgraph sql["CM database: records schema"]
        gov["Governance<br/>acceptances, control days,<br/>closed releases, findings, flags"]
        rel["Releases<br/>decisions, problem declarations"]
        tr["Transfers and receipts"]
        ex["Excerpt marks"]
    end
    subgraph local["record.db, until step 6"]
        copies["6 copies of the CMDB<br/>(step 3)"]
        facts["47 kinds of fact<br/>(steps 4 and 5)"]
        book["2 bookkeeping<br/>(step 6)"]
    end
```

### Step 3: the copies become reads of the CMDB
release_value (`cm release values`, the SVD), site_expected (`cm install expect` and
`compare`), document_revision and contract_deliverable (`cm document ...`), interface
(`cm excerpt interfaces`) and service (`cm service ...`). Their load-from-sheet commands either
go, where the CMDB's workbooks already take the sheet, or become CMDB commands.

How a copy becomes a read:

```mermaid
flowchart LR
    subgraph before["Before: a copy"]
        db1[("CM database<br/>cm schema")] -->|"cm cmdb exchange write"| csv["interfaces.csv"]
        csv -->|"cm excerpt interfaces"| rec[("record.db<br/>interface table")]
        rec --> cmd1["cm excerpt components"]
    end
    subgraph after["After: a read"]
        db2[("CM database<br/>cm schema")] -->|"cmdbkit.access.exchange,<br/>once per command"| cmd2["cm excerpt components"]
    end
```

The sheet is made the same way in both: the CMDB reads its records and builds the rows with the
functions that wrote the files. So nothing about the rows changes, only where they come from,
and the copy can't fall behind the CMDB.

- **3a (frame and interfaces, done):** `cmdbkit.access.exchange` makes all six sheets from the
  CM database. cm-kit reads them through the `Cmdb` port (`cmkit/database/cmdb.py`) on the
  records session, which asks once per command. cm-kit now depends on cmdb-kit. Interfaces
  are the first copy gone: `cm excerpt interfaces` and record.db's `interface` table are
  removed. A build reads no sheet, as before.
  **Noted for Phase 7:** the CM database is named twice, in cm-kit's `warehouse` section and
  the CMDB's `cmdb` section. One section should name it.
- **3b (services, done):** `cm service list`, `support`, `impact` and `requests` read the
  services from the CMDB; `cm service register` and record.db's `service` table are removed.
  `cm service support` reports as of now, since the services are read when asked.
- **3c (document revisions, done):** not a plain copy. A revision's title, approval and
  library place are the CMDB's, read when asked. What cm-kit adds is the **checksum taken when
  the revision is registered**, which `cm document verify` compares the file with later: that
  is cm-kit's own record, so it moves to SQL Server (migration 6, `records.document_checksum`,
  the `DocumentChecksums` port). `cm document register` keeps its name but takes no sheet: it
  registers the CMDB's approved revisions. The list, deliveries, the deliverable's evidence,
  approvals and `cm record find` read the two together. record.db's `document_revision` goes.
  A file the CMDB names relative to nothing is taken from the workspace folder.
- **3d (contract deliverables, done):** `cm document submissions` and the deliverable's
  evidence read the CDRLs from the CMDB; `cm document cdrls` and record.db's
  `contract_deliverable` are removed. Where the CMDB keeps no CDRL, submissions are left
  unchecked against them, as when no list had been loaded.
- **3e (expected installs, done):** `cm install compare` reads what each site system should
  run from the CMDB; `cm install expect` and record.db's `site_expected` are removed. The
  compare is as of the installs load, since the CMDB is read when asked.
- **3f (release values, done):** the SVD and the SBOM's check read a release's values from
  the CMDB; `cm release values` and record.db's `release_value` are removed.

**Step 3 is done.** No copy of the CMDB is left in `record.db`. It holds only facts (47
types, steps 4 and 5) and bookkeeping (`load_run` and `closed_commit`, step 6). Every command
that used to load one of the CMDB's sheets is gone: `cm excerpt interfaces`, `cm service
register`, `cm document cdrls`, `cm install expect` and `cm release values`. `cm document
register` stays, registering the CMDB's revisions. `cm cmdb exchange write` still writes the
sheets, for people who want the files, but cm-kit no longer reads them.

### Step 4's design

**Design calls, made before step 4 starts.**

1. **Facts get a schema of their own, `facts`, beside `records`.** A fact is a copy of
   something Azure DevOps, the build or a scanner holds: it can be loaded again. A record is
   a decision that exists nowhere else. Keeping them apart lets the CM database give them
   different care: a scheduled job's service account may write `facts` but not `records`,
   and a restore can reload facts rather than lose decisions. The migrations stay one
   numbered sequence.
2. **Readers ask questions, not tables.** Today a module passes a SQLite connection to a
   helper such as `listing.facts(db)` and runs SQL against it. Each such helper becomes a
   method of a facts port that answers the question ("the latest revision of each work
   item"), with a SQL Server adapter that does the join in T-SQL and an in-memory adapter.
   The SQL stays inside the adapters, so no module writes SQL for two dialects.
3. **Loaders write through the same ports.** A load reads Azure DevOps and writes rows
   through the port in one unit of work: by key for small loads, through a `#staging` table
   and one `MERGE` for large ones. In a build the same loader writes to memory.
4. **One fact family at a time,** in the order below, each switched whole: its tables, its
   loader, every reader. `load_run` moves with the first, work items.

```mermaid
flowchart LR
    ado["Azure DevOps"] --> loader["cm record load work-items"]
    loader -->|"through the facts port"| port{{"WorkItems port"}}
    port -.->|"a workspace or a scheduled job"| sql[("CM database<br/>facts schema")]
    port -.->|"a build"| mem["memory, for the run"]
    port -.->|"unit tests"| fake["fake"]
    sql --> readers["the change listing, the gate,<br/>release audit, status reports"]
    mem --> readers
```

### Step 4: facts, loader by loader
In this order, each with its records' tables in one migration:
1. `record load work-items` (work_item, work_item_state, work_item_field,
   work_item_state_category, iteration, work_item_release), with `load_run`;
2. `record load code` (commit, managed_repository, pull_request and its links and votes,
   commit_file, commit_scan, closed_commit);
3. `record load tags` (tag, tag_commit);
4. `record load objectives` and `people` (pi_objective, account, group_member);
5. intake's change_request;
6. pipeline's gate and ATC records;
7. release's audit, media, scans, design, SBOM and advisories;
8. install's install, and document's review, submission and bundle records;
9. excerpt's component_map and excerpt.

- **4a-i (done):** migration 7: the `facts` schema with the work item facts and `load_run`.
  **Design calls:** every work item fact carries its **collection**, since work item numbers
  are unique only within one; `load_run` carries the **workspace**, so two teams' loads of the
  same kind don't read as one; Azure DevOps times keep their milliseconds (`datetime2(3)`).
- **4a-ii (done):** work items switched whole, on one branch merged only when every part was done,
  since the loader and the readers must move together:
  - **load runs:** a load's run is kept where its facts are, in the same unit of work, since
    the run is what says the facts are whole. **Design call, replacing "load_run moves with
    the first loader":** `facts.load_run` holds the runs of loaders whose facts are in SQL
    Server, and record.db's `load_run` the others', until each loader moves. `moment` asks
    the right one by the loader's name.
  - **the `WorkItems` port:** the loader's writes (revisions, states, fields, categories,
    iterations) and the questions the readers ask (the latest revision of each item, each
    item's latest state, an item's fields, the iterations), with a SQL Server adapter, a fake
    and a contract.
  - **the readers:** the change listing and approvals, paths, the baseline's problems, the
    SVD's fields, service requests, design and the matrix, intake's list (its join with
    change requests done in Python until those move in 4e), the export's area filter.
  - **the export:** `cm record export` writes the work item files from the port, so the
    warehouse keeps working until step 5 loads it from SQL Server directly.
  - **the scope:** a command's `--project` shows the work item facts for the project, as it
    shows record.db (`ScopedWorkItems`): the items whose area is the project's, or none, and
    its iterations.
  - **what stays in record.db for now:** the work item types stay in its catalog with empty
    tables until step 6, so the store's views and upgrades are untouched; `work_item_release`
    is the tag load's, and moves with tags in 4c. `load_linked` reads the pull requests'
    links from record.db until the code facts move in 4b.

- **4b (done):** the code facts, the same way on one branch: migration 8 (commits,
  managed repositories, pull requests with their work items, votes and commits, the files
  each commit changed and their scans, closed commits), a `Code` port with SQL Server and
  memory adapters, the code and files loaders through it, and every reader (the change
  listing and show, the release audit, the pipeline's audit and gate, governance's closes,
  the excerpt's components, the status reports, ATC's evidence). **Design call:** every code
  fact carries its collection too, since pull request numbers and repository names are
  unique only within one. The files load joins in, since its tables are read with the
  commits.
  `ScopedCode` shows them for a project's repositories under `--project`. The export writes
  them from the facts. A dry run of the code or files load writes, counts and rolls back,
  through the session's new `rollback`; memory can't undo, so a build's dry run keeps its rows
  for its run. The code types stay in record.db's catalog with empty tables until step 6.

- **4c (done):** the tag facts, the same way: migration 9 (tags and what each reaches,
  kept for collection and repository), a `Tags` port opened for the collection and the
  workspace's repositories, the tag loader, and every reader (about twenty look a tag up by
  name). **Design call:** within a workspace's repositories a tag name is one tag, as
  record.db had it, so readers keep asking by name; in the CM database two repositories may
  hold the same name. Migration 7's `work_item_release` was corrected in place to be keyed
  by repository too, so two workspaces in one collection don't replace each other's.

- **4d onward: the rest of the facts share one port.** **Design call:** the thirty fact types
  left after work items, code and tags are each read in a place or two, most loaded from
  sheets, files and the kit's own runs. A port each would be thirty near-copies, so they
  share `FactRows` (`cmkit/database/fact_rows.py`): rows of a record type, as its record type
  states them, for the workspace. Migration 10 makes their tables, written once by
  `tools/fact_tables.py` from the record types: each type's fields, the workspace, and a
  unique key of the workspace and the type's key. Values stay as the kit writes them (text
  for text); the warehouse types them in step 5. Each family then moves on this port as the
  others did: its loader, its readers and the export, one branch at a time.
  - **4d (objectives and people, done):** their loaders keep the rows through `FactRows`, with
    their runs; nothing else reads them but the export.
  - **4e (change requests, done):** intake's convert updates a request in place, keeping its
    Feature, or adds it; create records each Feature's id and commits at once, since the
    Feature now exists on the server. Every reader asks `FactRows`.
  - **4f (gate records, done):** the gate and the release check number their run, keep it,
    write the evidence file that carries the number, then set its path and commit; the policy
    check's gate step readings replace each repository's one before.
  - **4f, amended (scope, order and batches):** a command's `--project` showed record.db's
    rows of the project's repositories, of their tags and of their ATC runs; 4e and 4f lost
    that for the moved types, and `ScopedFactRows` restores it, as `ScopedCode` does for code.
    **Design call:** rows are read in the order they were kept (`row_id`), since record.db's
    readers read by `rowid` and ATC's position its rows by it; a reader that wants another
    order sorts. Keys compare as SQL Server compares them, text without regard to case, in
    both adapters. `add` reads the held keys once and inserts in one batch, since a collect
    keeps thousands of evidence rows.
  - **4g (ATC's records, done):** collect keeps each run and its evidence through `FactRows`,
    committing run by run as it did, and a run found under a new folder takes its rows along.
    The joins the status reports made in SQL (a requirement's rows with their run, a release's
    loaded runs) are made in Python over the rows as kept, which keeps record.db's `rowid`
    order and its newest-run rule. ATC had no unit test before; it has three now.
  - **4h (the release's records, done):** media, scans, the bill of materials, the design
    readings and findings, and the release audit. Each record a release keeps in place of an
    earlier one is a `replace` filtered by its tag (and its database and side, or source), then
    a commit; a scan sheet with a skipped row writes nothing, as before. A file or advisory a
    bill names twice keeps the one named last, as `INSERT OR REPLACE` did.
  - **4i (installs and documents, done):** the install, review and submission loads, the
    delivery bundle, and their readers. A dry run of a load writes nothing at all now, where
    it used to write and roll back, so it reads the same in memory as on SQL Server.
  - **4j (the excerpt, done):** the component map load replaces the map when the sheet is
    whole, and the excerpt list adds a row per list produced. With it, step 4 is done: no
    fact is read from or written to record.db, whose fact tables stay empty in its catalog
    until step 6 removes it. The export still writes every type, now from the CM database.

The work-item loader also moves to the reporting revisions API, with backoff and
`Retry-After` (Phase 8 and research section 7), since this is the load Microsoft names as the
one that triggers rate limits.

### Step 5: the warehouse in SQL
`cm warehouse dimensions` and `facts` are built by set-based SQL from `records` and `cm` into
`wh`. The CSV export goes as a step of the load.

**Design call: two parts.** The facts load is 600 lines of typed rules (a transition from two
states, a review from its votes, an install against the releases it names), each with tests.
Rewriting them in T-SQL in one step would change every rule at once. So:
- **5a (done): no file in between.** `cm warehouse facts` reads its records straight from the
  CM database, through the records session's ports, as the export wrote them (text, an empty
  value as None), and the rules run unchanged. `--from` goes. The CM database is the whole
  source, so every type is read, empty or not; the "absent type, left as it was" path goes,
  and the expected installs come from the CMDB, where the export had stopped carrying them
  since step 3.
- **5b: set-based SQL, deferred until it's measured to be needed.** **Design call, made after
  5a:** 5a met what ADR 0001 asks of the warehouse: each fact has one home, and no file or
  second copy sits between it and `wh`. What set-based SQL would add is speed. Against that,
  moving the rules would keep each one in two forms while it moved, where they can drift, and
  it would tie `wh` to the CM database, which the settings still let be a database of its
  own. Nobody has measured the Python load as too slow. So the rules stay in one tested place,
  and a fact's rule moves into an `INSERT ... SELECT` only when the facts load, run on a real
  workspace's volume, outgrows its nightly window (Phase 11 schedules it). The largest, the
  work item transitions and revisions, would move first, each checked against the Python
  rule's result on the same rows before the Python goes.

```mermaid
flowchart LR
    subgraph before["Before step 5"]
        f1[("CM database<br/>facts, records")] -- "cm record export" --> csv["CSV files<br/>and manifest"]
        csv -- "cm warehouse facts --from" --> py1["the rules<br/>in Python"]
        py1 --> wh1[("wh")]
    end
    subgraph a["5a"]
        f2[("CM database<br/>facts, records")] -- "the ports" --> py2["the rules<br/>in Python"]
        py2 --> wh2[("wh")]
    end
    subgraph b["5b, when measured to be needed"]
        f3[("CM database<br/>facts, records")] -- "INSERT ... SELECT" --> wh3[("wh")]
    end
```

### Step 6: record.db goes
In small parts, the kit working after each:
- **6a (done):** every loader's runs are in the CM database, so `moment.of` and
  `history.as_of` read them there alone and take no connection; the commands that opened
  record.db only for them no longer open it.
- **6b (done):** the functions that still took a connection they no longer used lost it (ruff's
  unused-argument rule found them, a round at a time, since each removal freed its callers'),
  and with it the last opens of record.db outside the store's own commands: `cm record
  create`, `join` and `export`.
- **6c (done):** the arguments that named the workspace folder only to find record.db went:
  sixty, in four rounds, each call found by its import rather than its name alone, so two
  functions of one name in different modules were never confused.
- **6d-i (done):** what outlives record.db leaves `cmkit/store/`: the record types, which
  name the facts' fields and made migration 10, move to `cmkit/database/types/`, and the
  `--project` scope to `cmkit/scope.py`.
- **6d-ii (done):** the store itself:
  - removed: `record.db`; `cmkit/store/`; `cm record create`, `status`, `join` and `export`;
    the store's migrations and its format in the pin; the workspace lock, since SQL Server's
    transactions take its place;
  - `cm record start` writes the settings and the pin, and its next steps name
    `cm database upgrade` first;
  - `cm workspace upgrade` pins the kit, and nothing else (`cmkit/workspace/upgrade.py`);
  - the warehouse's source keeps the rows the export made (`rows_of`), since it reads them;
  - **design call:** `cm cmdb exchange people` still reads two CSV files, since cmdb-kit stands
    alone and cm-kit is the package that depends on the other. A narrow `cm record accounts`
    writes them from the people facts. It's the plain export for people that this document
    allowed, not a step the warehouse depends on.
- **6e (done):** `cm database status --counts` counts each table of `records` and `facts`, the
  workspace's rows where the table has a workspace column and the whole table where it
  doesn't (a decision, keyed by its repository), which `cm record status` did for record.db.
  **Design call:** the counts come only with `--counts`, so the plain status stays the quick
  check of the migrations that a deployment runs.

With 6e, Phase 9 is done.

A workspace is a folder of settings, output and its pin, with no data:

```mermaid
flowchart LR
    ado["Azure DevOps,<br/>builds, sheets"] -- "cm record load ...<br/>cm atc collect ..." --> facts[("CM database<br/>facts")]
    people(["People's decisions"]) -- "cm governance ...<br/>cm release decide ..." --> rec[("CM database<br/>records")]
    cmdb[("CM database<br/>cm, the CMDB")]
    facts --> reports["Reports and checks"]
    rec --> reports
    cmdb --> reports
    facts -- "cm warehouse facts" --> wh[("wh")]
    cmdb -- "cm warehouse dimensions" --> wh
    ws["Workspace folder:<br/>settings.toml, workspace.toml,<br/>output/"] -. "names the database,<br/>holds the reports" .- reports
```

## How each step is checked

| Check | What it proves |
| --- | --- |
| Unit tests with the fakes | The module's rules, with no database |
| Integration tests against SQL Server 2022 in CI | The module's tables, its repositories' SQL, and its unit of work: committed, rolled back, and refused where a rule refuses |
| The command, run in a test against SQL Server | The verb works end to end through the composition root |
| `cm database upgrade` against an empty database, and again against the result | The step's migration is right, and running it twice changes nothing |
| The layer check | No module reaches past another's repository |
| The installed-wheels job | The packages ship what the move needs |

## Risks, and what's done about each

| Risk | What's done |
| --- | --- |
| A command needs the CM database where it used to work offline | Settings commands still run with no database, and the error for an unreachable database names the server and the settings line |
| A query that joined decisions to commits in one SQLite file now spans the moved and the not yet moved | During the transition, the join happens in Python through the repositories. Once both sides are in SQL Server (after step 4), it's one query in the repository |
| A temporal table complicates a later schema change | Migrations that change a temporal table turn system versioning off and on around the change, and the integration tests run each migration against SQL Server |
| The move drifts from this design | Each step updates this document. A step that can't follow it changes the document first, with the reason |
