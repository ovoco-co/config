# Phase 10: the CMDB module in the kit's shape

Status: the architect's plan, 2026-12-15. This is the "CMDB naming" item of
`restructure-plan.md`, given a number. It brings `cmdb-kit` to the rules in `how-we-build.md`.
The design of its schema is in `cmdb-schema.md`.

## Where it starts

`cmkit` was restructured in Phases 2 and 3. `cmdbkit`, the CMDB module's code, wasn't, and it
names things the opposite way:

| | cmkit | cmdbkit today |
| --- | --- | --- |
| Verbs and arguments | `<module>/cli.py`, light, lazy | `commands.py`, 295 lines, every noun at once |
| Running a verb | `<module>/handlers.py`, one function per verb, imported when it runs | `cli.py`, 315 lines, one `dispatch` with an `if` for each noun |
| Orchestration | `<module>/run.py` | `*_commands.py` at the top (attest, batch, library, trial) and `commands.py` in seven subpackages (exchange, records, schema, sets, sources, tables, workbooks) |
| Layers | `layers.py`, checked by the gate | none |
| Database access | moving to repositories and a unit of work (Phase 9) | `database.py` helpers, called directly |

So one word, `commands`, means "the parser" in one package and "the orchestration" in the
other. A reader has to learn both.

## Where it ends

```mermaid
flowchart TB
    subgraph cmdbkit
        cli["cli.py<br/>the cm cmdb nouns and verbs, lazy"]
        subgraph each["each noun: tables, records, sets, cutover, attest, batch,<br/>workbooks, trial, model, exchange, library, backup, rebuild"]
            h["handlers.py<br/>one function per verb"]
            r["run.py<br/>where a verb needs more than one call"]
            logic["the logic<br/>plain modules"]
        end
        ports{{"ports.py<br/>repositories, unit of work"}}
        sql["sqlserver.py<br/>the SQL Server adapter"]
        access["access.py<br/>the read interface cm-kit uses"]
    end
    cli -. "names each handler" .-> h
    h --> r --> logic --> ports
    ports -.-> sql
    access --> ports
```

## Design

- **Each noun is a subpackage** with `handlers.py`, plus `run.py` and logic modules where it
  needs them. The four top-level `*_commands.py` files become the subpackages `attest`,
  `batch`, `library` and `trial`. The subpackages' `commands.py` files, which hold
  orchestration, become `run.py`.
- **`cli.py` names each verb's handler** as `"cmdbkit.<noun>.handlers:<verb>"`, as `cmkit`'s
  modules do. `cm cmdb --help` then imports no handler, and the long `dispatch` goes.
- **The layer check comes to `cmdbkit`.** `cmkit/layers.py`'s check moves to kit-core as a
  function any package can run with its own table of layers. The gate runs it on both packages.
- **Repositories and the unit of work.** The CMDB's reads and writes (records load, sets
  amend, tables apply, cutover, attest) go through repository protocols and the unit of work
  from Phase 9, with fakes for unit tests. The integration tests that already run the amend
  against SQL Server keep proving the SQL.
- **`access.py` becomes a declared interface:** a protocol of what cm-kit may read from the
  CMDB. It's the one door Phase 9, step 3 opens when the copies become reads.
- **Command names, arguments and output don't change.** It's a change of structure. The
  generated command reference proves the commands are the same before and after.

## The steps

1. **10.1 The layer check in kit-core (done).** `kitcore/layers.py` holds the check any
   package runs with its own table; `cmkit/layers.py` keeps its table and its rule for the
   units that reach the server or SQL Server; `cmdbkit/layers.py` states the CMDB module's
   six layers; `tools/check_layers.py` runs both for the gate and CI. **Design call: a
   ratchet.** The CMDB module's units import each other in six pairs today (attest and
   records, attest and workbooks, records and workbooks, sets and records, sets and tables,
   workbooks and sources). `ALLOWED` names those pairs, so the gate passes and fails on any
   new one, and a listed pair that no longer imports is a fault too, so the list can only
   shrink as 10.2 to 10.4 untangle them. Pairs are listed rather than lines, which move.
