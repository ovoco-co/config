# Warehouse Rebuild

Drop the warehouse's tables, build them again, and load them from the CM tables and the record export. The configuration management lead does this on a warehouse whose rows all come from the loads, such as after the CMDB module rebuilds the CM database, or where the tables drifted further than a create can bring back. A rebuild loses each dimension's closed rows, which are the versions of an item before its current one. The loads do not make them again. It also loses each fact whose record export is gone. After this page, the warehouse has each table the plan states, loaded again from the CM tables and the export. Restore a recent backup of the database in place of the rebuild when one will do. See [Restores](Restores.md).

Hold every warehouse load, yours and each other session's, until Facts, below. A load into a warehouse half built writes rows the rebuild then builds over.

## Before You Begin

- A terminal set up for the kits, with the warehouse password set on Bravo. See [Workspaces](../Installation/Workspaces.md) and Warehouse Settings on [Warehouse](../Configuration/Warehouse.md).
- The `warehouse` section of cm-kit's settings file marks the warehouse `rebuildable = true`. Add the line in a text editor only where every row of the warehouse comes from the loads.
- A login with the right to drop the warehouse's tables. The section's `rebuild_user` line names a login with that right when the everyday login lacks it, and its password goes in `CM_WAREHOUSE_REBUILD_PASSWORD`. On Alpha's Prod and Test databases, the DBA group drops and builds the tables, from the statements the kit shows.
- The record export of each network whose facts are in the warehouse. The other network's export comes in a transfer.

## Backup

Back up the warehouse. The backup is the one copy of what the rebuild loses.

The `warehouse` section's `database` line names the warehouse's own database, and a section that leaves the line out puts the warehouse in the CM database. Back up the database, or on Alpha ask the DBA group for the backup. See Database Backup on [Backups](Backups.md). A restore of that backup takes the CM tables back to the day of the backup too, so reload the CM tables with the CMDB module after one.

Back up a warehouse in a database of its own in SQL Server Management Studio, and verify the backup.

## Drop

### Dry Run

`<warehouse-database>` is the database the section's `database` line names, or the CM database when the section leaves that line out. You type its name back after `--confirm`. The dry run shows the statements, and the tables stay as they are.

PowerShell:

```powershell
cm warehouse tables drop --confirm <warehouse-database> --dry-run
```

Git Bash:

```bash
cm warehouse tables drop --confirm <warehouse-database> --dry-run
```

The kit shows the `SET` lines of the session's options, then a `DROP TABLE` for each of its tables the database has. The facts come first, then the dimensions, then the load control table, each ended with `GO`. It drops only the tables it writes, so a table the team added to the schema stays. The dry run, like the drop, stops with `does not mark <warehouse-database> rebuildable` where the section lacks `rebuildable = true`, and checks the name after `--confirm`.

### Tables Dropped

Drop the tables in one transaction when the kit's login may drop them. On Alpha's Prod and Test, give the DBA group the statements the dry run showed, to run in `<warehouse-database>`.

PowerShell:

```powershell
cm warehouse tables drop --confirm <warehouse-database>
```

Git Bash:

```bash
cm warehouse tables drop --confirm <warehouse-database>
```

The kit shows `<warehouse-database>: dropped` and the count of tables, such as `CM_TEST: dropped 25 tables`.

## Build

### Tables

Create the tables when the kit's login may create them. On Alpha's Prod and Test, write the script for the DBA group instead, with `cm warehouse tables script`. Leave `--empty` off. The drop keeps the schema `wh`, and a script written with `--empty` starts with `CREATE SCHEMA [wh]`, which stops on that schema. See Warehouse Tables on [Warehouse](../Configuration/Warehouse.md).

PowerShell:

```powershell
cm warehouse tables apply
cm warehouse tables check
```

Git Bash:

```bash
cm warehouse tables apply
cm warehouse tables check
```

The apply shows `<warehouse-database>: ran` and the count of statements, and the check `<warehouse-database>: ready`.

## Load

### Dimensions

PowerShell:

```powershell
cm warehouse dimensions
```

Git Bash:

```bash
cm warehouse dimensions
```

The kit shows a line for each dimension, with the rows it opened, closed, retired, and left unchanged.

### Record Export

Write the records the warehouse reads into `output/records`, which replaces the export the folder had. Name the record types the warehouse loads alone, so the files hold what the warehouse needs.

PowerShell:

```powershell
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
```

Git Bash:

```bash
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
```

The kit shows a table with the columns `Record type`, `File`, and `Rows`, then `Wrote` and the path of `manifest.json`.

### Facts

Load the facts from each export. `<records-folder>` is `output/records` for this network's, or the arrival folder `cm transfer receive` checked for the other network's.

PowerShell:

```powershell
cm warehouse facts --from <records-folder>
```

Git Bash:

```bash
cm warehouse facts --from <records-folder>
```

The kit shows a line for each fact, with the rows it read, added, changed, and left unchanged. Its last lines are the iteration and area path dimensions, which the facts load fills.

