# Back Up The Store

Copy the kit's record to a safe place, and put a copy back when the record is lost or damaged. The configuration management lead does this on a schedule. A copy goes back over the workspace folder it came from, or into another folder. The loads can be run again and the sheets loaded again, but a decision recorded with a command is in the store alone, apart from the control day and the accepted commits once the decisions file is in the repository. [Record Store](../Concepts/Record-Store.md) explains what the store has.

## Prerequisites

- The workspace folder, and a folder to keep the copies in, on another disk or a drive that is backed up. `<backup-folder>` is that folder.
- A time when no kit command is running in the workspace folder.
- For the check, a terminal with the kit's environment active. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs.

## Steps

1. Make the folder for this copy, with a folder named `output` in it. `<backup-folder>` is the folder for this copy, such as a folder named for the day on the backup drive. The command makes both folders, and leaves them as they are where they exist. Without this step, PowerShell copies the store to a file with the folder's name.

   PowerShell:

   ```powershell
   New-Item -ItemType Directory -Force <backup-folder>\output
   ```

   Bash:

   ```bash
   mkdir -p <backup-folder>/output
   ```

   PowerShell prints the folder it made, and Bash prints no line.

2. Copy the store. `<workspace-folder>` is the workspace folder.

   PowerShell:

   ```powershell
   Copy-Item <workspace-folder>\record.db <backup-folder>
   ```

   Bash:

   ```bash
   cp <workspace-folder>/record.db <backup-folder>
   ```

   The command prints no line, and the backup folder has `record.db` in it.

3. Copy the evidence files and the transfer manifests into the backup's `output` folder. These are written once and cannot be made again. A workspace folder that has run no gate and no audit has no `evidence` folder, and one that has made no transfer has no `transfers` folder. The command copies each of the two folders that is there.

   PowerShell:

   ```powershell
   "evidence", "transfers" | Where-Object { Test-Path <workspace-folder>\output\$_ } | ForEach-Object { Copy-Item -Recurse -Force <workspace-folder>\output\$_ <backup-folder>\output }
   ```

   Bash:

   ```bash
   for f in evidence transfers; do if [ -d <workspace-folder>/output/$f ]; then cp -r <workspace-folder>/output/$f <backup-folder>/output; fi; done
   ```

   The command prints no line. The backup has the kit's evidence files in `output\evidence` and the manifests in `output\transfers`, the same two names they have in the workspace folder. A copy made to the same backup folder a second time takes the place of the first, so use a folder for each day you want to keep.

4. Decide whether to copy the report files in `output\reports` too. A load's report file describes one load and is written once. A CSV report can be made again by its command, but the file made again has the time of that run in its name, and its `As of` column gives the time of the loads that ran before it. So keep a report that was filed with an audit or a release with that audit's records. To keep the others as they were printed, copy the folder.

   PowerShell:

   ```powershell
   if (Test-Path <workspace-folder>\output\reports) { Copy-Item -Recurse -Force <workspace-folder>\output\reports <backup-folder>\output }
   ```

   Bash:

   ```bash
   if [ -d <workspace-folder>/output/reports ]; then cp -r <workspace-folder>/output/reports <backup-folder>/output; fi
   ```

   The command prints no line, and the backup has the report files in `output\reports`.

5. Where you run ATC, copy ATC's evidence store, which is written once too. `<evidence-store>` is the folder the `evidence_store` line of the settings file names. A path with no drive on that line is a folder in the workspace folder, so a line that reads `atc-evidence` means `<workspace-folder>\atc-evidence`. Copy the store this way wherever it is, in the workspace folder, on another disk, or on a shared drive.

   PowerShell:

   ```powershell
   if (Test-Path <evidence-store>) { New-Item -ItemType Directory -Force <backup-folder>\atc-evidence-store | Out-Null; Copy-Item -Recurse -Force <evidence-store>\* <backup-folder>\atc-evidence-store }
   ```

   Bash:

   ```bash
   if [ -d <evidence-store> ]; then mkdir -p <backup-folder>/atc-evidence-store && cp -r <evidence-store>/. <backup-folder>/atc-evidence-store; fi
   ```

   The command prints no line. The backup has the store's contents in a folder named `atc-evidence-store`, whatever the store's own folder is named. So a store whose folder is named `evidence` stays apart from the kit's evidence files, which are in the backup's `output\evidence`.

   Where the store is on a drive the pipeline engineer backs up, ask the pipeline engineer whether that backup keeps each run. If it does, you can leave this step to that backup.

