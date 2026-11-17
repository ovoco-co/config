# Rehearsals

Empty the rehearsal workspaces and rebuild the rehearsal database, so the Installation and Configuration pages and the record work start again from the top. A rehearsal empties the workspaces you name and rebuilds the CM database that CMDB-kit's settings file names, from the data files. On Alpha, the database is the Dev database, where the kits may drop and create tables. The configuration management lead does this to rehearse the pages, or after a model change on a database that has not passed its cutover. The whole page is done on Alpha. After this page, the workspaces you named are empty, and the database has the tables and records of the data files.

## Before You Begin

- The rehearsal workspaces, `<rehearsal-folder>` for cm-kit's and `<rehearsal-cmdb-folder>` for CMDB-kit's, each with its own settings file, and CMDB-kit's naming the rehearsal database, `<rehearsal-database>`. Read the `[database]` section of CMDB-kit's settings file before you start, and stop where it names a database past its cutover.
- The rehearsal database marked `rebuildable = true` in the `database` section of CMDB-kit's settings file, and not past its cutover.
- A login allowed to back up the database, verify the backup, and drop and create its tables. Where the everyday login lacks the right to verify, the `rebuild_user` line names the login that has it, with its password set. See [Tokens](../Installation/Tokens.md).
- A terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).

## Backup

`cmdb rebuild` backs the database up and verifies the backup before it drops a table, so no step of its own is needed. Where the rehearsal's records are worth keeping, copy cm-kit's rehearsal store too, with `<rehearsal-folder>` as the workspace. See Copy cm-kit's Store And Settings File on [Backups](Backups.md).

## Workspaces

### cm-kit Dry Run

The dry run lists what the restart would empty, and leaves the folder as it was.

PowerShell:

```powershell
cm --workspace <rehearsal-folder> record restart --dry-run
```

Git Bash:

```bash
cm --workspace <rehearsal-folder> record restart --dry-run
```

The kit shows `Rows to empty:` with a line for each record type that has rows and their count, and says where a record type keeps a person's decision. Under `Output to empty:` it shows each file and folder of the output folder but `manual`. Under `Kept:` it shows `settings.toml` and each other file in the workspace. The last line is `Dry run: nothing emptied`.

### cm-kit Workspace

PowerShell:

```powershell
cm --workspace <rehearsal-folder> record restart
```

Git Bash:

```bash
cm --workspace <rehearsal-folder> record restart
```

The kit shows the same list, then `Copy the store first to keep the decisions. See Backups And Restores.` where a record type keeps a person's decision, then `Empty these? Type yes to go on:`. Type `yes` and press Enter. The kit shows `Emptied` with the count of record types and the output folder, then `Next:` and `Page:` with the first page to do again. Another answer shows `Nothing emptied`, leaves the folder as it was, and exits 1.

### CMDB-kit Dry Run

PowerShell:

```powershell
cmdb --workspace <rehearsal-cmdb-folder> restart --dry-run
```

Git Bash:

```bash
cmdb --workspace <rehearsal-cmdb-folder> restart --dry-run
```

The command shows `Would empty:` and a line for each file or folder, such as `trial/types.md` and `output/scripts`, and leaves the folder as it was. It keeps the settings file and the model's schema files. It keeps the source files in `trial\files`, as they arrived. It keeps the data files of the lists `cmdb start` kept, with each value you added, and the filled manual in `output\manual`. It empties the rest of `trial`, the data files of the other types, and the rest of `output`.

### CMDB-kit Workspace

PowerShell:

```powershell
cmdb --workspace <rehearsal-cmdb-folder> restart
```

Git Bash:

```bash
cmdb --workspace <rehearsal-cmdb-folder> restart
```

The command shows the same list, then asks `Type yes to empty these:`. Type `yes` and press Enter. Another answer shows `Not emptied: the answer was not yes`, and exits 2.

## Database

Type the database's name back after `--confirm`. The command backs the database up and verifies the backup, drops each table in `cm`, builds the tables, and loads the records from the data files.

PowerShell:

```powershell
cmdb --workspace <rehearsal-cmdb-folder> rebuild --confirm <rehearsal-database>
```

Git Bash:

```bash
cmdb --workspace <rehearsal-cmdb-folder> rebuild --confirm <rehearsal-database>
```

The command shows the backup's path, the count of statements it dropped and built with, and the load's lines. A warehouse in the same database keeps its `wh` tables, so rebuild it too, where the rehearsal goes on to the reports. See [Warehouse Rebuild](Warehouse-Rebuild.md).

## Examples

On the development computer, the rehearsal ran on the system's own workspaces and its CM database, since that computer has no real records. Each workspace was copied whole into `C:\cm\backups\2026-11-14-121` first, and put back from the copy at the end.

The cm-kit restart ran in `C:\cm\projects\proto-workspace`, in a PowerShell window, with the answer typed at its question. The answer `no` left the store as it was.

```text
Copy the store first to keep the decisions. See Backups And Restores.
Empty these? Type yes to go on: Nothing emptied
```

The command exited 1. The answer `yes` emptied the store and the output folder, and the command exited 0.

```text
  control_change: 1 (a person's decision; no load brings it back)
  ...
Output to empty: C:\cm\projects\proto-workspace\output
  bundles: 7 files
  decisions: 1 files
  evidence: 50 files
  records: 17 files
  reports: 278 files
  scripts: 1 files
Kept:
  cmmi-evidence.md
  inputs
  ...
  settings.toml
  svd
Copy the store first to keep the decisions. See Backups And Restores.
Empty these? Type yes to go on: Emptied 54 record types and C:\cm\projects\proto-workspace\output
Next: Filled Manuals
Page: Filled Manuals
```

`cm record status` then read `0` in each row, and the output folder had `manual` alone.

In `C:\cm\projects\cmdb-workspace`, CMDB-kit's dry run in Git Bash listed `output/exchange`, `output/scripts`, and the data files of the types `cmdb start` did not keep, and exited 0. The restart in a PowerShell window, answered `yes`, exited 0. The `model\data` folder went from 208 data files to the 121 of the kept lists, and the `trial` folder was gone. `cmdb resume` then named `Next: Record Collection, Schema Fit, under Site Paperwork: trial/files has no file`.

The rebuild in Git Bash backed the database up, dropped and built the tables, and loaded the kept lists.

```text
$ cmdb --workspace C:/cm/projects/cmdb-workspace rebuild --confirm CM
CM: backed up to C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\CM_20261114T211620.bak, verified
CM: dropped with 878 statements, built with 4484
readiness_kind: added 4, changed 0, links 0
role_kind: added 16, changed 0, links 0
...
platform_role: added 3, changed 0, links 0
CM: added 731, changed 0, links 0
```

`cmdb tables check` showed `CM: ready`. With the workspace's full data files put back, the same rebuild in PowerShell ended with `CM: added 2531, changed 0, links 58`.

## Check

`cm --workspace <rehearsal-folder> record status` reads `0` in each row's `Rows` column. `cmdb --workspace <rehearsal-cmdb-folder> resume` names the first record page as next, and `cmdb --workspace <rehearsal-cmdb-folder> tables check` shows the database's name and `ready`.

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
