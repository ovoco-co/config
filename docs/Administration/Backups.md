# Backups

Copy the system's records to a safe place, so a lost or damaged record can be put back, as [Restores](Restores.md) gives. The CM database has CMDB-kit's records and, in the schema `wh`, the warehouse, so a backup of the database covers both. cm-kit's store, `record.db`, has the decisions recorded with a command, which no load makes again, and the workspace's evidence files and transfer manifests are written once. The configuration management lead does this on a schedule, after each transfer request and each receipt, and before each CMDB-kit amend, which refuses until the database has a full backup since its last write.

## Prerequisites

- A terminal opened as [Workspaces](Workspaces.md) gives, and a time when no kit command is running in the workspaces.
- A folder to keep the copies in, on another disk or a drive that is backed up. `<backup-folder>` is the folder for this copy, such as a folder named for the day.

## Steps

### Back Up The CM Database (B)

Back up the CM database with CMDB-kit. The command backs up the database with a checksum, reads the backup back to verify it, and needs a login that may back up the database and create a database, which verifying needs. Where the everyday login lacks those rights, the `rebuild_user` line of CMDB-kit's settings file names the login that has them, and its password goes in `CMDB_REBUILD_PASSWORD`, as [Tokens](Tokens.md) gives.

PowerShell:

```powershell
cmdb backup
```

Bash:

```bash
cmdb backup
```

The command prints `backed up to`, the file's path on the SQL Server computer, and `verified`. The file goes to the folder the `backup_folder` line of CMDB-kit's settings file names, or the server's default backup folder. Keep the printed path and the time with your records, since your computer may not read that folder.

### Ask For The Database Administrators' Backup (A)

On Alpha the DBA group backs up the CM databases on the shared service, and the kits' service account has no right to back them up. Before an amend, ask the DBA group for a full backup of `<cm-database>`, and keep the time they give you with your records.

### Make The Backup Folder (A/B)

Make the folder for this copy, with a folder named `output` in it. Without it, PowerShell copies the store to a file with the folder's name.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <backup-folder>\output
```

Bash:

```bash
mkdir -p <backup-folder>/output
```

PowerShell prints the folder it made, and Bash prints no line.

### Copy cm-kit's Store And Settings File (A/B)

Copy `record.db` and `settings.toml`. With the settings file, the copy can be put back in another folder with no other file at hand.

PowerShell:

```powershell
Copy-Item <workspace-folder>\record.db, <workspace-folder>\settings.toml <backup-folder>
```

Bash:

```bash
cp <workspace-folder>/record.db <workspace-folder>/settings.toml <backup-folder>
```

The command prints no line, and the backup folder has both files.

### Copy The Evidence Files And The Transfer Manifests (A/B)

Copy the `evidence` and `transfers` folders of the workspace's `output` folder, each where it is there. A workspace that has run no gate or audit has no `evidence` folder, and one that has made no transfer has no `transfers` folder. A copy into the same backup folder a second time takes the place of the first, so use a folder for each day you want to keep.

PowerShell:

```powershell
"evidence", "transfers" | Where-Object { Test-Path <workspace-folder>\output\$_ } | ForEach-Object { Copy-Item -Recurse -Force <workspace-folder>\output\$_ <backup-folder>\output }
```

Bash:

```bash
for f in evidence transfers; do if [ -d <workspace-folder>/output/$f ]; then cp -r <workspace-folder>/output/$f <backup-folder>/output; fi; done
```

The command prints no line.

### Copy The Report Files (A/B)

A load's report file describes one load and is written once. A CSV report can be made again by its command, but with another time in its name and in its `As of` column. Where a report was filed with an audit or a release, keep it with that audit's records. To keep the others as they were printed, copy the folder.

PowerShell:

```powershell
if (Test-Path <workspace-folder>\output\reports) { Copy-Item -Recurse -Force <workspace-folder>\output\reports <backup-folder>\output }
```

Bash:

```bash
if [ -d <workspace-folder>/output/reports ]; then cp -r <workspace-folder>/output/reports <backup-folder>/output; fi
```

The command prints no line.

### Copy ATC's Evidence Store (A/B)

Where the domain runs ATC, copy its evidence store, which is written once too. `<evidence-store>` is the folder the `evidence_store` line of cm-kit's settings file names. The copy goes in a folder named `atc-evidence-store`, apart from the kit's own evidence files.

PowerShell:

```powershell
if (Test-Path <evidence-store>) { New-Item -ItemType Directory -Force <backup-folder>\atc-evidence-store | Out-Null; Copy-Item -Recurse -Force <evidence-store>\* <backup-folder>\atc-evidence-store }
```

Bash:

```bash
if [ -d <evidence-store> ]; then mkdir -p <backup-folder>/atc-evidence-store && cp -r <evidence-store>/. <backup-folder>/atc-evidence-store; fi
```

The command prints no line. Where the evidence store is on a drive that is backed up each day, as Alpha's data disk is, ask whether that backup keeps each run. If it does, leave this step to it.

### Check The Store Copy (A/B)

Put the copied `record.db` and `settings.toml` in an empty folder, `<check-folder>`, such as `check` beside the backup folder, and compare its row counts with the workspace's.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <check-folder>
Copy-Item <backup-folder>\record.db, <backup-folder>\settings.toml <check-folder>
Compare-Object (cm --workspace <workspace-folder> record status) (cm --workspace <check-folder> record status)
```

