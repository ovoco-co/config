# Backups

Copy the system's records to a safe place. The CM database has the CMDB module's records and, in the schema `wh`, the warehouse, so a backup of the database covers both. cm-kit's store, `record.db`, has the decisions recorded with a command, which only that command writes, and the workspace's evidence files and transfer manifests are written once. The configuration management lead does this on a schedule, after each transfer request and each receipt, and before each the CMDB module amend, which refuses until the database has a full backup since its last write. After this page, a checked copy of each record is in a backup folder, ready for [Restores](Restores.md).

## Before You Begin

- A terminal set up for the kits, and a time between kit commands in the workspaces. See [Workspaces](../Installation/Workspaces.md).
- A folder to keep the copies in, on another disk or a drive that is backed up. `<backup-folder>` is the folder for this copy, such as a folder named for the day.

## Database Backup

### Bravo

Do this on Bravo.

Back up the CM database with the CMDB module. The command backs up the database with a checksum, reads the backup back to verify it, and needs a login that may back up the database and create a database, which verifying needs. Where the everyday login lacks those rights, the `rebuild_user` line of the CMDB module's settings file names the login that has them, and its password goes in `CMDB_REBUILD_PASSWORD`. See [Tokens](../Installation/Tokens.md).

PowerShell:

```powershell
cm cmdb backup
```

Git Bash:

```bash
cm cmdb backup
```

The command shows the database's name, `backed up to`, the file's path on the SQL Server computer, and `verified`. The file goes to the folder the `backup_folder` line of the CMDB module's settings file names, or the server's default backup folder. Keep the path it shows and the time with your records, since your computer may not read that folder.

### Alpha

Do this on Alpha.

On Alpha the DBA group backs up the CM databases on the shared service, and the right to back them up is the DBA group's alone. Before an amend, ask the DBA group for a full backup of `<cm-database>`, and keep the time they give you with your records.

## File Copies

### Backup Folder

