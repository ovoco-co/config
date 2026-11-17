# Backups And Restores

Copy the system's records to a safe place, and put a copy back when a record is lost or damaged. The CM database has CMDB-kit's records and, in the schema `wh`, the warehouse, so a backup of the database covers both. cm-kit's store, `record.db`, has the decisions recorded with a command, which no load makes again, and the workspace's evidence files and transfer manifests are written once. The configuration management lead does this on a schedule, after each transfer request and each receipt, and before each CMDB-kit amend, which refuses until the database has a full backup since its last write.

## Before You Begin

- A terminal set up for the kits, and a time when no kit command is running in the workspaces. See [Workspaces](../Installation/Workspaces.md).
- A folder to keep the copies in, on another disk or a drive that is backed up. `<backup-folder>` is the folder for this copy, such as a folder named for the day.

## Database Backup

### Bravo

Do this on Bravo.

Back up the CM database with CMDB-kit. The command backs up the database with a checksum, reads the backup back to verify it, and needs a login that may back up the database and create a database, which verifying needs. Where the everyday login lacks those rights, the `rebuild_user` line of CMDB-kit's settings file names the login that has them, and its password goes in `CMDB_REBUILD_PASSWORD`. See [Tokens](../Installation/Tokens.md).

PowerShell:

```powershell
cmdb backup
```

Git Bash:

```bash
cmdb backup
```

The command prints the database's name, `backed up to`, the file's path on the SQL Server computer, and `verified`. The file goes to the folder the `backup_folder` line of CMDB-kit's settings file names, or the server's default backup folder. Keep the printed path and the time with your records, since your computer may not read that folder.

### Alpha

Do this on Alpha.

On Alpha the DBA group backs up the CM databases on the shared service, and the kits' service account has no right to back them up. Before an amend, ask the DBA group for a full backup of `<cm-database>`, and keep the time they give you with your records.

## File Copies

### Backup Folder

Make the folder for this copy, with a folder named `output` in it. Without it, PowerShell copies the store to a file with the folder's name.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <backup-folder>\output
```

Git Bash:

```bash
mkdir -p <backup-folder>/output
```

PowerShell prints the folder it made, and Bash prints no line.

### Store And Settings File

Copy `record.db` and `settings.toml`. With the settings file, the copy can be put back in another folder with no other file at hand.

PowerShell:

```powershell
Copy-Item <workspace-folder>\record.db, <workspace-folder>\settings.toml <backup-folder>
```

Git Bash:

```bash
cp <workspace-folder>/record.db <workspace-folder>/settings.toml <backup-folder>
```

The command prints no line, and the backup folder has both files.

### Evidence Files And Transfer Manifests

Copy the `evidence` and `transfers` folders of the workspace's `output` folder, each where it is there. A workspace that has run no gate or audit has no `evidence` folder, and one that has made no transfer has no `transfers` folder. A copy into the same backup folder a second time takes the place of the first, so use a folder for each day you want to keep.

PowerShell:

```powershell
"evidence", "transfers" | Where-Object { Test-Path <workspace-folder>\output\$_ } | ForEach-Object { Copy-Item -Recurse -Force <workspace-folder>\output\$_ <backup-folder>\output }
```

Git Bash:

```bash
for f in evidence transfers; do if [ -d <workspace-folder>/output/$f ]; then cp -r <workspace-folder>/output/$f <backup-folder>/output; fi; done
```

The command prints no line.

### Report Files

A load's report file describes one load and is written once. A CSV report can be made again by its command, but with another time in its name and in its `As of` column. Where a report was filed with an audit or a release, keep it with that audit's records. To keep the others as they were printed, copy the folder.

PowerShell:

```powershell
if (Test-Path <workspace-folder>\output\reports) { Copy-Item -Recurse -Force <workspace-folder>\output\reports <backup-folder>\output }
```

Git Bash:

```bash
if [ -d <workspace-folder>/output/reports ]; then cp -r <workspace-folder>/output/reports <backup-folder>/output; fi
```

The command prints no line.

### ATC Evidence Store

Where the domain runs ATC, copy its evidence store, which is written once too. `<evidence-store>` is the folder the `evidence_store` line of cm-kit's settings file names. A path with no drive on that line is a folder in the workspace, so a line that reads `atc-evidence` means `<workspace-folder>\atc-evidence`. Copy the store this way wherever it is, in the workspace, on another disk, or on a shared drive.

PowerShell:

```powershell
if (Test-Path <evidence-store>) { New-Item -ItemType Directory -Force <backup-folder>\atc-evidence-store | Out-Null; Copy-Item -Recurse -Force <evidence-store>\* <backup-folder>\atc-evidence-store }
```

Git Bash:

```bash
if [ -d <evidence-store> ]; then mkdir -p <backup-folder>/atc-evidence-store && cp -r <evidence-store>/. <backup-folder>/atc-evidence-store; fi
```

The command shows no line. The backup has the store's contents in a folder named `atc-evidence-store`, whatever the store's own folder is named. So a store whose folder is named `evidence` stays apart from the kit's evidence files, which are in the backup's `output\evidence`.

Where the evidence store is on a drive that is backed up each day, as Alpha's data disk is, ask whether that backup keeps each run. If it does, leave this step to it.

## Backup Check

### Store Copy

Put the copied `record.db` and `settings.toml` in an empty folder, `<check-folder>`, such as `check` beside the backup folder, and compare its row counts with the workspace's.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <check-folder>
Copy-Item <backup-folder>\record.db, <backup-folder>\settings.toml <check-folder>
Compare-Object (cm --workspace <workspace-folder> record status) (cm --workspace <check-folder> record status)
```

