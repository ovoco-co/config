# Your first workspace

In this tutorial you make a workspace, point it at a CM database, and build the kit's tables
in that database. It takes about ten minutes. At the end, `cm database status` tells you the
database is ready for the kit's records.

A **workspace** is a folder with the kit's settings for one program. The **CM database** is the
SQL Server database where the kit keeps its records: the decisions people make, and the facts
it reads from Azure DevOps.

```mermaid
flowchart LR
    folder["Your workspace folder<br/>settings.toml"] --> ado["Azure DevOps<br/>your repository"]
    folder --> sql["SQL Server<br/>the CM database"]
```

## Before you start

You need:

1. **The kit installed**, so that `cm --version` prints its version.
2. **A test SQL Server**, and an empty database on it for this tutorial. Ask your database
   administrator for one, or run SQL Server 2022 in a container on your own computer.
3. **An Azure DevOps project with a Git repository**, and a personal access token with
   **Code (Read)**. The kit reads each repository's settings from the server.

Use a test server, not your program's real one: this tutorial signs in without checking the
server's certificate, which only a test server should allow.

Open a terminal in a new, empty folder, and set these variables to your own values. The kit
never writes a password or a token into a file; it reads them from these variables.

```text
Bash:
export SQL_SERVER=localhost
export SQL_PORT=1433
export SQL_USER=sa
export SQL_DATABASE=cm_tutorial
export CM_DATABASE_PASSWORD='the SQL login password'
export ADO_COLLECTION=https://dev.azure.com/your-organization
export ADO_PROJECT=YourProject
export ADO_REPOSITORY=your-repository
export CM_TOKEN='your personal access token'
```

```text
PowerShell:
$env:SQL_SERVER = "localhost"
$env:SQL_PORT = "1433"
$env:SQL_USER = "sa"
$env:SQL_DATABASE = "cm_tutorial"
$env:CM_DATABASE_PASSWORD = "the SQL login password"
$env:ADO_COLLECTION = "https://dev.azure.com/your-organization"
$env:ADO_PROJECT = "YourProject"
$env:ADO_REPOSITORY = "your-repository"
$env:CM_TOKEN = "your personal access token"
```

## Step 1: start the workspace

Name the workspace, your collection and project, and the repository with the branch its pull
requests complete into:

```bash
cm record start --name tutorial --collection "$ADO_COLLECTION" --project "$ADO_PROJECT" --repository "$ADO_REPOSITORY=main"
```

```powershell
cm record start --name tutorial --collection "$env:ADO_COLLECTION" --project "$env:ADO_PROJECT" --repository "$env:ADO_REPOSITORY=main"
```

**Check:** the folder now has `settings.toml` and `workspace.toml`, and the command ends with
the next steps:

```text
Wrote settings.toml
...
Next: cm database settings --server <server> --cm-database <name>, to name the CM database
```

## Step 2: name the CM database

Tell the workspace which server and database hold its records, and which variable holds the
password:

```bash
cm database settings --server "$SQL_SERVER" --port "$SQL_PORT" --cm-database "$SQL_DATABASE" --user "$SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
```

```powershell
cm database settings --server "$env:SQL_SERVER" --port "$env:SQL_PORT" --cm-database "$env:SQL_DATABASE" --user "$env:SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
```

`--certificate none` accepts a connection that isn't encrypted. A real server has a
certificate: you name the file of the authority that signed it instead, and the kit checks it.

**Check:** the command prints the `[database]` section it added to `settings.toml`, and the
`certificate` line it added to `cm-local.toml`, the file for what belongs to this computer
alone.

## Step 3: build the kit's tables

```bash
cm database upgrade
```

```powershell
cm database upgrade
```

The kit runs its numbered **migrations** in order. Each one adds tables to the database, and
the database remembers which have run, so running the command again changes nothing.

**Check:** the command lists each migration as it runs it:

```text
Ran migration 2, governance records
Ran migration 3, release records
...
Ran migration 10, more facts
```

## Step 4: see the database is ready

```bash
cm database status
```

```powershell
cm database status
```

**Check:** the migration the database is at is the latest the kit knows, and nothing is
waiting:

```text
cm_tutorial: records is at migration 10; cm-kit knows 10
```

## What you did

You made a workspace whose `settings.toml` names your Azure DevOps project and repository and
your CM database, and you built the kit's tables in that database. The tables are listed in
the [tables reference](../reference/tables.md), and every command in the
[command reference](../reference/commands.md).
