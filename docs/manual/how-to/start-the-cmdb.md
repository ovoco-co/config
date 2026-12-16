# Start the CMDB and cut over

The **CMDB** keeps the program's configuration items (systems, software, versions, baselines,
documents and more) as records in the CM database, in the `cm` schema beside the kit's own
tables. It starts from records kept in files, which a team reviews like code. The **cutover**
is the day the database becomes the master record: from then on, the records change in the
database, and the files are no longer loaded over it.

```mermaid
flowchart LR
    files["Records in files<br/>reviewed like code"] -- "cm cmdb records load" --> db["The cm schema<br/>of the CM database"]
    db -- "cm cmdb cutover record" --> master["The database is the master record"]
```

You need a workspace whose CM database is named and upgraded, as in
[Your first workspace](../tutorials/first-workspace.md). The CMDB signs in to the same
database, as the workspace's `[database]` section says.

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

## Step 1: start the CMDB

```bash
cm cmdb start
```

```powershell
cm cmdb start
```

**Check:** the command adds the `cmdb` section, copies the kit's model into the workspace's
`cmdb` folder with the records of each list type (the kinds, statuses and levels the other
records choose from), and leaves the other types empty for your records:

```text
...
Kept 117 list types; left empty 134 types to fill
```

## Step 2: build the tables

`--dry-run` prints the statements first. On your program's database, take a backup before you
apply them: the kit checks the newest backup is later than the last write, and refuses
otherwise. This test database has no backup, so the check is skipped here:

```bash
cm cmdb tables apply --dry-run
cm cmdb tables apply --no-backup-check
```

```powershell
cm cmdb tables apply --dry-run
cm cmdb tables apply --no-backup-check
```

**Check:** `cm cmdb tables check` finds nothing the database lacks.

## Step 3: load the records

Check the records in the files, then make the tables match them:

```bash
cm cmdb records check
cm cmdb records load
```

```powershell
cm cmdb records check
cm cmdb records load
```

**Check:** the records check finds no fault, and the load names each table it added rows to.
Load as often as the files change, until the cutover.

## Step 4: record the cutover

Once the team has agreed the database is the master record, record the cutover. Type the
database's name back, to say you mean it:

```bash
cm cmdb cutover record --by "Morgan Lee" --note "Agreed at the configuration control board" --confirm "$SQL_DATABASE"
```

```powershell
cm cmdb cutover record --by "Morgan Lee" --note "Agreed at the configuration control board" --confirm "$env:SQL_DATABASE"
```

**Check:** from now on, a load from the files is refused, naming the cutover, so the files
can't undo a change made in the database. The command exits 2:

```bash
# exits 2: the files are no longer the record
cm cmdb records load
```

```powershell
# exits 2: the files are no longer the record
cm cmdb records load
```

## Next

After the cutover, records change by working sets: export one with `cm cmdb sets export`, edit
it, and bring it back with `cm cmdb sets amend`. `cm cmdb cutover clear` takes the cutover back
where it was recorded by mistake.
