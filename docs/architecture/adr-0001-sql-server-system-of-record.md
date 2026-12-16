# ADR 0001: SQL Server is the system of record; the local record store goes

Status: accepted, 2026-12-15. The owner set the direction, and the architect recorded it.
The full research behind this document, with every source's findings, conflicts and gaps, is in `research-2026-12-15.md`. Sections 11 to 14 bear on this decision.

## Context

Each workspace keeps a SQLite file, `record.db`, with 69 record types. The types fall into
four kinds:

| Kind | Types | Where its authority lives today |
| --- | --- | --- |
| decision | 12: release decisions, problem declarations, transfers and their items, receipts, excerpt marks, findings, control changes, commit acceptances, closed releases, acceptances | **only in `record.db`**, on one person's computer |
| copy | 6: release values, expected installs, document revisions, contract deliverables, interfaces, services | the CMDB, which is already in SQL Server |
| fact | 47: work items, commits, pull requests, tags, ATC runs and evidence, scans, installs and others | Azure DevOps, the build, the scanners: copied into `record.db`, exported as CSV, and loaded into the warehouse in SQL Server |
| bookkeeping | 4 | the kit's own state |

97 modules of `cmkit` read or write the store.

```mermaid
flowchart LR
    ado["Azure DevOps<br/>and the builds"] -- loaders --> rdb[("record.db<br/>on one computer")]
    people(["People's decisions"]) --> rdb
    cmdb[("CM database<br/>schema cm")] -- "copied" --> rdb
    rdb -- "cm record export" --> csv["CSV files"]
    csv -- "cm warehouse facts" --> wh[("Warehouse<br/>schema wh")]
    rdb2[("record.db<br/>on another computer")] -- "cm record join" --> rdb
```

Data-integration guidance doesn't forbid copies: staging copies are ordinary ETL practice.
What it asks is that **each fact have one authoritative home**, and it warns that a copy which
becomes a second authority drifts from the first. `record.db` is that second authority, in
three ways:
- **Decisions live nowhere else.** A person's acceptance of a finding, or a release decision,
  is in one file on one computer. It has no backup but the kit's own, no access control, no
  audit, and no way to be shared but copying the file. `cm record join` exists to merge such
  files between workspaces, which is the drift being managed by hand.
- **Copies of the CMDB** sit beside the CMDB they copy, in a second database engine.
- **Facts pass through three copies** (`record.db`, then CSV, then the warehouse) before a
  report can use them, and each hop has its own code and its own faults. The December review
  found several.

## Decision

1. **SQL Server, the CM database, is the one system of record** for everything the kit
   decides or loads. The schemas are: `cm` for the CMDB's records (as now), a records schema
   for the kit's decisions and loaded facts, and `wh` for the warehouse's reporting model.
2. **Decisions are written to SQL Server only**, in a transaction, with who made each and
   when.
3. **Copies of CMDB data go.** The kit reads the CMDB's tables, through the CMDB module, which
   already does this for the warehouse.
4. **Facts are loaded straight into SQL Server** from their source. Where a load needs
   staging, the staging tables live in the same database, inside the load's transaction. There
   is no file in between, and the CSV export as an internal hop goes.
5. **The warehouse is built from those tables inside SQL Server** (set-based SQL, or views),
   not from an export.
6. **`record.db`, `cm record create`, `cm record join`, the store's migrations and the
   workspace pin's store format all go.** A workspace becomes a folder of settings and
   output, with no data in it.
7. **The schema is versioned in the repository**, as numbered migration scripts recorded in a
   table in the database, run by one command, each in a transaction.

```mermaid
flowchart LR
    ado["Azure DevOps<br/>and the builds"] -- "loaders, in a transaction" --> rec
    people(["People's decisions"]) -- "unit of work" --> rec
    subgraph db["CM database (SQL Server): the one system of record"]
        rec[("The kit's records")]
        cm[("CMDB records<br/>schema cm")]
        wh[("Warehouse<br/>schema wh")]
        rec -- "set-based SQL" --> wh
        cm -- "set-based SQL" --> wh
        rec -. "refers to" .-> cm
    end
```

## Consequences

- **SQL Server is needed for every command that reads or writes records.** A computer that can't
  reach it can still run the settings commands. This matches how the kit is used: the CMDB and
  the warehouse already need it.
- **The networks.** Each network that runs the kit has its own SQL Server. The `network` and
  `workspace` columns stay, and the transfer module carries records between networks as it
  does now.
- **Tests.** Each module reaches the database through a narrow interface (a repository), with
  an in-memory fake for unit tests and the SQL Server adapter covered by the integration tests
  against SQL Server 2022 in CI.
- **The work.** This is the largest change in the restructure, so it's done one module at a
  time (the "strangler" approach). Each step leaves the kit working, and `record.db` is removed
  when the last module has moved. See `phase-9-system-of-record.md` for the design, step by
  step.
- **The settings decision (Phase 7) gets simpler.** The workspace holds no data, so
  `cm-local.toml` loses the store's lines, and the settings no longer carry a store format.