<!-- vale Kit.HeadingVerb = NO -->
## Rebuild Check
<!-- vale Kit.HeadingVerb = YES -->

Load the dimensions and the facts a second time. The second load leaves a rebuilt warehouse as it is.

PowerShell:

```powershell
cm warehouse dimensions
cm warehouse facts --from <records-folder>
```

Git Bash:

```bash
cm warehouse dimensions
cm warehouse facts --from <records-folder>
```

Each dimension's line reads `0 opened, 0 closed, 0 retired`, and each fact's line `0 added, 0 changed`.

## Examples

On the development computer, the warehouse in `CM_TEST`, which the workspace `C:\cm\projects\proto-workspace` names, was rebuilt. Its rows all come from the loads. `cm cmdb backup`, run in Git Bash in a CMDB workspace that names `CM_TEST`, backed the database up first.

```text
CM_TEST: backed up to C:\Program Files\Microsoft SQL Server\MSSQL16.SQLEXPRESS\MSSQL\Backup\CM_TEST_20261114T212234.bak, verified
```

The settings file lacked the `rebuildable` line, so the dry run stopped and exited 2.

```text
The settings file does not mark CM_TEST rebuildable; the drop needs warehouse.rebuildable = true
```

With `rebuildable = true` added under `[warehouse]`, the dry run showed the session's `SET` lines and 25 `DROP TABLE` statements, and exited 0.

```text
SET ANSI_NULLS, QUOTED_IDENTIFIER, ANSI_PADDING, ANSI_WARNINGS, ARITHABORT, CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;
GO
DROP TABLE [wh].[fact_work_item_transition];
GO
...
DROP TABLE [wh].[dim_area_path];
GO
DROP TABLE [wh].[load_control];
GO
```

The drop in Git Bash showed `CM_TEST: dropped 25 tables`. The build and the loads then ran in PowerShell. The apply showed `CM_TEST: ran 472 statements`, and the check `CM_TEST: ready`. Each dimension opened its rows.

```text
dim_system: 22 opened, 0 closed, 0 retired, 0 unchanged
dim_software: 50 opened, 0 closed, 0 retired, 0 unchanged
...
dim_service: 12 opened, 0 closed, 0 retired, 0 unchanged
```

The record export listed the files and their rows, then `Wrote C:\cm\projects\proto-workspace\output\records\manifest.json`. The facts load added each row it read.

```text
fact_work_item_transition: 96 read, 96 added, 0 changed, 0 unchanged
fact_work_item_revision: 233 read, 233 added, 0 changed, 0 unchanged
...
fact_atc_measure: 10178 read, 10178 added, 0 changed, 0 unchanged
...
dim_iteration: 10 opened, 0 closed, 0 retired, 0 unchanged
dim_area_path: 1 opened, 0 closed, 0 retired, 0 unchanged
```

For Rebuild Check, Git Bash ran the apply and both loads again. The apply showed `CM_TEST: ran 0 statements`. Each dimension's line read `0 opened, 0 closed, 0 retired`, and each fact's line `0 added, 0 changed`. The `rebuildable` line was then taken out again.

The DBA group's way was then run on the same warehouse. After the drop, the script written with `--empty` had 473 statements, starting with `CREATE SCHEMA [wh]`, and `sqlcmd -b` stopped at it.

```text
Msg 2714, Level 16, State 6, Server <sql-server>, Line 1
There is already an object named 'wh' in the database.
```

The script written with `--empty` left off had 472 statements, the 473 of `--empty` less its `CREATE SCHEMA`. `sqlcmd` ran it to its last statement, the check showed `CM_TEST: ready`, and both loads opened and added the rows again.

## Check

`cm warehouse tables check` shows `<warehouse-database>: ready`. The second loads show `0 opened, 0 closed, 0 retired` for each dimension, and `0 added, 0 changed` for each fact.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `The settings file does not mark <warehouse-database> rebuildable; the drop needs warehouse.rebuildable = true` | The `warehouse` section lacks the line `rebuildable = true` | Add the line to a warehouse whose every row comes from the loads |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_REBUILD_PASSWORD is not set, and Credential Manager has no cm-kit/CM_WAREHOUSE_REBUILD_PASSWORD` | The section names a `rebuild_user`, and Credential Manager has no password for it | Set the variable to the rebuild login's password, and run the drop again |
| `--confirm names <name>, and the settings file names <warehouse-database>` | The name typed back differs from the warehouse's database | Type the database's name exactly |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>` | The server or the database is absent, or the sign-in is refused | Set the password again, or check the sign-in's login on the server |
| A `DROP TABLE` or a create statement, then the server's reason | The login lacks the right | Give the DBA group the statements, as the steps give for Alpha |
| `There is already an object named 'wh' in the database`, from the DBA group's run of the script | The script was written with `--empty`, and the drop kept the schema `wh` | Write the script again with `--empty` left off, and run it |