2. **10.2 One noun at a time:** move each noun to its subpackage with `handlers.py` and
   `run.py`, and register its verbs in `cli.py` lazily. The reference must not change.
   - **Design call:** `cli.py` gains `HANDLERS`, each moved noun's
     `"cmdbkit.<noun>.handlers:run"`, imported when it runs; the dispatch keeps its shared
     preamble (the settings, the working set, the cutover's warning) and hands the noun on, so
     the `if` chain shrinks noun by noun until 10.3 removes it. A handler takes the settings,
     the arguments, the environment and the working set.
   - **trial (done):** `trial.py` is `trial/gaps.py`, `trial_commands.py` is `trial/run.py`, and
     the verbs are `trial/handlers.py`.
   - **attest, batch, library (done):** each a subpackage with `run.py` (its `*_commands.py`)
     and `handlers.py`; `batch.py` is `batch/sample.py` and `library.py` `library/items.py`.
     **Design call:** the attestation logic, which the records, the schema, start and the
     workbooks use, moves into the records subpackage as `records/attestation.py` (and on to
     `workbooks/attestation.py` in 10.6, below), so the
     `attest` noun holds only its verb, at the orchestration layer; the records and attest
     pair, and the attest and workbooks pair, leave the layer check's allowed list.
   - **the rest (done):** tables, records, sets (with cutover, backup and rebuild), workbooks,
     exchange, and model (in `schema/handlers.py`) each have `handlers.py`; each subpackage's
     `commands.py` is `run.py`, so `commands` no longer names two things.
3. **10.3 Remove `dispatch` (done):** its `if` chain is gone. What's left is its shared
   preamble (the settings, the working set, the cutover's warning) and the lookup in
   `HANDLERS`; start, which runs before there are settings, stays in `cli.py`. **Design
   call:** the parser is `arguments.py`, not `cli.py` as this plan first said: it's the
   module `cm` loads to list the CMDB's verbs (the `cm.modules` entry point), and it imports
   only the standard library so `cm --help` loads no CMDB code, while `cli.py` routes and so
   imports it. A missing `--from` for `sets reconcile` is refused with a message, where an
   `assert` stopped it before.
4. **10.4 Repositories and the unit of work** for the CMDB's database access, with fakes.
   - **10.4a The unit of work (done):** `sets/work.py`'s `writing(connection)` holds the four
     write paths' shared lines: the transaction, the count of statements run, and the stamp
     of the database's last write before the commit. **Design call:** the stamp runs inside
     the transaction where anything ran, or always for a rebuild and for an add after
     cutover, as before; it lives in `sets`, beside the guard that reads the stamp, so the
     records' writes import downward. A fake connection tests the commit, the rollback and
     the stamp; the SQL Server integration tests check the writes are unchanged.

   ```mermaid
   flowchart LR
     load[records load] --> W[work.writing]
     add[records add] --> W
     amend[sets amend] --> W
     rebuild --> W
     W --> T[one transaction: rows, then the stamp, then commit]
   ```

   - **10.4b The reads (done):** `records/store.py`'s (now `sets/store.py`'s) `Reads` protocol names what a write's
     plan reads: the schema's listing, the held rows, the cutover and the times.
     `SqlServerReads` reads them on one connection with the statements as before;
     `MemoryReads` is the fake. `records.prepare`, shared by records load, sets amend and
     rebuild, takes a `Reads`, and amend reads its guard's cutover and times through it.
     **Design call:** one protocol for the four reads rather than one per table, since they
     are read together on one connection for one write; it lives in `records`, the lowest
     layer that can import both the guard (`sets`) and the listing (`tables`). The other
     reads (the tables' check and apply, the export, the backup) keep their connection: each
     is one call, and the integration tests already hold them.
5. **10.5 `access.py` as a protocol (done)**, with cm-kit's reads typed against it.
   `access.Access` names the five reads the other modules make of the CMDB's tables (the
   listing, names, rows, baselines, and the exchange sheets); `SqlServerAccess(connection)`
   reads them. cm-kit's warehouse (`records_from`), its CMDB sheets, and the platform's
   baselines call the adapter, and the warehouse's records are unit-tested against a fake.
   **Design call:** `extensions.cmdb_access()`, which imported the module by name so cm-kit
   ran without the CMDB, is gone: cm-kit depends on cmdb-kit, so the import was always
   there, and the name hid the reads' types from mypy.

   ```mermaid
   flowchart LR
     W[cm warehouse] --> A{{access.Access}}
     S[cm's CMDB sheets] --> A
     P[platform baselines] --> A
     A --> Q[SqlServerAccess: SELECT on the cm schema]
     A -.tests.-> F[a fake of stated tables]
   ```
6. **10.6 The allowed list emptied (done).** Each of the four pairs left came mostly from a
   noun's `run.py` using other nouns. **Design call:** kit-core's layer check takes the names
   of a package's orchestration modules; in the CMDB, each subpackage's `run` and `handlers`
   are units of their own at layer 4, so a verb may use any noun below it while the noun's
   library code keeps to its layer. The cycles left in library code went with two moves:
   attestation to `workbooks/attestation.py`, since it reads the teams and intake of the
   workbooks; and the reads protocol to `sets/store.py`, beside the guard it reads. `records`
   now sits below `sets` (layer 1, with the tables), and `ALLOWED` is empty.

   ```mermaid
   flowchart BT
     L0["0 names, model, settings, database"] --> L1["1 records, tables"]
     L1 --> L2["2 sets, workbooks"]
     L2 --> L3["3 sources, schema, exchange, access, start"]
     L3 --> L4["4 each noun's run and handlers; attest, batch, library, trial"]
     L4 --> L5["5 cli"]
   ```

## How each step is checked

| Check | What it proves |
| --- | --- |
| The command reference, unchanged byte for byte | No command, argument or help text changed |
| `cm cmdb --help` imports no handler, checked by a test that times or inspects the imports | The parser stays light |
| The layer check on `cmdbkit` | No import points up |
| The integration tests: tables, amend, renames, guard | The SQL is the same after the move to repositories |
