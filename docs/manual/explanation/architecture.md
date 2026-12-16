# How the kit is built

This page is for whoever maintains or extends the kit. It names the parts and the rules they
follow, and points to the architecture documents, where each decision is recorded with its
reasons.

## Four packages

The kit is four Python packages, released together under one version:

| Package | Holds |
| --- | --- |
| `kit-core` | What every package shares: SQL Server access, the numbered migrations, the layer check, formats |
| `cm-kit` | The `cm` command, its modules (governance, release, pipeline, transfer, warehouse and the others), the loaders and the CM database's `records` and `facts` tables |
| `cmdb-kit` | The CMDB: its model, its `cm` tables, and the `cm cmdb` commands |
| `cm-kit-platform` | The platform module, for programs that keep a platform's systems |

```mermaid
flowchart BT
    core["kit-core"] --> cm["cm-kit"]
    core --> cmdb["cmdb-kit"]
    cmdb --> cm
    cm --> platform["cm-kit-platform"]
    cmdb --> platform
```

## One shape for every module

Each module of `cm` is a folder with `cli.py`, which declares its verbs and their arguments,
and `handlers.py`, one function for each verb; the work is in plain modules beside them. `cm`
finds each module through an entry point, and imports a module's code only when one of its verbs
runs, so `cm --help` stays quick. The CMDB follows the same shape, each noun a folder with its
`handlers.py` and `run.py`.

## Layers, and a check that keeps them

Each package states the layer of each of its parts, and imports point down: the command line
over the orchestration, over the library code, over the core. A check run by the gate on every
change fails where an import points up or two parts import each other; see
[how we build](../../architecture/how-we-build.md).

## Ports and adapters

Code that reads or writes the database does it through a **port**, a protocol that names what
it needs, with a SQL Server adapter for the kit and an in-memory fake for the unit tests. A
command's writes go through one **unit of work**: one transaction, kept or rolled back whole.
The unit tests need no server; the integration tests run the same code against SQL Server in
CI, and so do the commands this manual's tutorials and how-to guides run, each checked
against the output the page shows.

## Where the decisions are recorded

- [The restructure plan](../../architecture/restructure-plan.md) and
  [the phases done](../../architecture/phases-done.md): what changed, in what order, and why.
- [ADR 0001](../../architecture/adr-0001-sql-server-system-of-record.md): SQL Server as the
  system of record.
- [ADR 0002](../../architecture/adr-0002-no-broker-in-the-kit.md): no message broker in the kit.
- [The settings](../../architecture/settings-layouts.md), [the CMDB's schema](../../architecture/cmdb-schema.md)
  and each phase's own document, beside them in `docs/architecture/`.