Git Bash:

```bash
mkdir -p <check-folder>
cp <backup-folder>/record.db <backup-folder>/settings.toml <check-folder>
diff <(cm --workspace <workspace-folder> record status) <(cm --workspace <check-folder> record status)
```

The comparison shows no line when the counts are the same. It shows each row that differs, where a load or another command wrote to the workspace since the copy. To read the copy's counts alone, run `cm --workspace <check-folder> record status`. The kit read the copied `settings.toml` to show them, so that copy is whole too.

The `--workspace` option names the folder a command reads, and it comes before the `CM_WORKSPACE` variable where your terminal has that set.

### File Copies

Compare each file under `evidence` and `transfers` in the workspace with the backup's, by its SHA-256 hash. A hash is a short text worked out from a file's contents, and files with the same hash have the same contents. In PowerShell the first line makes a short command, `$list`, which prints the hash and the name of each file under the two folders of the folder you give it.

PowerShell:

```powershell
$list = { param($folder) Push-Location $folder; Get-ChildItem -Recurse -File evidence, transfers -ErrorAction SilentlyContinue | Get-FileHash | ForEach-Object { $_.Hash + " " + (Resolve-Path -Relative $_.Path) }; Pop-Location }
Compare-Object (& $list <workspace-folder>\output) (& $list <backup-folder>\output)
```

Git Bash:

```bash
diff <(cd <workspace-folder>/output && find evidence transfers -type f -exec sha256sum {} + 2>/dev/null | sort -k 2) <(cd <backup-folder>/output && find evidence transfers -type f -exec sha256sum {} + 2>/dev/null | sort -k 2)
```

The command shows no line when each file is in the backup with the same contents.

| Shown | Meaning |
| --- | --- |
| No line | The copy has each file, unchanged |
| One line for a file, marked `<=` in PowerShell or `<` in Bash | The file is in the workspace and not in the backup. A gate, an audit, or a transfer wrote it after the copy, or the copy missed it. Copy the two folders again |
| A line from each place for one file's name, with different hashes | The file's contents differ between the two places. Copy the two folders again, and where the lines still show, look at the backup drive |

A workspace with neither folder has no file to compare, so leave this check out. Where you copied the report files, add `reports` after `transfers` in the command. PowerShell has that list once, in the first line. Bash has it on both sides.