6. Copy `settings.toml` into the backup. With it, the backup can be put back in another folder with no other file at hand.

   PowerShell:

   ```powershell
   Copy-Item <workspace-folder>\settings.toml <backup-folder>
   ```

   Bash:

   ```bash
   cp <workspace-folder>/settings.toml <backup-folder>
   ```

   The command prints no line, and the backup folder has `settings.toml` beside `record.db`.

   Keep your sheets where you keep your controlled files. They are yours, and the kit does not write them. Copy a delivery bundle that has been given to a receiver, since a bundle built again takes the place of the first on record.

## Check

Check each copy. The row counts prove the copy of the store, and the same check reads the copy of `settings.toml`. A comparison of file hashes proves the copies of the evidence files and the manifests. A hash is a short text worked out from a file's contents, and files with the same hash have the same contents. The kit's own check of ATC's runs proves the copy of ATC's evidence store.

### Store Copy

Print the row counts from the copy and compare them with the workspace folder's. First put the backup's `record.db` and the backup's `settings.toml` in an empty folder. `<check-folder>` is that folder, such as a folder named `check` beside the backup folder.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <check-folder>
```

Bash:

```bash
mkdir -p <check-folder>
```

PowerShell:

```powershell
Copy-Item <backup-folder>\record.db, <backup-folder>\settings.toml <check-folder>
```

Bash:

```bash
cp <backup-folder>/record.db <backup-folder>/settings.toml <check-folder>
```

Then compare the status of the two folders. The `--workspace` option names the folder a command reads, and it comes before the `CM_WORKSPACE` variable where your terminal has that set.

PowerShell:

```powershell
Compare-Object (cm --workspace <workspace-folder> record status) (cm --workspace <check-folder> record status)
```

Bash:

```bash
diff <(cm --workspace <workspace-folder> record status) <(cm --workspace <check-folder> record status)
```

The command prints no line when the counts of the copy equal those of the workspace folder. It prints each row that differs, which happens where a load or another command has written to the workspace folder since the copy. To read the counts of the copy alone, run `cm --workspace <check-folder> record status`. The kit read the backup's `settings.toml` to print them, so that copy is whole too.

### Evidence Files Copy

Compare the files under `output\evidence` and `output\transfers` in the workspace folder with the ones in the backup. The command lists each file of both places with its SHA-256 hash and prints the lines that differ.

In PowerShell the first line makes a short command named `$list`, which prints the hash and the name of each file under `evidence` and `transfers` in the folder you give it. The second line compares the two lists.

PowerShell:

```powershell
$list = { param($folder) Push-Location $folder; Get-ChildItem -Recurse -File evidence, transfers -ErrorAction SilentlyContinue | Get-FileHash | ForEach-Object { $_.Hash + " " + (Resolve-Path -Relative $_.Path) }; Pop-Location }
Compare-Object (& $list <workspace-folder>\output) (& $list <backup-folder>\output)
```

Bash:

```bash
diff <(cd <workspace-folder>/output && find evidence transfers -type f -exec sha256sum {} + 2>/dev/null | sort -k 2) <(cd <backup-folder>/output && find evidence transfers -type f -exec sha256sum {} + 2>/dev/null | sort -k 2)
```

The command prints no line when each file of the workspace folder is in the backup with the same contents. Otherwise it prints a line for each file that differs, with its hash and its name.

| Printed | Meaning |
| --- | --- |
| No line | The copy has each file, unchanged |
| One line for a file, marked `<=` in PowerShell or `<` in Bash | The file is in the workspace folder and not in the backup. A gate, an audit, or a transfer wrote it after the copy, or the copy missed it. Copy the two folders again |
| A line from each place for one file's name, with different hashes | The file's contents differ between the two places. Copy the two folders again, and where the lines are still printed, look at the backup drive |

A workspace folder with neither folder has no file to compare, and you can leave this check out.

Where you copied the report files, the same command checks them with `reports` added after `transfers`. PowerShell has that list once, in the first line. Bash has it on both sides of the command.

### ATC Store Copy

Where you run ATC, have the kit check the copied runs against the checksums each run recorded. The check folder has a copy of `settings.toml`. Change the `evidence_store` line in that copy so it names the copied store, and leave the workspace folder's own `settings.toml` and the backup's as they are.

The line has to read as here, with the full path of the backup folder in place of `<backup-folder>`.

```toml
evidence_store = "<backup-folder>/atc-evidence-store"
```

Write a Windows path with forward slashes, as in `"D:/backup/monday/atc-evidence-store"`. A backslash inside double quotation marks is not read as part of a path. Leave the other lines of the section as they are.

This command changes the line. It writes the file again with each line that starts `evidence_store =` replaced by the new one, and the file has one such line.

PowerShell:

```powershell
(Get-Content -Encoding UTF8 <check-folder>\settings.toml) -replace '^evidence_store = .*$', 'evidence_store = "<backup-folder>/atc-evidence-store"' | Set-Content -Encoding UTF8 <check-folder>\settings.toml
```

Bash:

```bash
sed -i 's|^evidence_store = .*$|evidence_store = "<backup-folder>/atc-evidence-store"|' <check-folder>/settings.toml
```

The command prints no line. In PowerShell keep the brackets round `Get-Content` and its file, so the file is read whole before it is written.

You can change the line in a text editor in place of the command.

PowerShell:

```powershell
notepad <check-folder>\settings.toml
```

Bash:

```bash
nano <check-folder>/settings.toml
```

The editor opens the copy. Any text editor does. Under the `[atc]` line, make the `evidence_store` line read as shown, then save the file.

Then list the runs of the check folder with their evidence checked.

PowerShell:

```powershell
cm --workspace <check-folder> pipeline runs --verify
```

Bash:

```bash
cm --workspace <check-folder> pipeline runs --verify
```

The kit prints one row for a run the copied store has, and the copy is good when each row reads `intact` in the `Evidence` column. The command then exits 0. A row that reads `altered` has a file in the copy that differs from the checksum its run recorded, and a row that reads `missing` lacks a file. The command exits 1 for either. Copy the evidence store again, and run the check again.

The check covers the runs the copied `record.db` has. A run that ATC stored after your last `cm pipeline collect` is in the copy and is not checked. Run `cm pipeline collect` before the backup so the check covers each run.

A later check copies `settings.toml` into the check folder again, so change the line again each time.

## Restore

To put a copy back, stop any kit command first. This section puts the copy back over the workspace folder it came from. Restore To Another Folder covers a new folder. Store After A Restore says what to do after either.

Copy the store, the folders under `output`, and ATC's evidence store back from the backup, each to the place it came from.

Copy `record.db` over the one in the workspace folder. Where the workspace folder's `settings.toml` was lost too, run the command again with `settings.toml` in place of `record.db`.

PowerShell:

```powershell
Copy-Item -Force <backup-folder>\record.db <workspace-folder>
```

Bash:

```bash
cp <backup-folder>/record.db <workspace-folder>
```

Copy the backup's `output` folder back into the workspace folder's `output` folder. That puts the evidence files back in `output\evidence` and the manifests back in `output\transfers`, with the report files where you copied them.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <workspace-folder>\output | Out-Null; Copy-Item -Recurse -Force <backup-folder>\output\* <workspace-folder>\output
```