Make the folder for this copy, with a folder named `output` in it. PowerShell copies the store into `output` once the folder is there, and to a file of the folder's name when it is missing.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <backup-folder>\output
```

Git Bash:

```bash
mkdir -p <backup-folder>/output
```

PowerShell shows the folder it made, and Bash goes straight to the next prompt.

### Store And Settings Files

Copy `record.db`, the settings files, and `workspace.toml`, each where it is there. With the settings files, the copy can be put back in another folder from the backup alone. Where the settings are split among files, `cm-local.toml` is kept on this computer alone, outside each repository, so this copy is its only backup. `workspace.toml` gives the kit version the workspace runs.

PowerShell:

```powershell
"record.db", "settings.toml", "cm-local.toml", "workspace.toml" | Where-Object { Test-Path <workspace-folder>\$_ } | ForEach-Object { Copy-Item <workspace-folder>\$_ <backup-folder> }
```

Git Bash:

```bash
for f in record.db settings.toml cm-local.toml workspace.toml; do if [ -f <workspace-folder>/$f ]; then cp <workspace-folder>/$f <backup-folder>/; fi; done
```

The next prompt appears when the command ends, and the backup folder has `record.db` and the settings files it found.

### Scheduled Store Copy

Copy the store to a server share each evening, so the records people make in it, such as acceptances and control days, have a copy on a second computer. `<store-share>` is a folder on a server share that you and the service account can write, such as the backup share of the CMDB server. The copy uses SQLite's own backup, so it is whole while a command writes to the store.

Write the script in the workspace folder, `store-copy.ps1`.

PowerShell:

```powershell
Set-Content -Path <workspace-folder>\store-copy.ps1 -Encoding ascii -Value @'
$ErrorActionPreference = 'Stop'
$workspace = '<workspace-folder>'
$to = Join-Path '<store-share>' ("{0}-{1}" -f $env:COMPUTERNAME, (Get-Date -Format yyyyMMdd))
New-Item -ItemType Directory -Force $to | Out-Null
py -c "import sqlite3, sys; s = sqlite3.connect(sys.argv[1]); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" (Join-Path $workspace 'record.db') (Join-Path $to 'record.db')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
'settings.toml', 'cm-local.toml', 'workspace.toml' | Where-Object { Test-Path (Join-Path $workspace $_) } | ForEach-Object { Copy-Item (Join-Path $workspace $_) $to }
"Copied to $to"
'@
```

Git Bash:

```bash
cat > <workspace-folder>/store-copy.ps1 <<EOF
\$ErrorActionPreference = 'Stop'
\$workspace = '$(cygpath -w <workspace-folder>)'
\$to = Join-Path '$(cygpath -w <store-share>)' ("{0}-{1}" -f \$env:COMPUTERNAME, (Get-Date -Format yyyyMMdd))
New-Item -ItemType Directory -Force \$to | Out-Null
py -c "import sqlite3, sys; s = sqlite3.connect(sys.argv[1]); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" (Join-Path \$workspace 'record.db') (Join-Path \$to 'record.db')
if (\$LASTEXITCODE -ne 0) { exit \$LASTEXITCODE }
'settings.toml', 'cm-local.toml', 'workspace.toml' | Where-Object { Test-Path (Join-Path \$workspace \$_) } | ForEach-Object { Copy-Item (Join-Path \$workspace \$_) \$to }
"Copied to \$to"
EOF
```

The next prompt appears when either command ends, and the folder has `store-copy.ps1`, with your folders written the Windows way. Then add a task that runs it each day at 7:00 PM, and run it once.

PowerShell:

```powershell
schtasks /Create /TN "cm store copy" /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\store-copy.ps1" /SC DAILY /ST 19:00
schtasks /Run /TN "cm store copy"
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 schtasks /Create /TN "cm store copy" /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\store-copy.ps1" /SC DAILY /ST 19:00
MSYS_NO_PATHCONV=1 schtasks /Run /TN "cm store copy"
```

`schtasks` shows `SUCCESS: The scheduled task "cm store copy" has successfully been created.`, then `SUCCESS: Attempted to run the scheduled task`. The share then has a folder named for this computer and the day, with `record.db`, the settings files, and `workspace.toml`. The task runs as you while you are signed in. To run it as the service account whether you are signed in or not, add `/RU <service-account> /RP` to the first command. See Schedule on [Scheduled Checks](../Configuration/Scheduled-Checks.md).

### Evidence Files And Transfer Manifests

Copy the `evidence` and `transfers` folders of the workspace's `output` folder, each where it is there. The first gate or audit in a workspace makes its `evidence` folder, and the first transfer request makes its `transfers` folder, so a workspace can have one, both, or neither. A copy into the same backup folder a second time takes the place of the first, so use a folder for each day you want to keep.

PowerShell:

```powershell
"evidence", "transfers" | Where-Object { Test-Path <workspace-folder>\output\$_ } | ForEach-Object { Copy-Item -Recurse -Force <workspace-folder>\output\$_ <backup-folder>\output }
```

Git Bash:

```bash
for f in evidence transfers; do if [ -d <workspace-folder>/output/$f ]; then cp -r <workspace-folder>/output/$f <backup-folder>/output; fi; done
```

The next prompt appears when the command ends.

### Report Files

A load's report file describes one load and is written once. A CSV report can be made again by its command, but with another time in its name and in its `As of` column. Where a report was filed with an audit or a release, keep it with that audit's records. To keep the others as they were shown, copy the folder.

PowerShell:

```powershell
if (Test-Path <workspace-folder>\output\reports) { Copy-Item -Recurse -Force <workspace-folder>\output\reports <backup-folder>\output }
```

Git Bash:

```bash
if [ -d <workspace-folder>/output/reports ]; then cp -r <workspace-folder>/output/reports <backup-folder>/output; fi
```

The next prompt appears when the command ends.

### ATC Evidence Store

Where the domain runs ATC, copy its evidence store, which is written once too. `<evidence-store>` is the folder the `evidence_store` line of cm-kit's settings file names. A path that starts with a folder name, not a drive, is a folder in the workspace, so a line that reads `atc-evidence` means `<workspace-folder>\atc-evidence`. Copy the store this way wherever it is, in the workspace, on another disk, or on a shared drive.

PowerShell:

```powershell
if (Test-Path <evidence-store>) { New-Item -ItemType Directory -Force <backup-folder>\atc-evidence-store | Out-Null; Copy-Item -Recurse -Force <evidence-store>\* <backup-folder>\atc-evidence-store }
```

Git Bash:

```bash
if [ -d <evidence-store> ]; then mkdir -p <backup-folder>/atc-evidence-store && cp -r <evidence-store>/. <backup-folder>/atc-evidence-store; fi
```

The next prompt appears when the command ends. The backup has the store's contents in a folder named `atc-evidence-store`, whatever the store's own folder is named. So a store whose folder is named `evidence` stays apart from the kit's evidence files, which are in the backup's `output\evidence`.

Where the evidence store is on a drive that is backed up each day, as Alpha's data disk is, ask whether that backup keeps each run. If it does, leave this step to it.

## Backup Check

### Store Copy

Put the copied `record.db` and `settings.toml` in a folder made for the check, `<check-folder>`, such as `check` beside the backup folder, and compare its row counts with the workspace's.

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

When the counts are the same, the next prompt follows the comparison straight away. It shows each row that differs, where a load or another command wrote to the workspace since the copy. To read the copy's counts alone, run `cm --workspace <check-folder> record status`. The kit read the copied `settings.toml` to show them, so that copy is whole too.

The `--workspace` option names the folder a command reads, and it comes before the `CM_WORKSPACE` variable where your terminal has that set.

### File Copies

Compare each file under `evidence` and `transfers` in the workspace with the backup's, by its SHA-256 hash. A hash is a short text worked out from a file's contents, and files with the same hash have the same contents. In PowerShell the first line makes a short command, `$list`, which shows the hash and the name of each file under the two folders of the folder you give it.

PowerShell:

```powershell
$list = { param($folder) Push-Location $folder; Get-ChildItem -Recurse -File evidence, transfers -ErrorAction SilentlyContinue | Get-FileHash | ForEach-Object { $_.Hash + " " + (Resolve-Path -Relative $_.Path) }; Pop-Location }
Compare-Object (& $list <workspace-folder>\output) (& $list <backup-folder>\output)
```

Git Bash:

```bash
diff <(cd <workspace-folder>/output && find evidence transfers -type f -exec sha256sum {} + 2>/dev/null | sort -k 2) <(cd <backup-folder>/output && find evidence transfers -type f -exec sha256sum {} + 2>/dev/null | sort -k 2)
```

When each file is in the backup with the same contents, the next prompt follows the command straight away.

| Shown | Meaning |
| --- | --- |
| The next prompt, straight away | The copy has each file, unchanged |
| One line for a file, marked `<=` in PowerShell or `<` in Bash | The file is in the workspace and not in the backup. A gate, an audit, or a transfer wrote it after the copy, or the copy missed it. Copy the two folders again |
| A line from each place for one file's name, with different hashes | The file's contents differ between the two places. Copy the two folders again, and where the lines still show, look at the backup drive |

Leave this check out for a workspace with neither folder, since the backup copied neither. Where you copied the report files, add `reports` after `transfers` in the command. PowerShell has that list once, in the first line. Bash has it on both sides.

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

The next prompt appears when the command ends. In PowerShell keep the brackets round `Get-Content` and its file, so the file is read whole before it is written. You can change the line in a text editor instead, under the `[atc]` line. Each check copies `settings.toml` into the check folder again, so change the line again each time.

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

## Examples

On the development computer, the system's two cm-kit workspaces were backed up in Windows PowerShell. They were `C:\cm\projects\cm-workspace` and `C:\cm\projects\proto-workspace`. The backup folder of the day was `C:\cm\backups\2026-11-14`, with a folder for each workspace in it. Both workspaces name the same evidence store, `C:\cm\evidence`, so one copy of it went into `C:\cm\backups\2026-11-14\atc-evidence-store`.

`cm cmdb backup`, run in the CMDB module's workspace `C:\cm\projects\cmdb-workspace`, backed up the CM database.

```text
CM: backed up to C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\CM_20261114T155847.bak, verified
```

Each workspace had an `evidence` folder and a `reports` folder, and neither had a `transfers` folder. So the file comparison compared the evidence files alone. The store comparison and the file comparison were each followed straight away by the next prompt, for either workspace.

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

The same day, the file comparison was run again in Git Bash. In the meantime a transfer request had written a manifest in the system's workspace, so `diff` showed it as a file the backup lacks, and exited 1.

```text
31d30
< fefa85b448ee2ff387133de773ed2b7227b61cd8a43cec4f4cef9b1e4debcdd3 *transfers/transfer-north-1.json
```

The second workspace's comparison was followed straight away by the next prompt.

### Second Run In Git Bash

The same day, the system's second workspace, `C:\cm\projects\proto-workspace`, was backed up, put back, and checked again. Git Bash ran the Bash blocks, and Windows PowerShell ran the restores a second time. The backup folder was `C:\cm\backups\2026-11-14-121\proto-workspace`.

`cm pipeline collect` ran first and found each run loaded already. Each copy ended at the next prompt and exited 0. The store comparison and the file comparison were each followed straight away by the next prompt. The check folder's `settings.toml` named the copied store, and `pipeline runs --verify` exited 0 with each of 55 runs `intact`.

```text
evidence_store = "C:/cm/backups/2026-11-14-121/proto-workspace/atc-evidence-store"
Stored at             Repository  Build  Branch               Commit    Result  ATC version     Files  Evidence
2026-11-14T16:53:24Z  Proto       2110   proving-orphan-gate  388f61df  failed  6.13.0+local.2  31     intact
2026-11-14T16:50:39Z  Proto       2108   DevMaster            0b5f9314  passed  6.13.0+local.2  30     intact
```

`cm cmdb backup`, run in Git Bash in the CMDB module's workspace, showed the same line as in PowerShell.

```text
CM: backed up to C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\CM_20261114T210225.bak, verified
```

## Check

`cm cmdb backup` showed `verified`, or the DBA group gave the time of their backup. The store comparison and the file comparison are each followed straight away by the next prompt, and the ATC check reads each run `intact`.

Keep your sheets where you keep your controlled files, since the kit does not write them. Copy a delivery bundle that has been given to a receiver, since a bundle built again takes the place of the first on record.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `BACKUP DATABASE`, then the statement and the server's reason | The login may not back up, or the folder is not one the server can write | Grant the login the permission, or give `backup_folder` a folder the server writes |
| `RESTORE VERIFYONLY`, then the statement and `CREATE DATABASE permission denied in database 'master'` | The login backed the database up and may not verify the backup | Add the `rebuild_user` line naming a login with the `dbcreator` role, and set its password |
| `record.db is in use by another run` | A kit command is running in the workspace | Wait for it to end, and copy again |
| `Cannot bind argument to parameter`, then `because it is null`, from `Compare-Object` | One of the two `output` folders lacks both `evidence` and `transfers` | Where the workspace has neither folder, leave the check out. Where the backup has neither, copy the two folders again |
| `No folder:`, then a path that ends `atc-evidence-store` | The check folder's `evidence_store` line names a folder that is not there | Correct the path, or copy the evidence store to the backup |
| `is not valid TOML: Unescaped`, then a backslash | The `evidence_store` path has backslashes inside double quotation marks | Write the path with forward slashes |
| `record.db is not a record store` | The copy was cut short | Copy the file again from the backup |
