# Rehearsals

Clear the rows of each rehearsal workspace's store and the files of its output folder, and rebuild the rehearsal database, so the Installation and Configuration pages and the record work start again from the top. A rehearsal clears the workspaces you name and rebuilds the CM database that CMDB-kit's settings file names, from the data files. On Alpha, the database is the Dev database, where the kits may drop and create tables. The configuration management lead does this to rehearse the pages, or after a model change on a database that has not passed its cutover. The whole page is done on Alpha. After this page, the store of each workspace you named has zero rows, its output folder keeps the `manual` folder alone, and the database has the tables and records of the data files.

## Before You Begin

- The rehearsal workspaces, `<rehearsal-folder>` for cm-kit's and `<rehearsal-cmdb-folder>` for CMDB-kit's, each with its own settings file, and CMDB-kit's naming the rehearsal database, `<rehearsal-database>`. Read the `[database]` section of CMDB-kit's settings file before you start, and stop where it names a database past its cutover.
- The rehearsal database marked `rebuildable = true` in the `database` section of CMDB-kit's settings file, and not past its cutover.
- A login allowed to back up the database, verify the backup, and drop and create its tables. Where the everyday login lacks the right to verify, the `rebuild_user` line names the login that has it, with its password set. See [Tokens](../Installation/Tokens.md).
- A terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).

## Backup

`cm cmdb rebuild` backs the database up and verifies the backup before it drops a table, so the rebuild step covers the database's backup. To keep the rehearsal's records, copy cm-kit's rehearsal store too, with `<rehearsal-folder>` as the workspace. See Copy cm-kit's Store And Settings File on [Backups](Backups.md).

## Workspaces

### cm-kit Dry Run

The dry run lists the rows and the output files the restart would delete, and leaves the folder as it was.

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

The kit shows the same list, then `Copy the store first to keep these records. See Backups.` where a record type keeps a person's decision or the kit's own record of a run, then `Empty these? Type yes to go on:`. Type `yes` and press Enter. The kit shows `Emptied` with the count of record types and the output folder, then `Next:` and `Page:` with the first page to do again. Another answer shows `Nothing emptied`, leaves the folder as it was, and exits 1.

### CMDB-kit Dry Run

PowerShell:

```powershell
cm cmdb --workspace <rehearsal-cmdb-folder> restart --dry-run
```

Git Bash:

```bash
cm cmdb --workspace <rehearsal-cmdb-folder> restart --dry-run
```

The command shows `Would empty:` and a line for each file or folder, such as `trial/types.md` and `output/scripts`, and leaves the folder as it was. It keeps the settings file and the model's schema files. It keeps the source files in `trial\files`, as they arrived. It keeps the data files of the lists `cm cmdb start` kept, with each value you added, and the filled manual in `output\manual`. It empties the rest of `trial`, the data files of the other types, and the rest of `output`.

### CMDB-kit Workspace

PowerShell:

```powershell
cm cmdb --workspace <rehearsal-cmdb-folder> restart
```

Git Bash:

```bash
cm cmdb --workspace <rehearsal-cmdb-folder> restart
```

The command shows the same list, then asks `Type yes to empty these:`. Type `yes` and press Enter. Another answer shows `Not emptied: the answer was not yes`, and exits 2.

### Another Trial

Put another trial in CMDB-kit's workspace in place of the one there, such as the finished trial in place of a copy taken before it. Do this before the cutover, also when the replaced trial's records are in the data files and the database. `<other-trial-folder>` is the folder of the trial to keep, with its `data`, `files`, and `text` folders.

`cm cmdb restart` deletes what was written in the workspace since the trial began, such as draft records Codex is still writing. Copy any such work outside the workspace first. The restart also removes each record in the data folder but the lists, so copy any record you added there by hand too.

Back up the database first.

PowerShell:

```powershell
cd <cmdb-workspace-folder>
cm cmdb backup
```

Git Bash:

```bash
cd <cmdb-workspace-folder>
cm cmdb backup
```

The command verifies the backup, then shows its file's path. Then clear the workspace's rows and output files with the two restart steps above, CMDB-kit Dry Run and CMDB-kit Workspace, with `<cmdb-workspace-folder>` in place of `<rehearsal-cmdb-folder>`. Then copy the trial in whole, so each record's source names a file that is there, and check it.

PowerShell:

```powershell
cd <cmdb-workspace-folder>
robocopy <other-trial-folder> trial /E
(Get-ChildItem trial\data -File -Filter *.json).Count
cm cmdb trial check
cm cmdb records check --from trial\data
```

Git Bash:

```bash
cd <cmdb-workspace-folder>
cp -r <other-trial-folder>/. trial/
ls trial/data/*.json | wc -l
cm cmdb trial check
cm cmdb records check --from trial/data
```