Bash:

```bash
mkdir -p <workspace-folder>/output && cp -r <backup-folder>/output/. <workspace-folder>/output
```

Where ATC's evidence store was lost too, copy the backup's `atc-evidence-store` folder back to the path the `evidence_store` line of the settings file names.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <evidence-store> | Out-Null; Copy-Item -Recurse -Force <backup-folder>\atc-evidence-store\* <evidence-store>
```

Bash:

```bash
mkdir -p <evidence-store> && cp -r <backup-folder>/atc-evidence-store/. <evidence-store>
```

Each command prints no line. Run `cm record status` in the workspace folder, which prints the row counts of the store you put back. Where you run ATC, run `cm pipeline runs --verify` there too, and each run reads `intact`.

## Restore To Another Folder

Put the copy in a new folder when the first workspace folder is gone, or when its disk is not to be written over. `<restore-folder>` is the new folder.

The backup has `settings.toml` in it from the step that copies it. A backup made without that step lacks the file. Take the file from where you keep your controlled files, and put it in the new folder beside `record.db`.

Make the new folder with its `output` folder, then copy the store and the settings file into it.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <restore-folder>\output
```

Bash:

```bash
mkdir -p <restore-folder>/output
```

PowerShell:

```powershell
Copy-Item <backup-folder>\record.db, <backup-folder>\settings.toml <restore-folder>
```

Bash:

```bash
cp <backup-folder>/record.db <backup-folder>/settings.toml <restore-folder>
```

PowerShell prints the folder it made, and the other commands print no line. Then copy the backup's `output` folder into the new one.

PowerShell:

```powershell
Copy-Item -Recurse -Force <backup-folder>\output\* <restore-folder>\output
```

Bash:

```bash
cp -r <backup-folder>/output/. <restore-folder>/output
```

The command prints no line. The new folder has the evidence files and the manifests under `output`.

Where you run ATC, decide where ATC's evidence store goes. The `evidence_store` line of the copied `settings.toml` still names the path the first folder used.

| The path on the `evidence_store` line | What to do |
| --- | --- |
| A full path that this computer can open, with the runs in it | Leave the line and copy no store. The new folder reads the runs where they are |
| A full path that is gone, that this computer cannot open, or that is not to be written over | Copy the backup's store into the new folder and change the line, with the commands under this table |
| A path with no drive, such as `atc-evidence` | The same. The kit reads such a path from the new folder, which has no store in it yet |

