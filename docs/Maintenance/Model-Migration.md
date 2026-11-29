# Model Migration

Check that CMDB-kit's records are on the model built on the UAF 1.3 domain metamodel, rebuild the CM database from them, and bring the warehouse to the UAF model's tables. The configuration management lead does this after [Upgrades](Upgrades.md) brings a CMDB-kit with the UAF model. It applies to a CM database before its cutover, while the data files are the master record. Rehearse it first on the rehearsal workspaces and the Dev database. See [Rehearsals](Rehearsals.md).

The installed kit has the model, with its map, `move-map.json`, in `<kit-env>\share\cmdb-kit\schema\uaf`, on Alpha and on Bravo. `cm cmdb records move` reads a workspace of the pre-UAF model through the map. The kit's wheels have the UAF model alone, so a workspace started from one is on that model already, and the move's dry run below stops with the map's message.

## Before You Begin

- CMDB-kit and cm-kit installed at the version with the UAF model. A version with the pre-UAF model reads that model's warehouse tables. See [Upgrades](Upgrades.md).
- A terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).
- `<moved-folder>`, a folder name for a moved model, which does not exist yet, such as `model-uaf` in CMDB-kit's workspace.

## Backup

Copy CMDB-kit's whole workspace to a folder outside it, such as one named for today, and back up the CM database, or on Alpha ask the DBA group for the backup. See Database Backup on [Backups](Backups.md).

PowerShell:

```powershell
Copy-Item -Recurse <cmdb-workspace-folder> <backup-folder>\cmdb-workspace
```

Git Bash:

```bash
cp -r <cmdb-workspace-folder> <backup-folder>/cmdb-workspace
```

The next prompt appears when the copy ends.

## Move

### Dry Run

Run the move as a dry run, in CMDB-kit's workspace, since `--out` reads a short name, such as `model-uaf`, from the folder the terminal is in.

PowerShell:

```powershell
cd <cmdb-workspace-folder>
cm cmdb records move <kit-env>\share\cmdb-kit\schema\uaf --out <moved-folder> --dry-run
```

Git Bash:

```bash
cd <cmdb-workspace-folder>
cm cmdb records move <kit-env>/share/cmdb-kit/schema/uaf --out <moved-folder> --dry-run
```

On a workspace of the UAF model, the command shows `The map names what the models lack:`, then each pre-UAF type the map names with `the old model has no such type`, and exits 2. The workspace stays as it was. The records are on the UAF model, so go on to Records Check.

### Records Check

PowerShell:

```powershell
cm cmdb model check
cm cmdb records check
```

Git Bash:

```bash
cm cmdb model check
cm cmdb records check
```

The first shows `no fault`, and the second the count of records and `no finding`.

## Database

### CM Database

Rebuild with the kit on a database whose tables the kit's login may drop and create, such as Alpha's Dev database, and Bravo's where the lab's SQL Server allows it. Type the database's name back after `--confirm`.

PowerShell:

```powershell
cm cmdb rebuild --confirm <cm-database>
```

Git Bash:

```bash
cm cmdb rebuild --confirm <cm-database>
```

The command backs the database up and verifies the backup, drops the CM tables, builds the tables of the model, and loads the records. It shows the backup's path, the count of statements it dropped and built with, and the load's lines.

On Alpha's Prod and Test databases, the DBA group drops the tables in `cm`. Then write the script of the model's tables, leaving `--empty` off, and the DBA group runs it. A script written with `--empty` starts with `CREATE SCHEMA [cm]`, which stops on a database that kept the schema. See CM Tables on [CM Tables](../Configuration/CM-Tables.md). Then load the records.

PowerShell:

```powershell
cm cmdb records load
```

Git Bash:

```bash
cm cmdb records load
```

The load shows a line for each record type it added, then the database's name, `added`, and its counts.

### Warehouse

The rebuild leaves the warehouse's `wh` tables as they were, with the pre-UAF model's dimensions. Check them against the plan of the UAF model, create what they lack, and load the dimensions, in cm-kit's workspace. On Alpha's Prod and Test, give the DBA group the script in place of the apply leaving `--empty` off. See Warehouse Tables on [Warehouse](../Configuration/Warehouse.md).

PowerShell:

```powershell
cd <workspace-folder>
cm warehouse tables check
cm warehouse tables apply
cm warehouse dimensions
```