`robocopy` lists the files it copied. The count is the count of record types the trial has. `cm cmdb trial check` ends with `Checked <count> values: 0 not on their lines, 0 records with no Source`. `cm cmdb records check` ends with `<count> records, no finding`, and exits 0. Then take the trial's records into the data folder. See First Workbook on Workbooks, in CMDB-kit's User Guide. Then make the database match the data files.

PowerShell:

```powershell
cm cmdb records load --dry-run
cm cmdb records load
```

Git Bash:

```bash
cm cmdb records load --dry-run
cm cmdb records load
```

The dry run lists each change, among them the rows the replaced trial loaded, which the load removes. The load makes the CM tables match the data files.

## Database

Type the database's name back after `--confirm`. The command backs the database up and verifies the backup, drops each table in `cm`, builds the tables, and loads the records from the data files.

PowerShell:

```powershell
cm cmdb --workspace <rehearsal-cmdb-folder> rebuild --confirm <rehearsal-database>
```

Git Bash:

```bash
cm cmdb --workspace <rehearsal-cmdb-folder> rebuild --confirm <rehearsal-database>
```

The command shows the backup's path, the count of statements it dropped and built with, and the load's lines. A warehouse in the same database keeps its `wh` tables, so rebuild it too, where the rehearsal goes on to the reports. See [Warehouse Rebuild](Warehouse-Rebuild.md).

## Examples

On the development computer, the rehearsal ran on the system's own workspaces and its CM database, since that computer's records are test records. Each workspace was copied whole into `C:\cm\backups\2026-11-14-121` first, and put back from the copy at the end.

The cm-kit restart ran in `C:\cm\projects\proto-workspace`, in a PowerShell window, with the answer typed at its question. The answer `no` left the store as it was.

```text
Copy the store first to keep these records. See Backups.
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
Copy the store first to keep these records. See Backups.
Empty these? Type yes to go on: Emptied 54 record types and C:\cm\projects\proto-workspace\output
Next: Filled Manuals
Page: Filled Manuals
```

`cm record status` then read `0` in each row, and the output folder had `manual` alone.

In `C:\cm\projects\cmdb-workspace`, CMDB-kit's dry run in Git Bash listed `output/exchange`, `output/scripts`, and the data files of the types `cm cmdb start` did not keep, and exited 0. The restart in a PowerShell window, answered `yes`, exited 0. The `model\data` folder went from 208 data files to the 121 of the kept lists, and the `trial` folder was gone. `cm cmdb resume` then named `Next: Record Collection, Schema Fit, under Site Paperwork: trial/files has no file`.

The rebuild in Git Bash backed the database up, dropped and built the tables, and loaded the kept lists.

```text
$ cm cmdb --workspace C:/cm/projects/cmdb-workspace rebuild --confirm CM
CM: backed up to C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\CM_20261114T211620.bak, verified
CM: dropped with 878 statements, built with 4484
readiness_kind: added 4, changed 0, links 0
role_kind: added 16, changed 0, links 0
...
platform_role: added 3, changed 0, links 0
CM: added 731, changed 0, links 0
```

`cm cmdb tables check` showed `CM: ready`. With the workspace's full data files put back, the same rebuild in PowerShell ended with `CM: added 2531, changed 0, links 58`.

## Check

`cm --workspace <rehearsal-folder> record status` reads `0` in each row's `Rows` column. `cm cmdb --workspace <rehearsal-cmdb-folder> resume` names the first record page as next, and `cm cmdb --workspace <rehearsal-cmdb-folder> tables check` shows the database's name and `ready`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Left <path>: it is outside the workspace`, from `cm cmdb restart` | The settings file's model folder is outside the workspace, so the command keeps that folder as it is | Leave it. To restart the records too, name the workspace's own `model` folder on the `folder` line of the `model` section, then restart again |
| The database's name in the dry run or the rebuild is the system's | CMDB-kit's settings file names the system's database | Stop, and correct the rehearsal workspace's settings file |
| `The settings file does not mark <rehearsal-database> rebuildable` | The `database` section lacks the line `rebuildable = true` | Add the line, for a rehearsal database alone |
| `RESTORE VERIFYONLY`, then `CREATE DATABASE permission denied in database 'master'` | The login backed the database up and may not verify the backup | Add the `rebuild_user` line naming a login with the `dbcreator` role, and set its password |
| `record.db is in use by another run` | A kit command is running in the rehearsal workspace | Wait for it to end, and run the restart again |
| `No terminal to ask; give --yes to empty without the question` | The command ran in a script or a pipeline, where it cannot ask | Add `--yes` |
| `Could not remove <path>; close the program that has it open` | Another program, such as a spreadsheet, has a file in the output folder open. The rows are already emptied | Close that program, then run the command again to remove what is left |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away. The store and the output folder are as they were |
