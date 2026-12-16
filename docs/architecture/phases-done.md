# The phases done, and what each changed

Status: the record of the restructure so far, 2026-12-15. Each phase was merged into `main`
after its checks and CI passed. Each row gives the commits where the detail is. The
user-facing changes are in `CHANGELOG.md`, and the plan for what's left is in
`restructure-plan.md`, with a design document for each phase still to come.

```mermaid
flowchart LR
    p0["0 Safety net"] --> p1["1 Manual fill out"]
    p1 --> p1b["1b No compatibility"]
    p1b --> p2["2 One module shape"]
    p2 --> p3["3 Large files split"]
    p3 --> p4["4 packages/"]
    p4 --> p5["5 Review fixed<br/>5b SQL Server tests"]
    p5 --> p4b["4b src layout"]
    p4b --> p9["9 System of record:<br/>SQL Server"]
    p9 --> p7["7 One settings layout,<br/>declared once"]
    p7 --> p8["8 Azure DevOps<br/>as Microsoft advises"]
    p8 --> p10["10 The CMDB<br/>in the kit's shape"]
    p10 --> p6["6 The manual,<br/>run by its tests"]
    p6 --> p11["11 Kubernetes:<br/>image, chart, kind"]
    p11 --> next["Deferred: 8.3 and 5b"]
```