### ATC Store Copy

Have the kit check the copied runs against the checksums each run recorded. First make the check folder's copy of `settings.toml` name the copied store. Leave the workspace's own `settings.toml` and the backup's as they are. The `evidence_store` line of the copy reads as here, with the full path of the backup folder in place of `<backup-folder>`.

```toml
evidence_store = "<backup-folder>/atc-evidence-store"
```

Write a Windows path with forward slashes, as in `"D:/backup/monday/atc-evidence-store"`. A backslash inside double quotation marks is not read as part of a path. This command replaces the line, and leaves the other lines as they are.

PowerShell:

```powershell
(Get-Content -Encoding UTF8 <check-folder>\settings.toml) -replace '^evidence_store = .*$', 'evidence_store = "<backup-folder>/atc-evidence-store"' | Set-Content -Encoding UTF8 <check-folder>\settings.toml
```

Git Bash:

```bash
sed -i 's|^evidence_store = .*$|evidence_store = "<backup-folder>/atc-evidence-store"|' <check-folder>/settings.toml
```

The command shows no line. In PowerShell keep the brackets round `Get-Content` and its file, so the file is read whole before it is written. You can change the line in a text editor instead, under the `[atc]` line. A later check copies `settings.toml` into the check folder again, so change the line again each time.

Then list the runs of the check folder with their evidence checked.

PowerShell:

```powershell
cm --workspace <check-folder> pipeline runs --verify
```

Git Bash:

```bash
cm --workspace <check-folder> pipeline runs --verify
```

The kit shows one row for a run, and the copy is good when each row reads `intact` in the `Evidence` column. The command then exits 0. A row that reads `altered` has a file that differs from the checksum its run recorded, and a row that reads `missing` lacks a file. The command exits 1 for either. Copy the evidence store again, and run the check again.

The check covers the runs the copied `record.db` has. A run that ATC stored after your last `cm pipeline collect` is in the copy and is not checked, so run `cm pipeline collect` before the backup.

## Restore

Put a backup's copy back where a record is lost or damaged. A restore needs the backup folder, `<backup-folder>`, with `record.db`, `settings.toml`, its `output` folder, and `atc-evidence-store` where the domain runs ATC. The configuration management lead does this, with the DBA group for the CM database, when a record is lost, and on a copy to prove the backups, on the schedule your site sets for restore tests. Stop each kit command in the workspaces first.

### CM Database

Before CMDB-kit's cutover is recorded, the data files in CMDB-kit's workspace are the master record, so build the database again from them, and no restore is needed. See Database on [Rehearsals](Rehearsals.md). After the cutover the database is the master record. The DBA group restores it from the backup file `cmdb backup` printed, or from their own backup, in SQL Server Management Studio. The warehouse is in the same database, in the schema `wh`, so the restore takes the warehouse back to the backup's day too. Load the warehouse again after it, where the record exports since the backup are at hand. See [Warehouse Rebuild](Warehouse-Rebuild.md), from the load of the dimensions.

### cm-kit Store

Put the store and the files written once back over the workspace they came from. Copy `record.db`, then the backup's `output` folder into the workspace's.

PowerShell:

```powershell
Copy-Item -Force <backup-folder>\record.db <workspace-folder>
New-Item -ItemType Directory -Force <workspace-folder>\output | Out-Null; Copy-Item -Recurse -Force <backup-folder>\output\* <workspace-folder>\output
```

Git Bash:

```bash
cp <backup-folder>/record.db <workspace-folder>
mkdir -p <workspace-folder>/output && cp -r <backup-folder>/output/. <workspace-folder>/output
```

The commands print no line. Where the workspace's `settings.toml` was lost too, copy the backup's `settings.toml` the same way as `record.db`.

The kit also copies the store into the workspace's `backups` folder before `cm workspace upgrade` changes it, and before a command adds tables or columns or runs a migration. Each copy is a folder named for its time, such as `backups\20261116-093005`, with `record.db`, the settings files, and `workspace.toml`. To put the workspace back as it was before an upgrade, copy that folder's `record.db` and `workspace.toml` the same way. See Earlier Kit on [Upgrades](Upgrades.md).

