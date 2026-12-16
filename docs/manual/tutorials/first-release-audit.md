# Your first release audit

In this tutorial you audit a release: the kit reads your repository's history from Azure
DevOps, then judges each commit the release's tag adds, and says whether the release may ship.
It takes about fifteen minutes.

An **audit** asks one question of each commit a release adds: did it reach the integration
branch through a completed pull request linked to an approved change? A **change** is a work
item of a change type (a Feature, unless your settings name others, or a Bug with no parent),
and it's **approved** once a person moved it to the Approved state. A commit that came this way
is **authorized**. One that didn't is **flagged** (unlinked, unapproved or unauthorized), and
the release fails the audit until a person accepts the commit, saying why, or the history is
put right.

```mermaid
flowchart LR
    ado["Azure DevOps<br/>commits, pull requests,<br/>tags, work items"] -- "cm record load" --> db["The CM database<br/>facts"]
    db -- "cm release audit" --> result["Each commit judged;<br/>the release passes or fails"]
```

## Before you start

This tutorial starts in a new, empty folder, with the same variables as
[Your first workspace](first-workspace.md#before-you-start). Your repository needs a tag on its
integration branch, `main`, for the release you audit; this tutorial calls it `v1.0`.

## Step 1: set up the workspace and the control day

These are the commands of [Your first workspace](first-workspace.md) and
[Your first decision](first-decision.md): the workspace, its database, and the day the rule
governs `main` from. Pick a day before the commits you want judged.

```bash
cm record start --name tutorial --collection "$ADO_COLLECTION" --project "$ADO_PROJECT" --repository "$ADO_REPOSITORY=main"
cm database settings --server "$SQL_SERVER" --port "$SQL_PORT" --cm-database "$SQL_DATABASE" --user "$SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline"
```

```powershell
cm record start --name tutorial --collection "$env:ADO_COLLECTION" --project "$env:ADO_PROJECT" --repository "$env:ADO_REPOSITORY=main"
cm database settings --server "$env:SQL_SERVER" --port "$env:SQL_PORT" --cm-database "$env:SQL_DATABASE" --user "$env:SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline"
```

**Check:** the last command says when `main` is controlled from:

```text
main is controlled from 2026-01-05, decided by Morgan Lee
```

## Step 2: load the history

Three loaders read what the audit judges into the CM database: the work items, the code (each
commit and pull request of `main`), and the tags.

```bash
cm record load work-items
cm record load code
cm record load tags
```

```powershell
cm record load work-items
cm record load code
cm record load tags
```

You can run the loaders again at any time to bring the facts up to date; a scheduled job
usually does.

## Step 3: audit the release

```bash
cm release audit v1.0
```

```powershell
cm release audit v1.0
```

**Check:** the audit starts `Release v1.0 since the start`, lists each commit the tag adds,
newest first, with its status, and ends with the result and the evidence file it wrote:

```text
...
Result: pass; commits 3, flagged 0, off branch 0
```

`since the start` means the audit compared the tag with no earlier release. Next time, name the
release before it with `--since v1.0`, and the audit judges only what the new release adds.

## What you did

You loaded a repository's history into the CM database and audited a release against it. The
evidence file under `output/evidence/` is the record an auditor asks for: what was judged, when,
and the result. When an audit fails, `cm governance findings v1.0` lists what to settle, and
[Your first decision](first-decision.md) shows how a person's decision is recorded.