Where the table says to copy the store, copy it into a folder named `atc-evidence` in the new folder.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <restore-folder>\atc-evidence | Out-Null; Copy-Item -Recurse -Force <backup-folder>\atc-evidence-store\* <restore-folder>\atc-evidence
```

Bash:

```bash
mkdir -p <restore-folder>/atc-evidence && cp -r <backup-folder>/atc-evidence-store/. <restore-folder>/atc-evidence
```

Then make the `evidence_store` line of the new folder's `settings.toml` name that folder. The kit reads a path with no drive from the workspace folder, so the line reads `evidence_store = "atc-evidence"`.

PowerShell:

```powershell
(Get-Content -Encoding UTF8 <restore-folder>\settings.toml) -replace '^evidence_store = .*$', 'evidence_store = "atc-evidence"' | Set-Content -Encoding UTF8 <restore-folder>\settings.toml
```

Bash:

```bash
sed -i 's|^evidence_store = .*$|evidence_store = "atc-evidence"|' <restore-folder>/settings.toml
```

Each command prints no line. You can change the line in a text editor in place of the last command, as ATC Store Copy shows for the check folder.

ATC's store step goes on writing each build's run to the folder the pipeline names. Tell the pipeline engineer where the store is, so the builds after the restore reach it. The first step of [Use ATC With The Kit](Use-ATC-With-The-Kit.md) says how the pipeline's folder and this line go together.

Check that the new folder works. The `--workspace` option names the folder, and it comes before the `CM_WORKSPACE` variable where your terminal still has that set to the first folder.

PowerShell:

```powershell
cm --workspace <restore-folder> record status
```

Bash:

```bash
cm --workspace <restore-folder> record status
```

The kit prints the row counts of the store you put back. Where you run ATC, list the runs with their evidence checked.

PowerShell:

```powershell
cm --workspace <restore-folder> pipeline runs --verify
```

Bash:

```bash
cm --workspace <restore-folder> pipeline runs --verify
```

The kit prints a row for each run, and each reads `intact` in the `Evidence` column. Then run one load, with the token set as [Load The Work Items](Load-The-Work-Items.md) shows.

PowerShell:

```powershell
cm --workspace <restore-folder> record load work-items
```

Bash:

```bash
cm --workspace <restore-folder> record load work-items
```

The kit prints the load report, and its `New` line counts what changed on the server since the copy. A load that runs to its report shows the new folder reads its settings file, reaches the server, and writes its store.

The new folder takes the place of the first. A network has one store, as [Record Store](../Concepts/Record-Store.md) says under One Store, so run no command in the first folder from here on. Point the people who run commands, a scheduled task, and the `CM_WORKSPACE` variable at the new folder.

## Store After A Restore

After either restore, run the loads and load your sheets, so the store has what changed since the copy. A decision recorded with a command after the copy was made is gone, and has to be recorded again.

The kit numbers a transfer and a receipt by counting the ones the store has. After an older store is put back, the next one gets a number that was given out before the loss. So copy the store after each transfer request and receipt, and the store you put back has them all. Where the store you put back is older than a manifest under `output/transfers`, the next transfer request stops, and its message names the manifest that is there already. Restore a later copy of the store, or move that manifest away once you are sure of what it is.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `record.db is in use by another run` | A kit command is still running in the workspace folder | Wait for it to end and run your command again |
| `record.db is not a record store` | The copy was cut short | Copy the file again from the backup |
| A manifest's path, then `is there already` | The store was put back from a copy older than that manifest | Restore a later copy of the store, or move the manifest away |
| `Cannot bind argument to parameter`, then `because it is null`, from PowerShell's `Compare-Object` | One of the two `output` folders has no file under `evidence` or `transfers` | Where the workspace folder has neither folder, leave the check out. Where the backup has neither, copy the two folders again |
| `No folder:`, then a path that ends `atc-evidence-store` | The `evidence_store` line of the check folder's `settings.toml` names a folder that is not there | Correct the path on that line, or copy the evidence store to the backup |
| `No folder:`, then the path of the first evidence store, from a command run on a new folder | The `evidence_store` line of the new folder's `settings.toml` still names the first store, which this computer cannot open | Copy the backup's store into the new folder and change the line, as Restore To Another Folder shows |
| `No settings file:`, then the new folder's path | The backup was made without `settings.toml`, or the file was not copied | Copy `settings.toml` into the new folder from the backup, or from where you keep your controlled files |
| `is not valid TOML: Unescaped`, then a backslash | The path on the `evidence_store` line has backslashes inside double quotation marks | Write the path with forward slashes |
