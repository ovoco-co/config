# Load the records on a schedule

The audit, the gate and the status reports judge the facts the CM database holds, so the facts
should be fresh. This guide runs the loaders once by hand, then schedules them in an Azure
Pipelines pipeline that runs each night.

```mermaid
flowchart LR
    schedule["Each night<br/>a scheduled pipeline"] --> loads["cm record load<br/>work-items, code, tags"]
    loads --> db["The CM database<br/>the facts, fresh"]
```

You need a workspace whose CM database is named and upgraded (see
[Your first workspace](../tutorials/first-workspace.md)), kept in your program's settings
repository.

If you're trying this in a new, empty folder, set the workspace up first:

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

## Step 1: run the loads by hand

Run the work items, then the code (each commit and pull request), then the tags, as the
[release audit tutorial](../tutorials/first-release-audit.md) does.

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

**Check:** each loader ends without an error, and says what it read.

## Step 2: see what the database holds

```bash
cm database status --counts
```

```powershell
cm database status --counts
```

**Check:** the command lists each table with the rows it holds for this workspace. The tables
of the work items, commits, pull requests and tags have rows.

## Step 3: sign in as the pipeline

A pipeline signs in to Azure DevOps with its own token, so it needs no person's. Set the
sign-in in the `[work_tracking]` section of `settings.toml`, and bring the change to the
settings repository by a pull request:

```text
[work_tracking]
auth = "pipeline"
```

The pipeline's identity, the project's build service, needs to read the repositories and the
work items. Give the CM database's password to the pipeline as a secret variable, never in a
file.

## Step 4: schedule the pipeline

Add a pipeline to the settings repository from a file like this one. It runs each night at two
o'clock UTC, whether or not anything changed, and installs the kit from your wheel folder first:

```text
schedules:
  - cron: "0 2 * * *"
    displayName: Each night
    branches:
      include: [main]
    always: true

trigger: none
pool:
  vmImage: ubuntu-latest

steps:
  - script: python -m pip install --no-index --find-links $(wheelFolder) cm-kit cmdb-kit
    displayName: Install the kit
  - script: |
      cm record load work-items
      cm record load code
      cm record load tags
    displayName: Load the records
    env:
      SYSTEM_ACCESSTOKEN: $(System.AccessToken)
      CM_DATABASE_PASSWORD: $(cmDatabasePassword)
```

**Check:** after its first night, the pipeline's run shows each loader's output, and
`cm database status --counts` shows the counts grown where the work went on.

## Next

The gate and the audit read what these loads keep. To run the gate on each pull request, print
its pipeline with `cm pipeline template`.
