# Rebuild The Warehouse

Drop the warehouse's tables, build them again, and load them from the CM tables and the record export. The configuration management lead does this on a warehouse whose rows all come from the loads, such as after CMDB-kit rebuilds the CM database, which leaves the warehouse's tables as they were. [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) and [Load The Warehouse](Load-The-Warehouse.md) give each step in full.

A rebuild loses two things for good. One is each dimension's rows of earlier states, which the dimension load cannot make again. The other is each fact whose record export you no longer have. Where a recent backup of the warehouse will do, restore it instead. Where the warehouse is in the CM database, its backup is of the whole database, so restoring it also takes the CM tables back to the day of the backup. Reload the CM tables with CMDB-kit after it. Rebuild only where the backup is too old, or the tables have drifted further than [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) can bring back.

## Prerequisites

- The terminal set up as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives, including the password, where the settings file's `authentication` is `sql`.
- A login with the right to drop the warehouse's tables. Where the everyday login lacks it, the settings file's `rebuild_user` line under `warehouse` names the login that has it, such as a login set up for rebuilds, and the drop signs in as that login. Set its password in the variable `CM_WAREHOUSE_REBUILD_PASSWORD`, or the one the `rebuild_password_variable` line names, as you set the everyday password.
- The settings file's `warehouse` section marks the warehouse `rebuildable = true`. [Settings File](../Reference/Settings-File.md) gives the line. Mark it only where every row of the warehouse comes from the loads.
- The record export of each network whose facts are in the warehouse. Where the warehouse also has the other network's facts, load them again from that network's export, received through a transfer. [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) writes it.

## Steps

Run no warehouse load, and let no other session run one, until the last step. A load into a warehouse half built writes rows the next steps then build over.

1. Back up the warehouse. The backup is the one copy of what the rebuild loses.

   Where the warehouse is in the CM database, back up the whole CM database with CMDB-kit's `cmdb backup`, as CMDB-kit's Back Up The Database page gives. The warehouse is in the CM database where the settings file has no `database` line, or where that line names the CM database. The command reads the backup back to verify it, and prints the path of the backup file. The file is on the SQL Server computer, in the folder the `backup_folder` line of CMDB-kit's settings file names, or in SQL Server's default backup folder. Your computer may have no right to read that folder, so keep the printed path and the time of the backup with your records.

   Where the warehouse has a database of its own, back it up in SQL Server Management Studio and verify the backup.

2. See what the drop would do. `<warehouse-database>` is the warehouse's database, the settings file's `database` line, or its `cm_database` line where it has no `database` line.

   PowerShell:

   ```powershell
   cm warehouse tables drop --confirm <warehouse-database> --dry-run
   ```

   Bash:

   ```bash
   cm warehouse tables drop --confirm <warehouse-database> --dry-run
   ```

   The kit prints a `DROP TABLE` for each of its tables the database has, the facts first, then the dimensions, then the load control table, each ended with `GO`. It drops a table only where the kit writes it, so a table the team added to the warehouse's schema stays.

3. Drop the tables. The kit drops them in one transaction.

   PowerShell:

   ```powershell
   cm warehouse tables drop --confirm <warehouse-database>
   ```

   Bash:

   ```bash
   cm warehouse tables drop --confirm <warehouse-database>
   ```

   The kit prints `<warehouse-database>: dropped` and the count of tables.

4. Build the tables.

   PowerShell:

   ```powershell
   cm warehouse tables apply
   ```

   Bash:

   ```bash
   cm warehouse tables apply
   ```

   The kit prints `<warehouse-database>: ran` and the count of statements.

5. Load the dimensions.

   PowerShell:

   ```powershell
   cm warehouse dimensions
   ```

   Bash:

   ```bash
   cm warehouse dimensions
   ```

   The kit prints a line for each dimension, each row opened.

6. Write the record export, where the warehouse is on this network, as [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) gives in its step that writes the records. The kit prints a table of the files it wrote and their rows, then `Wrote` and the path of `manifest.json`.

7. Load the facts from each export. `<records-folder>` is `output/records`, or the folder `cm transfer receive` checked for the other network's export.

   PowerShell:

   ```powershell
   cm warehouse facts --from <records-folder>
   ```

   Bash:

   ```bash
   cm warehouse facts --from <records-folder>
   ```

   The kit prints a line for each fact, each row added.

## Check

Compare the warehouse database with the plan, then load the dimensions and the facts a second time.

PowerShell:

```powershell
cm warehouse tables check
cm warehouse dimensions
cm warehouse facts --from <records-folder>
```

Bash:

```bash
cm warehouse tables check
cm warehouse dimensions
cm warehouse facts --from <records-folder>
```

The check prints `<warehouse-database>: ready`. Each dimension's line shows `0 opened, 0 closed, 0 retired`, and each fact's line `0 added, 0 changed`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `The settings file does not mark <warehouse-database> rebuildable; the drop needs warehouse.rebuildable = true` | The settings file's `warehouse` section has no `rebuildable = true` | Add the line, where every row of the warehouse comes from the loads |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_REBUILD_PASSWORD is not set` | The settings file names a `rebuild_user`, and its password is not set in this terminal | Set the variable to the rebuild login's password, or the variable the `rebuild_password_variable` line names, and run the drop again |
| `--confirm names <name>, and the settings file names <warehouse-database>` | The name typed back differs from the warehouse's database | Type the database's name exactly |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>` | The server or the database is absent, or the sign-in is refused | Set the password again, as the step that sets it on [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) shows, or check the sign-in's login on the server |
