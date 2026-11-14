# Model Migration

Move CMDB-kit's records from the kit's earlier model onto the model built on the UAF 1.3 domain metamodel, rebuild the CM database from them, and bring the warehouse to the new tables. The move reads the workspace's records and writes a new folder beside them, so the workspace stays as it was until its settings file names the new folder. The configuration management lead does this once, after [Upgrades](Upgrades.md) brings a CMDB-kit with the new model, on a CM database that has not passed its cutover, while the data files are the master record. Rehearse it first on the rehearsal workspaces and the Dev database, as [Rehearsals](Rehearsals.md) sets them up.

The installed kit has the new model, with its map, `move-map.json`, in `<cmdb-env>\share\cmdb-kit\schema\uaf`, on Alpha and on Bravo.

## Before You Begin

- CMDB-kit and cm-kit installed again at their later versions, since cm-kit's earlier release reads the earlier model's warehouse tables. See [Upgrades](Upgrades.md).
- A terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).
- `<moved-folder>`, a folder for the moved model that does not exist yet, such as `model-uaf` in CMDB-kit's workspace.

## Backup

Copy CMDB-kit's whole workspace to a folder outside it, such as one named for today, and back up the CM database, or on Alpha ask the DBA group for the backup. See Database Backup on [Backups And Restores](Backups-And-Restores.md).

PowerShell:

```powershell
Copy-Item -Recurse <cmdb-workspace-folder> <backup-folder>\cmdb-workspace
```

Bash:

```bash
cp -r <cmdb-workspace-folder> <backup-folder>/cmdb-workspace
```

The command prints no line.

## Move

### Dry Run

Run the move as a dry run, in CMDB-kit's workspace, since a folder named without its full path is taken from the folder the terminal is in.

PowerShell:

```powershell
cd <cmdb-workspace-folder>
cmdb records move <cmdb-env>\share\cmdb-kit\schema\uaf --out <moved-folder> --dry-run
```

Bash:

```bash
cd <cmdb-workspace-folder>
cmdb records move <cmdb-env>/share/cmdb-kit/schema/uaf --out <moved-folder> --dry-run
```

The command prints the report a section at a time, then `Would move` and the count of records. It makes no folder and changes no file.

### Move Report

Each section starts with its name and a colon, and lists one line per item. A line that comes up for several records is given once, with the count, such as `Organization Type: Supplier -> Vendor (36 records)`. A section with no line is left out.

| Section | What it lists | What you do |
| --- | --- | --- |
| Moved | Each earlier type, the type its records became, and how many, as in `Product -> System: 17` | No step |
| Written | Each record the move made from a value, such as a duty from an owner | Read the lines for one record you know, to see where its values went |
| Mapped | Each list value rewritten to the value of the same meaning, as in `Readiness Kind: In Service -> InService (12 records)`, or `no value` where the new list has none, as in `Security Level: Not stated -> no value` | After the move, set a value from the new list where a record needs one |
| Typed | Each reference written with its type, since two kinds of record share its Name | No step |
| Joined | Each pair of records that are one real thing, made one record with both descriptions | Shorten the joined description where you want |
| Filled | Each value the move set on related records | No step |
| Spelled | Each reference rewritten to the spelling of the record it names | No step |
| Folded | Each record that became a value of another, such as a waived control in its waiver | No step |
| Kept | Each type, attribute, or list value your model has and the new model lacks, kept as it was | Keep it where you need it. Where the new model has a type or value for the same thing, change the records to it after the move |
| Left out | Each earlier type whose records the new model does not keep, with the reason | No step. The reason names the record that now states it |
| Differs | Each value a record states differently from the record it was joined to | Decide which is right, and change that record after the move |
| Not placed | Each record or value the move has no place for | Fix the earlier record, then run the dry run again |

A value with no attribute of its own in the new type goes into the record's description with a label, such as `Network level: Classified.` So look in a record's description for a value its new type has no line for. A list value the Mapped section names as `no value` is the one kind of value the move does not keep.

Where the report has a Not placed section, the last line is `Moved nothing` and the count. Fix each line in the current data files, and run the dry run again, until the report has no Not placed section.

### Records Moved

PowerShell:

```powershell
cmdb records move <cmdb-env>\share\cmdb-kit\schema\uaf --out <moved-folder>
```

Bash:

```bash
cmdb records move <cmdb-env>/share/cmdb-kit/schema/uaf --out <moved-folder>
```

The command prints the same report, then `Moved`, the count of records, and the folder. The folder has the new model's files, the map, and a `data` folder with the moved records.

### Model Folder

Open `<cmdb-workspace-folder>\settings.toml` and change the lines under the sections it has. A section's name in square brackets comes once in the file, so add no second `[database]` or `[model]` line.

- Under `database`, add `rebuildable = true`, where the rebuild below is to drop and build the tables with the kit.
- Under `model`, set `folder` to the moved folder.
- Under `model`, add `familiar`, naming the earlier model folder, so the teams keep the workbooks they filled before the move. Keep that folder, since a returned earlier workbook is read through the map in the moved folder.
- Take out a `data` line under `model`, where there is one, so the data files are the ones in the moved folder.