### ATC Evidence Store

Where ATC's evidence store was lost too, copy the backup's `atc-evidence-store` folder back to the path the `evidence_store` line of the settings file names.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <evidence-store> | Out-Null; Copy-Item -Recurse -Force <backup-folder>\atc-evidence-store\* <evidence-store>
```

Git Bash:

```bash
mkdir -p <evidence-store> && cp -r <backup-folder>/atc-evidence-store/. <evidence-store>
```

The command prints no line.

### Another Folder

Where the first workspace is gone, or its disk is not to be written over, put the copy in a new folder, `<restore-folder>`. Make it with its `output` folder, and copy the store, the settings file, and the `output` folder into it.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <restore-folder>\output
Copy-Item <backup-folder>\record.db, <backup-folder>\settings.toml <restore-folder>
Copy-Item -Recurse -Force <backup-folder>\output\* <restore-folder>\output
```

Git Bash:

```bash
mkdir -p <restore-folder>/output
cp <backup-folder>/record.db <backup-folder>/settings.toml <restore-folder>
cp -r <backup-folder>/output/. <restore-folder>/output
```

PowerShell shows the folder it made, and the other commands show no line. The backup has no `inputs` folder and none of your sheets, so copy them from where you keep your controlled files. A backup made without the settings file lacks it, so take the file from where you keep your controlled files, and put it in the new folder beside `record.db`.

Where the domain runs ATC, decide where ATC's evidence store goes. The `evidence_store` line of the copied `settings.toml` still names the path the first folder used.

| The path on the `evidence_store` line | What to do |
| --- | --- |
| A full path that this computer can open, with the runs in it | Leave the line and copy no store. The new folder reads the runs where they are |
| A full path that is gone, that this computer cannot open, or that is not to be written over | Copy the backup's store into the new folder and change the line, with the commands below |
| A path with no drive, such as `atc-evidence` | The same. The kit reads such a path from the new folder, which has no store in it yet |

