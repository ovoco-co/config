# The cm-kit manual

The kit keeps a program's configuration management records in SQL Server, reads the facts
Azure DevOps already holds, and judges each change against the rules. This manual is in four
parts, each for a different need. Every command a tutorial or how-to guide runs is run by a
test against SQL Server, and every reference page is generated from the code, so the manual
says what the kit does.

```mermaid
flowchart LR
    new(["New to the kit?"]) --> tutorials["Tutorials<br/>learn by doing"]
    task(["A job to do?"]) --> howto["How-to guides<br/>one job each"]
    detail(["A detail to check?"]) --> reference["Reference<br/>every command, line and table"]
    why(["Why is it so?"]) --> explanation["Explanation<br/>how it works, and why"]
```

## Start here

Read [What the kit is for](explanation/what-the-kit-is-for.md), then work through the
tutorials in order.

## Tutorials

1. [Your first workspace](tutorials/first-workspace.md): a workspace, its CM database, and the
   kit's tables.
2. [Your first decision](tutorials/first-decision.md): record the day the rules begin, and read
   the policy back.
3. [Your first release audit](tutorials/first-release-audit.md): load a repository's history and
   audit a release.

## How-to guides

- [Add a team's repository](how-to/add-a-repository.md)
- [Load the records on a schedule](how-to/load-on-a-schedule.md)
- [Run the gate in a pipeline](how-to/run-the-gate.md)
- [Accept a commit the audit flags](how-to/accept-a-commit.md)
- [Move records between networks](how-to/move-records-between-networks.md)
- [Start the CMDB and cut over](how-to/start-the-cmdb.md)
- [Upgrade the kit](how-to/upgrade-the-kit.md)
- [Run the kit on Kubernetes](how-to/run-on-kubernetes.md)

## Reference

- [Commands](reference/commands.md): every command, its arguments and its help.
- [Settings](reference/settings.md): every line of the settings files, with its file and
  default. The JSON Schemas for editors are in [reference/schemas](reference/schemas/).
- [Tables](reference/tables.md): every table of the CM database, with its columns.

## Explanation

- [What the kit is for](explanation/what-the-kit-is-for.md)
- [The system of record](explanation/system-of-record.md)
- [How a commit is tied to an approved change](explanation/commit-to-approved-change.md)
- [The CMDB's lifecycle](explanation/cmdb-lifecycle.md)
- [How the kit is built](explanation/architecture.md)

## Changes

What each release changed is in the [changelog](../../CHANGELOG.md).
