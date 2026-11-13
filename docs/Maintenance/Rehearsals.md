# Rehearsals

Empty the rehearsal workspaces and rebuild the rehearsal database, so the Installation and Configuration pages and the record work start again from the top. A rehearsal uses workspaces and a CM database of its own, apart from the system's. On Alpha, the database is the Dev database, where the kits may drop and create tables. The configuration management lead does this to rehearse the pages, or after a model change on a database that has not passed its cutover. The whole page is done on Alpha.

## Before You Begin

- The rehearsal workspaces, `<rehearsal-folder>` for cm-kit's and `<rehearsal-cmdb-folder>` for CMDB-kit's, each with its own settings file, and CMDB-kit's naming the rehearsal database, `<rehearsal-database>`. Read the `[database]` section of CMDB-kit's settings file before you start, and stop where it names the system's database.
- The rehearsal database marked `rebuildable = true` in the `database` section of CMDB-kit's settings file, and not past its cutover.
- A login allowed to back up the database, verify the backup, and drop and create its tables. Where the everyday login lacks the right to verify, the `rebuild_user` line names the login that has it, with its password set. See [Tokens](../Installation/Tokens.md).
- A terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).

## Backup

`cmdb rebuild` backs the database up and verifies the backup before it drops a table, so no step of its own is needed. Where the rehearsal's records are worth keeping, copy cm-kit's rehearsal store too, with `<rehearsal-folder>` as the workspace. See Copy cm-kit's Store And Settings File on [Backups And Restores](Backups-And-Restores.md).

## Workspaces

### cm-kit Dry Run

The dry run lists what the restart would empty, and leaves the folder as it was.

PowerShell:

```powershell
cm --workspace <rehearsal-folder> record restart --dry-run
```

Bash:

```bash
cm --workspace <rehearsal-folder> record restart --dry-run
```

The kit prints `Rows to empty:` with a line for each record type that has rows and their count, and says where a record type keeps a person's decision. Under `Output to empty:` it prints each file and folder of the output folder but `manual`. Under `Kept:` it prints `settings.toml` and each other file in the workspace. The last line is `Dry run: nothing emptied`.

### cm-kit Workspace

PowerShell:

```powershell
cm --workspace <rehearsal-folder> record restart
```

Bash:

```bash
cm --workspace <rehearsal-folder> record restart
```

The kit prints the same list, then `Copy the store first to keep the decisions. See Backups And Restores.` where a record type keeps a person's decision, then `Empty these? Type yes to go on:`. Type `yes` and press Enter. The kit prints `Emptied` with the count of record types and the output folder, then `Next:` and `Page:` with the first page to do again. Another answer prints `Nothing emptied`, leaves the folder as it was, and exits 0.

### CMDB-kit Dry Run

PowerShell:

```powershell
cmdb --workspace <rehearsal-cmdb-folder> restart --dry-run
```

Bash:

```bash
cmdb --workspace <rehearsal-cmdb-folder> restart --dry-run
```

The command prints `Would empty:` and a line for each file or folder, such as `trial/types.md` and `output/scripts`, and leaves the folder as it was. It keeps the settings file and the model's schema files. It keeps the source files in `trial\files`, as they arrived. It keeps the data files of the lists `cmdb start` kept, with each value you added, and the filled manual in `output\manual`. It empties the rest of `trial`, the data files of the other types, and the rest of `output`.

### CMDB-kit Workspace

PowerShell:

```powershell
cmdb --workspace <rehearsal-cmdb-folder> restart
```

Bash:

```bash
cmdb --workspace <rehearsal-cmdb-folder> restart
```

The command prints the same list, then asks `Type yes to empty these:`. Type `yes` and press Enter. Another answer prints `Not emptied: the answer was not yes`, and exits 2.

## Database

Type the database's name back after `--confirm`. The command backs the database up and verifies the backup, drops each table in `cm`, builds the tables, and loads the records from the data files.

PowerShell:

```powershell
cmdb --workspace <rehearsal-cmdb-folder> rebuild --confirm <rehearsal-database>
```

Bash:

```bash
cmdb --workspace <rehearsal-cmdb-folder> rebuild --confirm <rehearsal-database>
```

The command prints the backup's path, the count of statements it dropped and built with, and the load's lines. A warehouse in the same database keeps its `wh` tables, so rebuild it too, where the rehearsal goes on to the reports. See [Warehouse Rebuild](Warehouse-Rebuild.md).

## Examples

On the development computer, the restarts ran on copies of the test area's workspaces, `C:\cm-test\walk-116\rehearsal` and `C:\cm-test\walk-116\rehearsal-cmdb`. Each ran in a Windows PowerShell window that a pseudo-terminal drove, so the kit asked its question as in a window a person types in. The first answer was `no`.

```text
Rows to empty:
  work_item: 10
  work_item_state: 6
  ...
  control_change: 1 (a person's decision; no load brings it back)
  acceptance: 1 (a person's decision; no load brings it back)
Output to empty: C:\cm-test\walk-116\rehearsal\output
  decisions: 1 files
  evidence: 5 files
  records: 17 files
  reports: 6 files
Kept:
  settings.toml
Copy the store first to keep the decisions. See Backups And Restores.
Empty these? Type yes to go on: no
Nothing emptied
```

The answer `yes` then emptied the store and the output folder but `manual`.

```text
Empty these? Type yes to go on: yes
Emptied 15 record types and C:\cm-test\walk-116\rehearsal2\output
Next: Filled Manuals
Page: Filled Manuals
```

`cm record status` then read `0` in each row. `cmdb restart` was answered `yes` the same way, and its dry run afterward printed that the folder had `no step's results to empty`.

## Check

`cm --workspace <rehearsal-folder> record status` reads `0` in each row's `Rows` column. `cmdb --workspace <rehearsal-cmdb-folder> resume` names the first record page as next, and `cmdb --workspace <rehearsal-cmdb-folder> tables check` prints the database's name and `ready`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Left <path>: it is outside the workspace`, from `cmdb restart` | The settings file's model folder is outside the workspace, so the command keeps that folder as it is | Leave it. To restart the records too, name the workspace's own `model` folder on the `folder` line of the `model` section, then restart again |
| The database's name in the dry run or the rebuild is the system's | CMDB-kit's settings file names the system's database | Stop, and correct the rehearsal workspace's settings file |
| `The settings file does not mark <rehearsal-database> rebuildable` | The `database` section has no `rebuildable = true` | Add the line, for a rehearsal database alone |
| `RESTORE VERIFYONLY`, then `CREATE DATABASE permission denied in database 'master'` | The login backed the database up and may not verify the backup | Add the `rebuild_user` line naming a login with the `dbcreator` role, and set its password |
| `record.db is in use by another run` | A kit command is running in the rehearsal workspace | Wait for it to end, and run the restart again |
| `No terminal to ask; give --yes to empty without the question` | The command ran in a script or a pipeline, where it cannot ask | Add `--yes` |
| `Could not remove <path>; close the program that has it open` | Another program, such as a spreadsheet, has a file in the output folder open. The rows are already emptied | Close that program, then run the command again to remove what is left |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away. The store and the output folder are as they were |
