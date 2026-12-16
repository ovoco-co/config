# Your first decision

In this tutorial you record a decision in the CM database: the day from which the kit's rule
governs your repository's integration branch. You try it first without writing anything, then
record it, then read back the policy in effect. It takes about ten minutes.

A **decision** is something a person decided that the kit must remember: who decided it, when,
and why. The kit keeps every decision in the CM database, and SQL Server keeps each earlier
version of it, so a changed decision never loses what it said before.

The **control day** is the first day the kit's rule governs a branch: from that day, every
commit on the integration branch must come through an approved pull request, or be accepted
by a person who says why. Commits before it are history the rule doesn't judge. You record
the day once it has come, so it's today or a day before; the kit refuses a day still to come.

```mermaid
flowchart LR
    person["A person decides<br/>the day, and why"] --> cm["cm governance control"]
    cm --> db["The CM database<br/>records.control_change"]
    db --> gate["The gate judges commits<br/>from that day on"]
```

## Before you start

This tutorial starts in a new, empty folder, with the same variables as
[Your first workspace](first-workspace.md#before-you-start): your test SQL Server and an empty
database on it, and your Azure DevOps collection, project and repository. Set them first.

## Step 1: set up the workspace

These are the commands of [Your first workspace](first-workspace.md), in one go:

```bash
cm record start --name tutorial --collection "$ADO_COLLECTION" --project "$ADO_PROJECT" --repository "$ADO_REPOSITORY=main"
cm database settings --server "$SQL_SERVER" --port "$SQL_PORT" --cm-database "$SQL_DATABASE" --user "$SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
```

```powershell
cm record start --name tutorial --collection "$env:ADO_COLLECTION" --project "$env:ADO_PROJECT" --repository "$env:ADO_REPOSITORY=main"
cm database settings --server "$env:SQL_SERVER" --port "$env:SQL_PORT" --cm-database "$env:SQL_DATABASE" --user "$env:SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
```

**Check:** the last command ends with `Ran migration` and the kit's latest migration.

## Step 2: try the decision without writing it

Every command that records a decision takes `--dry-run`, which checks what you gave and writes
nothing. Say who decided, why, and the part of the CM plan that names the day:

```bash
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline" --plan "CM plan 4.2" --dry-run
```

```powershell
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline" --plan "CM plan 4.2" --dry-run
```

**Check:** the command says what it would record, and that it wrote nothing:

```text
main is controlled from 2026-01-05, decided by Morgan Lee
Dry run: nothing written
```

## Step 3: record the decision

Run it again without `--dry-run`:

```bash
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline" --plan "CM plan 4.2"
```

```powershell
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline" --plan "CM plan 4.2"
```

**Check:** the same line, with no dry-run line after it. The decision is now a row of
`records.control_change`, with the account you signed in to your computer with beside the name
you gave.

## Step 4: read the policy in effect

With no day, the command prints the policy the gate applies to the branch today:

```bash
cm governance control
```

```powershell
cm governance control
```

**Check:** the control line names your decision; the other parts have none yet:

```text
Policy in effect on main
Control: from 2026-01-05, decided by Morgan Lee; plan CM plan 4.2
Report period: none
Closed release: none
Acceptances: none
```

## What you did

You recorded a decision with its person, reason and source in the CM database, and read back
the policy it sets. The other decisions the kit records (accepting a commit, closing an
audited release, a report period) work the same way: try with `--dry-run`, record, read back.
They're listed under `cm governance` in the [command reference](../reference/commands.md), and
their tables in the [tables reference](../reference/tables.md).
