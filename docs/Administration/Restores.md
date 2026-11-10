# Restores

Put a copy from [Backups](Backups.md) back where a record is lost or damaged. The configuration management lead does this, with the DBA group for the CM database, when a record is lost, and on a copy to prove the backups, on the schedule your site sets for restore tests. Stop each kit command in the workspaces first.

## Prerequisites

- The backup folder, `<backup-folder>`, with `record.db`, `settings.toml`, its `output` folder, and `atc-evidence-store` where the domain runs ATC.
- A terminal set up for the kits. See [Workspaces](Workspaces.md).

## Steps

### Restore The CM Database (A/B)

Before CMDB-kit's cutover is recorded, the data files in CMDB-kit's workspace are the master record, so build the database again from them, and no restore is needed. See Rebuild The Rehearsal Database on [Rehearsals](Rehearsals.md). After the cutover the database is the master record. The DBA group restores it from the backup file `cmdb backup` printed, or from their own backup, in SQL Server Management Studio. The warehouse is in the same database, in the schema `wh`, so the restore takes the warehouse back to the backup's day too. Load the warehouse again after it, where the record exports since the backup are at hand. See [Warehouse Rebuild](Warehouse-Rebuild.md), from Load The Dimensions.

### Restore cm-kit's Store (A/B)

Put the store and the files written once back over the workspace they came from. Copy `record.db`, then the backup's `output` folder into the workspace's.

PowerShell:

```powershell
Copy-Item -Force <backup-folder>\record.db <workspace-folder>
New-Item -ItemType Directory -Force <workspace-folder>\output | Out-Null; Copy-Item -Recurse -Force <backup-folder>\output\* <workspace-folder>\output
```

Bash:

```bash
cp <backup-folder>/record.db <workspace-folder>
mkdir -p <workspace-folder>/output && cp -r <backup-folder>/output/. <workspace-folder>/output
```

The commands print no line. Where the workspace's `settings.toml` was lost too, copy the backup's `settings.toml` the same way as `record.db`.

### Restore ATC's Evidence Store (A/B)

Where ATC's evidence store was lost too, copy the backup's `atc-evidence-store` folder back to the path the `evidence_store` line of the settings file names.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <evidence-store> | Out-Null; Copy-Item -Recurse -Force <backup-folder>\atc-evidence-store\* <evidence-store>
```

Bash:

```bash
mkdir -p <evidence-store> && cp -r <backup-folder>/atc-evidence-store/. <evidence-store>
```

The command prints no line.

### Restore To Another Folder (A/B)

Where the first workspace is gone, or its disk is not to be written over, put the copy in a new folder, `<restore-folder>`. Make it with its `output` folder, and copy the store, the settings file, and the `output` folder into it.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <restore-folder>\output
Copy-Item <backup-folder>\record.db, <backup-folder>\settings.toml <restore-folder>
Copy-Item -Recurse -Force <backup-folder>\output\* <restore-folder>\output
```

Bash:

```bash
mkdir -p <restore-folder>/output
cp <backup-folder>/record.db <backup-folder>/settings.toml <restore-folder>
cp -r <backup-folder>/output/. <restore-folder>/output
```

PowerShell shows the folder it made, and the other commands show no line. A backup made without the settings file lacks it, so take the file from where you keep your controlled files, and put it in the new folder beside `record.db`.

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

Bash:

```bash
mkdir -p <restore-folder>/atc-evidence && cp -r <backup-folder>/atc-evidence-store/. <restore-folder>/atc-evidence
sed -i 's|^evidence_store = .*$|evidence_store = "atc-evidence"|' <restore-folder>/settings.toml
```

The commands print no line. Tell the pipeline engineer where the store is, so the builds' store step writes there. The new folder takes the place of the first, since a network has one store. Point the people who run commands, the scheduled task of [Scheduled Checks](Scheduled-Checks.md), and the `CM_WORKSPACE` variable at it, and run no command in the first folder from here on.

### Check The Store After A Restore (A/B)

Read the store you put back, check the ATC runs, and run one load, with the token set. A load that runs to its report shows the folder reads its settings file, reaches the server, and writes its store. Use `<restore-folder>` in place of `<workspace-folder>` after a restore to another folder. The `--workspace` option comes before the `CM_WORKSPACE` variable where your terminal still has that set to the first folder.

PowerShell:

```powershell
cm --workspace <workspace-folder> record status
cm --workspace <workspace-folder> pipeline runs --verify
cm --workspace <workspace-folder> record load work-items
```

Bash:

```bash
cm --workspace <workspace-folder> record status
cm --workspace <workspace-folder> pipeline runs --verify
cm --workspace <workspace-folder> record load work-items
```

The kit prints the row counts of the store you put back, a row for each run with `intact` in the `Evidence` column, and the load report, whose `New` line counts what changed on the server since the copy.

### Bring The Store Up To Date (A/B)

Run the loads and load your sheets, so the store has what changed since the copy. A decision recorded with a command after the copy was made is gone, and the person who made it records it again. The control day and the accepted commits are in the decisions file on the integration branch, so check them against it with `cm governance control` and `cm governance settled`.

The kit numbers a transfer and a receipt by counting the ones the store has. After an older store is put back, the next one gets a number given out before the loss. Where the store is older than a manifest under `output/transfers`, the next transfer request stops, and its message names the manifest that is there already. Restore a later copy, or move that manifest away once you are sure of what it is. Copy the store after each transfer request and receipt, so the store you put back has them all.

## Check

`cm record status` prints the row counts, each ATC run reads `intact`, and a load runs to its report. After the loads, the branch list reads as it did before the loss, apart from the decisions recorded again.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `record.db is in use by another run` | A kit command is still running in the workspace | Wait for it to end, and copy again |
| `record.db is not a record store` | The copy was cut short | Copy the file again from the backup |
| A manifest's path, then `is there already` | The store was put back from a copy older than that manifest | Restore a later copy of the store, or move the manifest away |
| `No folder:`, then the path of the first evidence store | The new folder's `evidence_store` line still names the first store, which this computer cannot open | Copy the backup's store into the new folder and change the line. See Restore To Another Folder. |
| `No settings file:`, then the new folder's path | The backup was made without `settings.toml` | Copy it from the backup, or from where you keep your controlled files |
| `is not valid TOML: Unescaped`, then a backslash | The `evidence_store` path has backslashes inside double quotation marks | Write the path with forward slashes |
