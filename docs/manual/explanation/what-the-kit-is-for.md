# What the kit is for

**Configuration management** (CM) answers, for anything a program delivers: what is it made
of, who decided each change, and can we show it? The kit answers those questions for programs
that build software in Azure DevOps, without asking anyone to keep a second set of records by
hand.

It does three things:

1. **It remembers the decisions people make.** Who approved a release, accepted a commit, set
   the day the rules began, closed an audited release, moved files between networks. Each is
   kept with the person, the time, the reason and the account they signed in with.
2. **It reads the facts the tools already keep.** Work items, commits, pull requests, tags,
   builds and their evidence come from Azure DevOps and the build agents, loaded into one
   database on a schedule.
3. **It judges the facts against the rules, and says so.** The gate stops a build whose commit
   isn't tied to an approved change; the audit judges every commit a release adds; the status
   reports show where things stand. Each writes evidence an auditor can read.

```mermaid
flowchart LR
    people(["People's decisions"]) --> db[("The CM database")]
    ado["Azure DevOps<br/>and the builds"] -- "cm record load" --> db
    db --> judge["The gate, the audit,<br/>the status reports"]
    judge --> evidence["Evidence:<br/>what was judged, when, and the result"]
```

Beside it, the **CMDB** keeps the program's configuration items, the systems, software,
versions, baselines and documents, in the same database; see
[The CMDB's lifecycle](cmdb-lifecycle.md).

## Who uses it

- **The CM team** sets the program up, records the decisions, runs the audits, and answers the
  auditors.
- **Each development team** works as it always has, through pull requests linked to work items;
  the gate in its pipeline tells it, on the build, when a commit isn't tied to an approved
  change.
- **The chief engineer**, or whoever the CM plan names, approves changes and acceptances.

## Where to go next

- [Your first workspace](../tutorials/first-workspace.md), to try it.
- [The system of record](system-of-record.md), for where everything is kept.
- [How a commit is tied to an approved change](commit-to-approved-change.md), for the rule the
  gate and the audit apply.