Bash:

```bash
mkdir -p <check-folder>
cp <backup-folder>/record.db <backup-folder>/settings.toml <check-folder>
diff <(cm --workspace <workspace-folder> record status) <(cm --workspace <check-folder> record status)
```

The comparison prints no line when the counts are the same. It prints each row that differs where a command wrote to the workspace since the copy.

### Check The File Copies (A/B)

Compare each file under `evidence` and `transfers` in the workspace with the backup's, by its SHA-256 hash. In PowerShell the first line makes a short command, `$list`, which prints the hash and the name of each file under the two folders of the folder you give it.

PowerShell:

```powershell
$list = { param($folder) Push-Location $folder; Get-ChildItem -Recurse -File evidence, transfers -ErrorAction SilentlyContinue | Get-FileHash | ForEach-Object { $_.Hash + " " + (Resolve-Path -Relative $_.Path) }; Pop-Location }
Compare-Object (& $list <workspace-folder>\output) (& $list <backup-folder>\output)
```

Bash:

```bash
diff <(cd <workspace-folder>/output && find evidence transfers -type f -exec sha256sum {} + 2>/dev/null | sort -k 2) <(cd <backup-folder>/output && find evidence transfers -type f -exec sha256sum {} + 2>/dev/null | sort -k 2)
```

The command prints no line when each file is in the backup with the same contents. A line marked `<=` in PowerShell or `<` in Bash is a file the backup lacks, and a line from each place for one name, with different hashes, is a file whose contents differ. Copy the two folders again for either.

### Check The ATC Store Copy (A/B)

Have the kit check the copied runs against the checksums each run recorded. Change the `evidence_store` line of the check folder's `settings.toml` to name the copied store, with the full path of the backup folder written with forward slashes, then list the runs with their evidence checked.

PowerShell:

```powershell
(Get-Content -Encoding UTF8 <check-folder>\settings.toml) -replace '^evidence_store = .*$', 'evidence_store = "<backup-folder>/atc-evidence-store"' | Set-Content -Encoding UTF8 <check-folder>\settings.toml
cm --workspace <check-folder> pipeline runs --verify
```

Bash:

```bash
sed -i 's|^evidence_store = .*$|evidence_store = "<backup-folder>/atc-evidence-store"|' <check-folder>/settings.toml
cm --workspace <check-folder> pipeline runs --verify
```

The kit prints one row for a run, and the copy is good when each reads `intact` in the `Evidence` column, and the command exits 0. A row that reads `altered` or `missing` makes it exit 1, and you copy the store again. The check covers the runs the copied store has, so run `cm pipeline collect` before the backup.

## Check

`cmdb backup` printed `verified`, or the DBA group gave the time of their backup. The store comparison and the file comparison print no line, and the ATC check reads each run `intact`.

Keep your sheets where you keep your controlled files, since the kit does not write them. Copy a delivery bundle that has been given to a receiver, since a bundle built again takes the place of the first on record.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `BACKUP DATABASE`, then the statement and the server's reason | The login may not back up, or the folder is not one the server can write | Grant the login the permission, or give `backup_folder` a folder the server writes |
| `RESTORE VERIFYONLY`, then the statement and `CREATE DATABASE permission denied in database 'master'` | The login backed the database up and may not verify the backup | Add the `rebuild_user` line naming a login with the `dbcreator` role, and set its password |
| `record.db is in use by another run` | A kit command is running in the workspace | Wait for it to end, and copy again |
| `Cannot bind argument to parameter`, then `because it is null`, from `Compare-Object` | One of the two `output` folders has no file under `evidence` or `transfers` | Where the workspace has neither folder, leave the check out. Where the backup has neither, copy the two folders again |
| `No folder:`, then a path that ends `atc-evidence-store` | The check folder's `evidence_store` line names a folder that is not there | Correct the path, or copy the evidence store to the backup |
| `is not valid TOML: Unescaped`, then a backslash | The `evidence_store` path has backslashes inside double quotation marks | Write the path with forward slashes |
