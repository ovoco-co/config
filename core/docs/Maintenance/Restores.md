# Restores

Put a backup's copy back where a record is lost or damaged. The configuration management lead does this, with the DBA group for the CM database, when a record is lost, and on a copy to prove the backups, on the schedule your site sets for restore tests. After this page, the workspace reads the records the backup had, and the loads bring in what changed since. Stop each kit command in the workspaces first.

## Before You Begin

- The backup folder, `<backup-folder>`, with `record.db`, the settings files, `workspace.toml`, its `output` folder, and `atc-evidence-store` where the domain runs ATC. See [Backups](Backups.md).
- A terminal set up for the kits, with the token set. See [Workspaces](../Installation/Workspaces.md).

## Database Restore

Before the CMDB module's cutover is recorded, the data files in the CMDB module's `cmdb` folder in the workspace are the master record, so build the database again from them in place of a restore. See Rebuild on Round Trip, in the CMDB module's User Guide. After the cutover the database is the master record. The DBA group restores it from the backup file `cm cmdb backup` showed, or from their own backup, in SQL Server Management Studio. The warehouse is in the same database, in the schema `wh`, so the restore takes the warehouse back to the backup's day too. Load the warehouse again after it, where the record exports since the backup are at hand. See [Warehouse Rebuild](Warehouse-Rebuild.md), from the load of the dimensions.

## Store Restore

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

The next prompt appears when each command ends. Where the workspace's settings files or `workspace.toml` were lost too, copy each from the backup the same way as `record.db`.

The kit also copies the store into the workspace's `backups` folder before `cm workspace upgrade` changes it, and before a command adds tables or columns or runs a migration. Each copy is a folder named for its time, such as `backups\20261116-093005`, with `record.db`, the settings files, and `workspace.toml`. To put the workspace back as it was before an upgrade, copy that folder's `record.db` and `workspace.toml` the same way. See Kit Rollback on [Upgrades](Upgrades.md).

## Evidence Store Restore

Where ATC's evidence store was lost too, copy the backup's `atc-evidence-store` folder back to the path the `evidence_store` line of the settings file names.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <evidence-store> | Out-Null; Copy-Item -Recurse -Force <backup-folder>\atc-evidence-store\* <evidence-store>
```

Git Bash:

```bash
mkdir -p <evidence-store> && cp -r <backup-folder>/atc-evidence-store/. <evidence-store>
```

The next prompt appears when the command ends.

## Restore To Another Folder

Put the copy in a new folder, `<restore-folder>`, when the first workspace is gone, or its disk is not to be written over.

### Split Layout

Clone the settings repository into the new folder when the workspace was a clone of it. It brings the app's `settings.toml`, `workspace.toml`, the compliance stage, and the steps. Then copy the store, `cm-local.toml`, and the `output` folder from the backup into it. `<settings-repository>` is the settings repository's name.

PowerShell:

```powershell
git clone <collection>/<project>/_git/<settings-repository> <restore-folder>
"record.db", "cm-local.toml" | Where-Object { Test-Path <backup-folder>\$_ } | ForEach-Object { Copy-Item <backup-folder>\$_ <restore-folder> }
New-Item -ItemType Directory -Force <restore-folder>\output | Out-Null
Copy-Item -Recurse -Force <backup-folder>\output\* <restore-folder>\output
```

Git Bash:

```bash
git clone <collection>/<project>/_git/<settings-repository> <restore-folder>
for f in record.db cm-local.toml; do if [ -f <backup-folder>/$f ]; then cp <backup-folder>/$f <restore-folder>/; fi; done
mkdir -p <restore-folder>/output && cp -r <backup-folder>/output/. <restore-folder>/output
```

Git shows `Cloning into` and the folder, and the next prompt appears when each of the other commands ends. Where Git cannot sign in, give it the token. See Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md).

### Single Settings File

Make the new folder with its `output` folder when the workspace had a single settings file, and copy the store, the settings file, `workspace.toml`, and the `output` folder into it.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <restore-folder>\output
"record.db", "settings.toml", "cm-local.toml", "workspace.toml" | Where-Object { Test-Path <backup-folder>\$_ } | ForEach-Object { Copy-Item <backup-folder>\$_ <restore-folder> }
Copy-Item -Recurse -Force <backup-folder>\output\* <restore-folder>\output
```

Git Bash:

```bash
mkdir -p <restore-folder>/output
for f in record.db settings.toml cm-local.toml workspace.toml; do if [ -f <backup-folder>/$f ]; then cp <backup-folder>/$f <restore-folder>/; fi; done
cp -r <backup-folder>/output/. <restore-folder>/output
```

PowerShell shows the folder it made, and the next prompt appears when each of the other commands ends. The loop copies `record.db`, `settings.toml`, `cm-local.toml`, and `workspace.toml` where the backup folder has each. Take `settings.toml` from where you keep your controlled files when the backup folder lacks it, and put it in the new folder beside `record.db`.

### Kit Environment