| Phase | What changed | Why | Commits |
| --- | --- | --- | --- |
| **0 Safety net** | A test suite that needs no server. A gate (`check.py`) whose steps all exist. GitHub Actions on Windows and Linux, Python 3.12 and 3.13. A command reference generated from the parser. | The tests had been deleted, and the gate couldn't pass, so nothing caught a broken change | `fb744ae`, `3232ad0`, `0a7b0f6` |
| **1 Manual fill out** | `cm record manual`, `kitcore.manual` and the `[manual]` settings section removed. `cm record start` ends with real next steps. The CMDB's assistant rules became a Markdown file shipped with the package. | The manual it filled had been removed | `1572345` |
| **1b No compatibility** | Store migrations 2 and 3, 17 upgrade guards, `cm cmdb adopt`, the retired `[platform]` section and messages about old files removed. The CMDB's `removed.json` emptied, with its mechanism kept. | No one runs the kit yet, so code for earlier releases served no one | `a7a592a` |
| **2 One module shape** | Every module has `cli.py`, `handlers.py`, and `run.py` where needed. `cmkit/layout.py`, `cmkit/workspace/` and `cmkit/configuration/` were made. The wheel audit moved out of `pin.py`. | `command.py` beside `commands.py` was easy to misread, and the layer check found two import cycles | `7077aa0` |
| **3 Large files split** | `settings.py` (2,296 lines) became 8 modules importing in one direction. `store/types.py` (1,656 lines) became one file per owning module. | Two files each held several ideas | `4c5799b` |
| **4 packages/** | The four packages under `packages/`, with one release number checked by a test and a bump script. `requirements-dev.txt`. The model pages in `docs/model/`. | The layout mixed the root package with the others | `9f5abe0` |
| **5 Review fixed** | Every finding of the December review fixed with a test. Among them: the area-path and fact-identity failures that stopped every warehouse load; the CMDB dropping a live table; renames and removals breaking the identity index; a SQL login's password sent unencrypted; facts never removed; dimensions crossing workspaces; partial backups; the upgrade's pin. | The review's defects, found before anyone ran the kit | `4d9fa19`, `885fa93`, `43dd5f0`, `3c4e1e0`, `9590e87`, `19db476`, `5a4ebba`, `9a200b2`, `bf906ac`, `2165b06` |
| **5b SQL Server tests** | Integration tests against SQL Server 2022 in a CI container. They skip where no server is configured. | Several findings lived in SQL that only a server can judge | `27ec917` |
| **4b src layout** | Code under `packages/<name>/src/`. The CMDB's model shipped as package data. A CI job tests the installed wheels. | Research: the src layout tests what's installed, so a file a package fails to ship fails in CI | `7a5a53b` |
| **9.1 The frame** | `kitcore.schema_migrations`, the `records` schema, the unit of work, and `cm database status` and `upgrade` | ADR 0001: SQL Server as the system of record | `3738670` |
| **9.2 to 9.6 The system of record** | Every decision in temporal tables of `records`; the CMDB read, not copied; every fact in `facts` (work items, code and tags through ports of their own, thirty more through one `FactRows` port); the warehouse loaded from the CM database with no file between; `record.db`, its commands, migrations and lock removed; `cm record accounts` for cmdb-kit; `cm database status --counts`. Design calls in `phase-9-system-of-record.md`, among them set-based SQL deferred until measured | ADR 0001: one home for each record, with backup, access control and an audit trail | the `Merge Phase 9` commits, `fc8dd38` to this one |
| **7 Settings** | Every settings line declared once (`cmkit/settings/lines.py`), with the reference page and three editor schemas generated from it and checked by the gate; every fault of a file at once; placement from the table; one layout, the split one, written by `cm record start`; the CM database's own `[database]` section and `cm database settings`; a collection and token for each repository, with the facts of each collection under its own key and read together. Design calls in `phase-7-settings.md` | `settings-layouts.md`, "Decided": one layout, one table, a collection per repository | the `Merge Phase 7` commits |
| **10 The CMDB in the kit's shape** | Every `cm cmdb` noun a subpackage with `handlers.py` and `run.py`, named in `cli.py`'s handler table, with the dispatch's `if` chain gone; the parser is `arguments.py`; one unit of work for the CMDB's writes, with the last write stamped in its transaction; the reads of a write's plan behind `sets/store.py`'s protocol, and the reads for the other modules behind `access.Access`; kit-core's layer check run on both packages, with the CMDB's import cycles untangled and its allowed list empty. Design calls in `phase-10-cmdb-shape.md` | The CMDB was written before the kit's module shape and its layers; the same rules now hold for both | the `Merge Phase 10` commits |
| **6 The manual** | `docs/manual/`, by Diátaxis: three tutorials, seven how-to guides, five explanation pages, and the generated reference (commands, settings, schemas, tables), with an index and a `README.md`. Every command a tutorial or guide runs is run in CI against SQL Server and a fake Azure DevOps server, and the output each page shows is held to what the command printed; every link is checked. Writing it found and fixed faults of the kit: `cm record start`'s messages, no way to add a repository (now `cm settings repository`), help naming the removed store, and the CMDB signing in apart from the workspace's database. Design calls in `phase-6-manual.md` | The old manual drifted from the code; this one is kept true by tests | the `Merge Phase 6` commits |
| **11 Kubernetes** | `deploy/container/Dockerfile`, an image of the wheels as user 1000; `deploy/helm/cm-kit`, a chart of the scheduled jobs as CronJobs keeping the safety rules, the database update as a pre-install and pre-upgrade hook, and optional KEDA build agents; CI builds the image, lints, renders and checks the chart against the Kubernetes schemas and the rules, and installs it into a kind cluster with SQL Server and the fake Azure DevOps, where the update and a load run; the how-to guide. Writing it fixed `cm cmdb start` in a workspace whose section is kept elsewhere. Design calls in `phase-11-kubernetes.md` | Unattended work becomes reliable and visible, on the same image everywhere | the `Merge Phase 11` commits |
| **8 The outside world** | One request path that waits out `Retry-After`, backs off on 429 and 503, and gives up after 6 tries or 5 minutes naming its waits, told once per command; every page of the lists Azure DevOps pages by token; signing in by personal access token, Entra ID through the Azure CLI, or the pipeline's token. The reporting revisions API deferred until it can be checked against the team's server | Microsoft's guidance on rate limits, paging and authentication | the `Merge Phase 8` commits |

## The architecture documents written along the way

| Document | What it holds |
| --- | --- |
| `review-2026-12.md` | The December code review's findings |
| `restructure-plan.md` | The phases, and the order from here |
| `research-2026-12-15.md` and its summary | The full research on how the kit should be built |
| `best-practices.md` | The kit set against that research |
| `how-we-build.md` | The engineering rules every change is held to |
| `adr-0001-sql-server-system-of-record.md` | The decision to drop `record.db` |
| `adr-0002-no-broker-in-the-kit.md` | No message broker in the kit; an outbox table and a bridge if Bravo wants its events; RabbitMQ as a configuration item |
| `settings-layouts.md` | The settings layouts, explained and decided |
| `cmdb-schema.md` | The CMDB's schema, its lifecycle and its changes |
| `phase-9-system-of-record.md`, `phase-7-settings.md`, `phase-8-outside-world.md`, `phase-10-cmdb-shape.md`, `phase-6-manual.md`, `phase-11-kubernetes.md` | The design of each phase still to come |
