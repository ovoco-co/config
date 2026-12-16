# The system of record

Everything the kit keeps is in one SQL Server database, the **CM database**. Nothing of the
record is kept on anyone's computer: a workspace folder holds settings, not data. One database
means one backup, one place to grant access, and one audit trail, and every team's workspace
reads the same records.

The database has four schemas, each with one kind of record:

| Schema | Holds | Written by |
| --- | --- | --- |
| `records` | The **decisions** people make: acceptances, control days, closed releases, findings, release decisions, transfers, receipts | the commands that record a decision, such as `cm governance settle` |
| `facts` | The **facts** read from the tools: work items and their states, commits, pull requests, tags, builds and their evidence | the loaders, `cm record load` |
| `cm` | The **CMDB**: the program's configuration items | `cm cmdb records load`, then working sets after the cutover |
| `wh` | The **warehouse**: the facts and the CMDB's items shaped for reports | `cm warehouse` |

```mermaid
flowchart TB
    people(["People"]) -- "decisions" --> records["records<br/>temporal: every earlier version kept"]
    ado["Azure DevOps"] -- "cm record load" --> facts["facts"]
    files["The CMDB's files"] -- "cm cmdb records load" --> cm["cm"]
    facts --> wh["wh, the warehouse"]
    cm --> wh
    records --> wh
```

## Decisions keep their history

Each table in `records` is a **temporal table**: when a decision changes, SQL Server keeps the
version it replaces in `records_history`, with the time it was replaced. A decision withdrawn
or changed never loses what it said before, and the database, not the kit, keeps that
history, so no command can skip it. Each decision also keeps the account the person signed in
to their computer with, beside the name they gave.

## Facts can be read again

The facts are copies of what Azure DevOps and the builds keep, read by the loaders, which can
run again at any time to bring them up to date; a lost fact is read again from its source.
That's why the facts and the decisions are kept apart: a decision has no other source.

## The schema changes by migrations

The kit's tables are made by numbered **migrations**, run in order by `cm database upgrade`;
the database records which have run, so each runs once. A kit older than its database's
migrations is refused, so an old kit never writes to tables it doesn't know. The tables are
listed in the [tables reference](../reference/tables.md).

## Why SQL Server

The decision and its reasons are recorded in
[ADR 0001](../../architecture/adr-0001-sql-server-system-of-record.md): the records had been
kept in a file on each person's computer, where they could be lost, couldn't be backed up in
one place, and disagreed between computers.