The pinned kit runs from an environment in the workspace's `envs` folder. The backup and the repository leave it out, so build it in the new folder before any other command.

PowerShell:

```powershell
cm --workspace <restore-folder> workspace environment
```

Git Bash:

```bash
cm --workspace <restore-folder> workspace environment
```

The kit shows `Built`, the environment's folder, and the version the pin names. See Workspace Pin on [Workspaces](../Installation/Workspaces.md). The backup leaves out the `inputs` folder and your sheets, so copy them from where you keep your controlled files.

### Evidence Store

Where the domain runs ATC, decide where ATC's evidence store goes. The `evidence_store` line of the copied `settings.toml` still names the path the first folder used.

| The path on the `evidence_store` line | What to do |
| --- | --- |
| A full path that this computer can open, with the runs in it | Leave the line as it is. The new folder reads the runs where they are |
| A full path that is gone, that this computer cannot open, or that is not to be written over | Copy the backup's store into the new folder and change the line, with the commands below |
| A path that starts with a folder name, such as `atc-evidence` | The same. The kit reads such a path inside the new folder, so the store goes there |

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

The next prompt appears when each command ends. With the split layout, the `evidence_store` line is in the app's `settings.toml`, which the builds read from the settings repository. Write the compliance stage again, and bring both changes into the settings repository's integration branch by a pull request. See Pin Commit under Settings Branch on [Upgrades](Upgrades.md). Tell the pipeline engineer where the store is, so the builds' store step writes there. The new folder takes the place of the first, since a network has one store. Point the people who run commands, the scheduled task of [Scheduled Checks](../Configuration/Scheduled-Checks.md), and the `CM_WORKSPACE` variable at it, and run each command in the restored folder from here on.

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

The kit shows the row counts of the store you put back, a row for each run with `intact` in the `Evidence` column, and the load report. Its `New` line counts the work items and states the server has and the store you put back lacks.

### Loads After A Restore

Run the loads and load your sheets, so the store has what changed since the copy. A decision recorded with a command after the copy was made is gone, and the person who made it records it again. The control day and the accepted commits are in the decisions file on the integration branch, so check them against it with `cm governance control` and `cm governance settled`.

The kit numbers a transfer and a receipt by counting the ones the store has. A store put back from an older copy gives the next one a number given out before the loss. The next transfer request stops when the store is older than a manifest under `output/transfers`, and its message names the manifest that is there already. Restore a copy made after that manifest, or move the manifest away once you are sure of what it is. Copy the store after each transfer request and receipt, so the store you put back has them all.

## Examples

On the development computer, the system's second workspace, `C:\cm\projects\proto-workspace`, was backed up, put back, and checked again on Nov 14, 2026. The backup folder was `C:\cm\backups\2026-11-14-121\proto-workspace`. See Second Run In Git Bash on [Backups](Backups.md).

Store Restore and Evidence Store Restore put the copy back over the workspace and over `C:\cm\evidence`, first in PowerShell and then in Git Bash. Each command ended at the next prompt. Restore Check then read 226 work items, each of 55 runs `intact`, and a load that found the work items added on the server since the copy's last load.

```text
Load work-items, 2026-11-14T21:02:49Z to 2026-11-14T21:02:50Z
Read: Epic 2, Feature 23, User Story 13, Bug 3, Issue 1, iteration 10, work_item_field 10
New: work_item 7, work_item_state 2, iteration 0, work_item_field 0
Parents absent from the store: none
Absent from the server: none
```

For Restore To Another Folder, the workspace folder was moved out of the way, as a lost workspace would be, and the backup was put into a folder made at the same path. This ran in PowerShell, then again in Git Bash. The store went into that folder's `atc-evidence`, and the settings file's line read `evidence_store = "atc-evidence"`. Restore Check gave the same counts, the same 55 runs `intact`, and the same `New` line. `cm governance control` read the control day as 2026-10-12, and `cm governance settled` showed `No acceptance on DevMaster`.

The restored folder lacked the `inputs` and `svd` folders and the workspace's notes, which the backup does not copy. They were moved back from the first folder. The two load reports of the restore checks run before it were in the first folder alone, since a restore to another folder does not have them. They were moved back too. The `evidence_store` line was set back to `C:/cm/evidence`, and the restored folder's `atc-evidence` copy and the check folder were deleted.

## Check

`cm record status` shows the row counts, each ATC run reads `intact`, and a load runs to its report. After the loads, the branch list reads as it did before the loss, apart from the decisions recorded again.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `record.db is not a record store` | The copy was cut short | Copy the file again from the backup |
| A manifest's path, then `is there already` | The store was put back from a copy older than that manifest | Restore a copy of the store made after that manifest, or move the manifest away |
| `No folder:`, then the path of the first evidence store | The new folder's `evidence_store` line still names the first store, which this computer cannot open | Copy the backup's store into the new folder and change the line. See Restore To Another Folder. |
| `No settings file:`, then the new folder's path | The backup folder lacks `settings.toml` | Copy it from the backup, or from where you keep your controlled files |