Git Bash:

```bash
cd <workspace-folder>
cm warehouse tables check
cm warehouse tables apply
cm warehouse dimensions
```

The check lists what the warehouse lacks, each line starting `lacks:`, `describes otherwise:`, or `replaces:`, and a line ending `is not a table the plan states` for each pre-UAF dimension, such as `dim_product`, and exits 1. The apply adds the UAF model's dimensions, such as `dim_system` and `dim_information`, and their columns, and keeps each row. The dimension load opens a row for each record that changed, and closes the row it replaces. The pre-UAF dimensions stay, and the loads write to the UAF model's dimensions alone. Point each dashboard that reads a pre-UAF dimension at the UAF one, then drop it. A warehouse built from the UAF model gives `ready` with the database's name in the check, and `ran 0 statements` in the apply.

## Examples

On the development computer, the system's CMDB-kit workspace, `C:\cm\projects\cmdb-workspace`, is on the UAF model. The backup copy of the workspace ran in Git Bash and in PowerShell, each into `C:\cm\backups\2026-11-14-121`, and ended at the next prompt. The dry run of the move, in both shells, stopped at the map's message, exited 2, and left the workspace as it was.

```text
$ cm cmdb records move /c/cm/env/cmdb-env/share/cmdb-kit/schema/uaf --out model-uaf --dry-run
The map names what the models lack: Person: the old model has no such type; Organization: the old model has no such type; Team: the old model has no such type; Vendor: the old model has no such type; ...
```

`cm cmdb model check` showed `no fault`, and `cm cmdb records check` showed `2581 records, no finding`. The rebuild in PowerShell backed the database up and built the tables again.

```text
CM: backed up to C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\CM_20261114T213203.bak, verified
CM: dropped with 878 statements, built with 4484
```

For the DBA group's way, the tables and foreign keys of `cm` were dropped with `sqlcmd`, signed in with a Windows account in `sysadmin`, and the schema stayed. The script written with `--empty` had 4485 statements, and `sqlcmd -b` stopped at its first one.

```text
Msg 2714, Level 16, State 6, Server <sql-server>, Line 1
There is already an object named 'cm' in the database.
```

`cm cmdb tables check` then listed each table the database lacked, and exited 1. The script written with `--empty` left off had 4484 statements, the 4485 of `--empty` less its `CREATE SCHEMA`, and `sqlcmd` ran it to its last statement. The check showed `CM: ready`, and `cm cmdb records load` ended with `CM: added 2581, changed 0, links 58`. Its dry run then showed `Would change:` and `CM: no change`.

In `C:\cm\projects\cm-workspace`, whose warehouse is in `CM`, `cm warehouse tables check` showed `CM: ready`, the apply showed `CM: ran 0 statements`, and the dimension load left each row unchanged, in Git Bash and in PowerShell.

## Check

`cm cmdb tables check` shows `ready`, and `cm cmdb records load --dry-run` shows `Would change:` and the database's name with `no change`. `cm warehouse dimensions --dry-run` shows each dimension with `0 opened, 0 closed, 0 retired` and its count of rows `unchanged`. `cm warehouse tables check` lists the pre-UAF dimensions left to drop, and shows `ready` once they are dropped.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| A data file's path, a colon, and why the file cannot be read | A data file is not JSON | Correct the file, then run the move again |
| `<path> has no move-map.json; name the folder of the new model` | The folder named is not the kit's UAF model folder | Name `<kit-env>\share\cmdb-kit\schema\uaf` |
| `The map names what the models lack:`, then the names | The workspace's model is the UAF model already, or the installed kit predates the map | Run `cm cmdb model check`. `no fault` means the records are on the UAF model, so go on to Records Check. A fault means the kit predates the map. Install the kit again, and check that `model.folder` names the workspace's model |
| `The settings file does not mark <cm-database> rebuildable` | The `database` section lacks the line `rebuildable = true` | Add the line, or have the DBA group drop and build the tables |
| `Cannot reach` with the database and `CM_WAREHOUSE_PASSWORD is not set` | The warehouse password is not set in this terminal on Bravo | Set it. See [Warehouse](../Configuration/Warehouse.md). |
| `There is already an object named 'cm' in the database`, from the DBA group's run of the script | The script was written with `--empty`, and the database kept the schema `cm` | Write the script again with `--empty` left off, and run it |