```toml
[database]
server = "<sql-server>"
name = "<cm-database>"
rebuildable = true

[model]
folder = "<moved-folder>"
familiar = "<model-folder>"
```

`<model-folder>` is the earlier model folder, which the `folder` line named before the change.

### Records Check

PowerShell:

```powershell
cmdb model check
cmdb records check
```

Bash:

```bash
cmdb model check
cmdb records check
```

The first prints `no fault`, and the second the count of records and `no finding`.

## Database

### CM Database

Where the kit's login may drop and create the tables, as on Alpha's Dev database and where the lab's SQL Server allows it on Bravo, rebuild with the kit. Type the database's name back after `--confirm`.

PowerShell:

```powershell
cmdb rebuild --confirm <cm-database>
```

Bash:

```bash
cmdb rebuild --confirm <cm-database>
```

The command backs the database up and verifies the backup, drops the CM tables, builds the tables of the new model, and loads the moved records. It prints the backup's path, the count of statements it dropped and built with, and the load's lines.

On Alpha's Prod and Test databases, the DBA group drops the tables in `cm` and runs the script of the new model's tables, which `cmdb tables script --empty` writes. See CM Tables on [CM Database](../Configuration/CM-Database.md). Then load the moved records.

PowerShell:

```powershell
cmdb records load
```

Bash:

```bash
cmdb records load
```

The load prints a line for each record type it added, then the database's name, `added`, and its counts.

### Warehouse

The rebuild leaves the warehouse's `wh` tables as they were, with the earlier model's dimensions. Check them against the plan of the new model, create what they lack, and load the dimensions, in cm-kit's workspace. On Alpha's Prod and Test, give the DBA group the script in place of the apply leaving `--empty` off. See Warehouse Tables on CM Database.

PowerShell:

```powershell
cd <workspace-folder>
cm warehouse tables check
cm warehouse tables apply
cm warehouse dimensions
```

Bash:

```bash
cd <workspace-folder>
cm warehouse tables check
cm warehouse tables apply
cm warehouse dimensions
```

The check lists what the warehouse lacks, each line starting `lacks:`, `describes otherwise:`, or `replaces:`, and a line ending `is not a table the plan states` for each earlier dimension, such as `dim_product`, and exits 1. The apply adds the new dimensions, such as `dim_system` and `dim_information`, and the new columns, and deletes no row. The dimension load opens a row for each record that changed, and closes its earlier row. The earlier dimensions stay, and no load writes to them again. Point each dashboard that reads one at the new dimension, then drop it.

## Examples

On the development computer, the system's CMDB-kit workspace, `C:\cm\projects\cmdb-workspace`, was on the UAF model already. The dry run of the move, with the installed kit's model, stopped before any report, since the workspace's model has none of the earlier types the map names. It exited 2, and made no folder.

```text
PS C:\cm\projects\cmdb-workspace> cmdb records move C:\cm\env\cmdb-env\share\cmdb-kit\schema\uaf --out model-uaf --dry-run
The map names what the models lack: Person: the old model has no such type; Organization: the old model has no such type; ...
```

`cmdb model check` then printed `no fault`, and `cmdb records check` printed `2531 records, no finding`.

## Check

`cmdb tables check` prints `ready`, and `cmdb records load --dry-run` prints `Would change:` and the database's name with `no change`. `cm warehouse dimensions --dry-run` opens and closes no row. `cm warehouse tables check` lists only the earlier dimensions not yet dropped, and prints `ready` once they are dropped.

## Untested

The system's records on the development computer are on the UAF model already, so the move has no earlier records to read there. These steps were not run.

- The backup copy of CMDB-kit's workspace, the move's report, and the records moved. A run on a workspace of the earlier model, such as a rehearsal workspace, would prove them.
- The rebuild of the CM database with `cmdb rebuild --confirm`. It would replace the real database. A run on a rehearsal database would prove it.
- The warehouse brought to the new tables. A run after a move on a rehearsal database would prove it.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| A data file's path, a colon, and why the file cannot be read | A data file is not JSON | Correct the file, then run the move again |
| `<path> has no move-map.json; name the folder of the new model` | The folder named is not the kit's new model | Name `<cmdb-env>\share\cmdb-kit\schema\uaf` |
| `<moved-folder> already exists; name a new folder for the moved model` | The folder is there from an earlier move | Name another folder, or delete the earlier one after you have read it |
| `The map names what the models lack:`, then the names | The workspace's model is not the kit's earlier model with fits, or the kit is older than the map | Install the kit again, and check `model.folder` names the workspace's model |
| `Moved nothing: <count> records or values have no place` | The report has a Not placed section | Fix each line in the current data files, and run the dry run again |
| `The settings file does not mark <cm-database> rebuildable` | The `database` section has no `rebuildable = true` | Add the line, or have the DBA group drop and build the tables |
| `Cannot reach` with the database and `CM_WAREHOUSE_PASSWORD is not set` | The warehouse password is not set in this terminal on Bravo | Set it. See [CM Database](../Configuration/CM-Database.md). |