Copy the store into a folder named `atc-evidence` in the new folder, and make the line read `evidence_store = "atc-evidence"`.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <restore-folder>\atc-evidence | Out-Null; Copy-Item -Recurse -Force <backup-folder>\atc-evidence-store\* <restore-folder>\atc-evidence
(Get-Content -Encoding UTF8 <restore-folder>\settings.toml) -replace '^evidence_store = .*$', 'evidence_store = "atc-evidence"' | Set-Content -Encoding UTF8 <restore-folder>\settings.toml
```

Git Bash:

```bash
mkdir -p <restore-folder>/atc-evidence && cp -r <backup-folder>/atc-evidence-store/. <restore-folder>/atc-evidence
sed -i 's|^evidence_store = .*$|evidence_store = "atc-evidence"|' <restore-folder>/settings.toml
```

The commands print no line. Tell the pipeline engineer where the store is, so the builds' store step writes there. The new folder takes the place of the first, since a network has one store. Point the people who run commands, the scheduled task of [Scheduled Checks](../Configuration/Scheduled-Checks.md), and the `CM_WORKSPACE` variable at it, and run no command in the first folder from here on.

## Restore Check

### Store Check

Read the store you put back, check the ATC runs, and run one load, with the token set. A load that runs to its report shows the folder reads its settings file, reaches the server, and writes its store. Use `<restore-folder>` in place of `<workspace-folder>` after a restore to another folder. The `--workspace` option comes before the `CM_WORKSPACE` variable where your terminal still has that set to the first folder.

PowerShell:

```powershell
cm --workspace <workspace-folder> record status
cm --workspace <workspace-folder> pipeline runs --verify
cm --workspace <workspace-folder> record load work-items
```

Git Bash:

```bash
cm --workspace <workspace-folder> record status
cm --workspace <workspace-folder> pipeline runs --verify
cm --workspace <workspace-folder> record load work-items
```

The kit prints the row counts of the store you put back, a row for each run with `intact` in the `Evidence` column, and the load report. Its `New` line counts the work items and states the server has and the store you put back lacks.

### Loads After A Restore

Run the loads and load your sheets, so the store has what changed since the copy. A decision recorded with a command after the copy was made is gone, and the person who made it records it again. The control day and the accepted commits are in the decisions file on the integration branch, so check them against it with `cm governance control` and `cm governance settled`.

The kit numbers a transfer and a receipt by counting the ones the store has. After an older store is put back, the next one gets a number given out before the loss. Where the store is older than a manifest under `output/transfers`, the next transfer request stops, and its message names the manifest that is there already. Restore a later copy, or move that manifest away once you are sure of what it is. Copy the store after each transfer request and receipt, so the store you put back has them all.

## Examples

On the development computer, the system's two cm-kit workspaces were backed up in Windows PowerShell. They were `C:\cm\projects\cm-workspace` and `C:\cm\projects\proto-workspace`. The backup folder of the day was `C:\cm\backups\2026-11-14`, with a folder for each workspace in it. Both workspaces name the same evidence store, `C:\cm\evidence`, so one copy of it went into `C:\cm\backups\2026-11-14\atc-evidence-store`.

`cmdb backup`, run in CMDB-kit's workspace `C:\cm\projects\cmdb-workspace`, backed up the CM database.

```text
CM: backed up to C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\CM_20261114T155847.bak, verified
```

Each workspace had an `evidence` folder and a `reports` folder, and neither had a `transfers` folder. So the file comparison compared the evidence files alone. The store comparison and the file comparison printed no line for either workspace.

For the ATC check, the check folder of each workspace was a folder in the backup folder, such as `C:\cm\backups\2026-11-14\check-cm-workspace`. Its `settings.toml` named the copied store.

```text
evidence_store = "C:/cm/backups/2026-11-14/atc-evidence-store"
```

`cm --workspace C:\cm\backups\2026-11-14\check-cm-workspace pipeline runs --verify` listed the system's 55 runs and exited 0. Each row read `intact`. The first rows were these.

```text
Stored at             Repository     Build  Branch             Commit    Result  ATC version     Files  Evidence
2026-11-11T22:53:00Z  CM-System      1838   DevMaster          a10c28fc  passed  6.13.0+local.2  31     intact
2026-11-11T22:50:20Z  Route-Planner  1835   Route-Planner-Dev  ebb25604  passed  6.13.0+local.2  30     intact
2026-11-11T22:49:06Z  CM-System      1834   pull request 1329  506806fc  passed  6.13.0+local.2  31     intact
```

The second workspace's check listed its 42 runs, each `intact`. The check folders were deleted after the check.

Later that day the file comparison was run again in Git Bash. In the meantime a transfer request had written a manifest in the system's workspace, so `diff` showed it as a file the backup lacks, and exited 1.

```text
31d30
< fefa85b448ee2ff387133de773ed2b7227b61cd8a43cec4f4cef9b1e4debcdd3 *transfers/transfer-north-1.json
```

The second workspace's comparison showed no line.

### Second Run In Git Bash

Later the same day the system's second workspace, `C:\cm\projects\proto-workspace`, was backed up, put back, and checked again. Git Bash ran the Bash blocks, and Windows PowerShell ran the restores a second time. The backup folder was `C:\cm\backups\2026-11-14-121\proto-workspace`.

`cm pipeline collect` ran first and found no new run. The copies printed no line, and each exited 0. The store comparison and the file comparison printed no line. The check folder's `settings.toml` named the copied store, and `pipeline runs --verify` exited 0 with each of 55 runs `intact`.

```text
evidence_store = "C:/cm/backups/2026-11-14-121/proto-workspace/atc-evidence-store"
Stored at             Repository  Build  Branch               Commit    Result  ATC version     Files  Evidence
2026-11-14T16:53:24Z  Proto       2110   proving-orphan-gate  388f61df  failed  6.13.0+local.2  31     intact
2026-11-14T16:50:39Z  Proto       2108   DevMaster            0b5f9314  passed  6.13.0+local.2  30     intact
```

`cmdb backup`, run in Git Bash in CMDB-kit's workspace, printed the same line as in PowerShell.

```text
CM: backed up to C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\CM_20261114T210225.bak, verified
```

The restore of cm-kit Store and of ATC Evidence Store put the copy back over the workspace and over `C:\cm\evidence`, first in PowerShell and then in Git Bash. Each command printed no line. Restore Check then read 226 work items, each of 55 runs `intact`, and a load that found the work items added on the server since the copy's last load.

```text
Load work-items, 2026-11-14T21:02:49Z to 2026-11-14T21:02:50Z
Read: Epic 2, Feature 23, User Story 13, Bug 3, Issue 1, iteration 10, work_item_field 10
New: work_item 7, work_item_state 2, iteration 0, work_item_field 0
Parents absent from the store: none
Absent from the server: none
```

For Another Folder, the workspace folder was moved out of the way, as a lost workspace would be, and the backup was put into a new folder at the same path. This ran in PowerShell, then again in Git Bash. The store went into the new folder's `atc-evidence`, and the settings file's line read `evidence_store = "atc-evidence"`. Restore Check gave the same counts, the same 55 runs `intact`, and the same `New` line. `cm governance control` read the control day as 2026-10-12, and `cm governance settled` printed `No acceptance on DevMaster`.

The new folder lacked the `inputs` and `svd` folders and the workspace's notes, which the backup does not copy. They were moved back from the first folder. The two load reports of the earlier restore checks were in the first folder alone, since a restore to another folder does not have them. They were moved back too. The `evidence_store` line was set back to `C:/cm/evidence`, and the new folder's `atc-evidence` copy and the check folder were deleted.

## Check

`cmdb backup` printed `verified`, or the DBA group gave the time of their backup. The store comparison and the file comparison print no line, and the ATC check reads each run `intact`.

Keep your sheets where you keep your controlled files, since the kit does not write them. Copy a delivery bundle that has been given to a receiver, since a bundle built again takes the place of the first on record.

`cm record status` prints the row counts, each ATC run reads `intact`, and a load runs to its report. After the loads, the branch list reads as it did before the loss, apart from the decisions recorded again.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `BACKUP DATABASE`, then the statement and the server's reason | The login may not back up, or the folder is not one the server can write | Grant the login the permission, or give `backup_folder` a folder the server writes |
| `RESTORE VERIFYONLY`, then the statement and `CREATE DATABASE permission denied in database 'master'` | The login backed the database up and may not verify the backup | Add the `rebuild_user` line naming a login with the `dbcreator` role, and set its password |
| `record.db is in use by another run` | A kit command is running in the workspace | Wait for it to end, and copy again |
| `Cannot bind argument to parameter`, then `because it is null`, from `Compare-Object` | One of the two `output` folders has no file under `evidence` or `transfers` | Where the workspace has neither folder, leave the check out. Where the backup has neither, copy the two folders again |
| `No folder:`, then a path that ends `atc-evidence-store` | The check folder's `evidence_store` line names a folder that is not there | Correct the path, or copy the evidence store to the backup |
| `is not valid TOML: Unescaped`, then a backslash | The `evidence_store` path has backslashes inside double quotation marks | Write the path with forward slashes |
| `record.db is not a record store` | The copy was cut short | Copy the file again from the backup |
| A manifest's path, then `is there already` | The store was put back from a copy older than that manifest | Restore a later copy of the store, or move the manifest away |
| `No folder:`, then the path of the first evidence store | The new folder's `evidence_store` line still names the first store, which this computer cannot open | Copy the backup's store into the new folder and change the line. See Restore. |
| `No settings file:`, then the new folder's path | The backup was made without `settings.toml` | Copy it from the backup, or from where you keep your controlled files |
