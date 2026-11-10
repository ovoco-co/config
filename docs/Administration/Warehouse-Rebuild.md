# Warehouse Rebuild

Drop the warehouse's tables, build them again, and load them from the CM tables and the record export. The configuration management lead does this on a warehouse whose rows all come from the loads, such as after CMDB-kit rebuilds the CM database, or where the tables drifted further than a create can bring back. A rebuild loses each dimension's rows of earlier states, which no load makes again, and each fact whose record export you no longer have. Where a recent backup of the database will do, restore it instead. See [Restores](Restores.md).

Run no warehouse load, and let no other session run one, until Load The Facts. A load into a warehouse half built writes rows the rebuild then builds over.

## Prerequisites

- A terminal set up for the kits, with the warehouse password set on Bravo. See [Workspaces](Workspaces.md) and Set The Warehouse Password on [CM Database](CM-Database.md).
- The `warehouse` section of cm-kit's settings file marks the warehouse `rebuildable = true`. Add the line in a text editor only where every row of the warehouse comes from the loads.
- A login with the right to drop the warehouse's tables. Where the everyday login lacks it, the section's `rebuild_user` line names the login that has it, and its password goes in `CM_WAREHOUSE_REBUILD_PASSWORD`. On Alpha's Prod and Test databases, the DBA group drops and builds the tables, from the statements the kit prints.
- The record export of each network whose facts are in the warehouse. The other network's export comes in a transfer.

## Steps

### Back Up The Warehouse (A/B)

Back up the warehouse. The backup is the one copy of what the rebuild loses.

The warehouse is in the CM database where the settings file's `warehouse` section has no `database` line. Back up the database, or on Alpha ask the DBA group for the backup. See Back Up The CM Database on [Backups](Backups.md). A restore of that backup takes the CM tables back to the day of the backup too, so reload the CM tables with CMDB-kit after one.

Where the warehouse has a database of its own, back it up in SQL Server Management Studio and verify the backup.

### See What The Drop Does (A/B)

`<warehouse-database>` is the warehouse's database, which is the CM database where the section has no `database` line. You type its name back after `--confirm`. The dry run prints the statements and drops no table.

PowerShell:

```powershell
cm warehouse tables drop --confirm <warehouse-database> --dry-run
```

Bash:

```bash
cm warehouse tables drop --confirm <warehouse-database> --dry-run
```

The kit prints a `DROP TABLE` for each of its tables the database has, the facts first, then the dimensions, then the load control table, each ended with `GO`. It drops only the tables it writes, so a table the team added to the schema stays.

### Drop The Warehouse Tables (A/B)

Where the kit's login may drop the tables, drop them, in one transaction. On Alpha's Prod and Test, give the DBA group the statements the dry run printed, to run in `<warehouse-database>`.

PowerShell:

```powershell
cm warehouse tables drop --confirm <warehouse-database>
```

Bash:

```bash
cm warehouse tables drop --confirm <warehouse-database>
```

The kit prints `<warehouse-database>: dropped` and the count of tables.

### Build The Warehouse Tables (A/B)

Where the kit's login may create the tables, create them. On Alpha's Prod and Test, write the script for the DBA group instead, with `cm warehouse tables script --empty`. See Write The Warehouse Script on [CM Database](CM-Database.md).

PowerShell:

```powershell
cm warehouse tables apply
cm warehouse tables check
```

Bash:

```bash
cm warehouse tables apply
cm warehouse tables check
```

The apply prints `<warehouse-database>: ran` and the count of statements, and the check `<warehouse-database>: ready`.

### Load The Dimensions (A/B)

PowerShell:

```powershell
cm warehouse dimensions
```

Bash:

```bash
cm warehouse dimensions
```

The kit prints a line for each dimension, with each row opened.

### Write The Record Export (A/B)

Write the records the warehouse reads into `output/records`, which replaces an earlier export there. Name the record types the warehouse loads, and no other, so the files have no more than the warehouse needs.

PowerShell:

```powershell
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
```

Bash:

```bash
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
```

The kit prints a table with the columns `Record type`, `File`, and `Rows`, then `Wrote` and the path of `manifest.json`.

### Load The Facts (A/B)

Load the facts from each export. `<records-folder>` is `output/records` for this network's, or the arrival folder `cm transfer receive` checked for the other network's.

PowerShell:

```powershell
cm warehouse facts --from <records-folder>
```

Bash:

```bash
cm warehouse facts --from <records-folder>
```

The kit prints a line for each fact, with each row added.

### Check The Rebuild (A/B)

Load the dimensions and the facts a second time. A rebuilt warehouse takes no change from the second load.

PowerShell:

```powershell
cm warehouse dimensions
cm warehouse facts --from <records-folder>
```

Bash:

```bash
cm warehouse dimensions
cm warehouse facts --from <records-folder>
```

Each dimension's line reads `0 opened, 0 closed, 0 retired`, and each fact's line `0 added, 0 changed`.

## Check

`cm warehouse tables check` prints `<warehouse-database>: ready`, and the second loads change no row.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `The settings file does not mark <warehouse-database> rebuildable; the drop needs warehouse.rebuildable = true` | The `warehouse` section has no `rebuildable = true` | Add the line, where every row of the warehouse comes from the loads |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_REBUILD_PASSWORD is not set` | The section names a `rebuild_user`, and its password is not set in this terminal | Set the variable to the rebuild login's password, and run the drop again |
| `--confirm names <name>, and the settings file names <warehouse-database>` | The name typed back differs from the warehouse's database | Type the database's name exactly |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>` | The server or the database is absent, or the sign-in is refused | Set the password again, or check the sign-in's login on the server |
| A `DROP TABLE` or a create statement, then the server's reason | The login lacks the right | Give the DBA group the statements, as the steps give for Alpha |
