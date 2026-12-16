# Upgrade the kit

A new release of the kit comes as wheels, the Python packages `pip` installs. Upgrading takes
three parts: install the new wheels, pin each workspace to them, and run the CM database's new
migrations, if the release has any. Each part says what it would change before it changes it.

```mermaid
flowchart LR
    wheels["Install the new wheels<br/>pip install"] --> pin["Pin the workspace<br/>cm workspace upgrade"]
    pin --> db["Migrate the CM database<br/>cm database upgrade"]
```

You need the release's wheel folder, and a workspace whose CM database is named (see
[Your first workspace](../tutorials/first-workspace.md)). The database's migrations need a
login that may change its tables; ask your database administrator which to use.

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

## Step 1: install the new wheels

Install from the release's wheel folder, with no other source, into the Python environment the
kit runs in. `cm-kit` brings `kit-core` with it; add `cm-kit-platform` where your program uses
the platform module. These commands are for you to run, not the test that runs this guide:

```text
Bash:
python -m pip install --no-index --find-links /path/to/wheels --upgrade cm-kit cmdb-kit
```

```text
PowerShell:
python -m pip install --no-index --find-links C:\path\to\wheels --upgrade cm-kit cmdb-kit
```

**Check:** `cm --version` prints the new version.

## Step 2: pin the workspace

See what the upgrade would change, then make the change:

```bash
cm workspace upgrade --dry-run
cm workspace upgrade
```

```powershell
cm workspace upgrade --dry-run
cm workspace upgrade
```

**Check:** the command names the version `workspace.toml` now pins, or says there's nothing to
upgrade where it pins this version already. A workspace pinned to a later version than the one
installed is refused: install that version, or the later one, first.

## Step 3: migrate the CM database

List the migrations the database lacks, then run them:

```bash
cm database upgrade --dry-run
cm database upgrade
```

```powershell
cm database upgrade --dry-run
cm database upgrade
```

**Check:** the command lists each migration it ran, or says the database is at the latest:

```text
cm_tutorial: records is at the latest migration
```

Every workspace on the same CM database shares its migrations, so one upgrade serves them all.
A workspace whose kit is older than its database's migrations is refused until its kit is
upgraded too.

## Step 4: share the pin

`workspace.toml` is kept with the workspace. Bring the change to its repository by a pull
request, so everyone working there runs the same kit.
