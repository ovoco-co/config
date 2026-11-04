# Load The Warehouse

Load the dimensions from the CM tables, then load the facts from the record export, so the dashboards show the work as it stands. The configuration management lead does this on the reporting schedule, on each network where the dashboards are. One warehouse can have the facts of both networks. Each row has the network of the export it came from, so a dashboard reads both networks together, and a count for one network filters on the `network` column. Load the dimensions first. A fact finds its site, site system, and release in the dimensions, so a fact loaded before them takes the unknown key. [Warehouse](../Overviews/Warehouse.md) explains what a load changes. Where a network has a workspace folder for each project, the section Workspace Folder For Each Project says how each folder loads.

## Prerequisites

- The warehouse's tables built, and the terminal set up as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives, including the password, where the settings file's `authentication` is `sql`. The loads need the rights to read the CM tables, and to read, add, and change the rows of the warehouse's tables. Adding the unknown row also needs the right to alter the warehouse's tables. A warehouse built by an earlier kit can lack tables or columns that [Warehouse Tables](../Reference/Warehouse-Tables.md) lists, such as `fact_atc_measure`. [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) adds them under Create The Tables, with no change to the rows the warehouse has.
- CMDB-kit's `cmdb records load` run since the configuration items last changed, so the CM tables have them. Once CMDB-kit's cutover is recorded, which makes the CM database the master record, its `cmdb sets amend` writes the CM tables in place of the load. CMDB-kit's manual covers both.
- The record export, in `<records-folder>`. `<records-folder>` is the folder the export is in. Where you exported, it is `output/records` under the workspace folder. Where the export came from the other network, it is the folder `cm transfer receive` checked. [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) writes it, and [Record Export Files](../Reference/Record-Export-Files.md) shows its files.

## Steps

### Try The Dimension Load

See what the dimension load would change. The dry run reads the CM tables and the dimensions, and leaves both as they were.

PowerShell:

```powershell
cm warehouse dimensions --dry-run
```

Bash:

```bash
cm warehouse dimensions --dry-run
```

The kit prints a line for each dimension, such as `dim_site: 2 opened, 1 closed, 0 retired, 40 unchanged`. Then it prints a line for each row it would change, such as `dim_site: open North Field`, `close`, or `retire` with the Name. Its last line is `Dry run: nothing written`.

### Load The Dimensions

Load the dimensions. The whole load is one transaction, with one time from SQL Server for each row it changes.

PowerShell:

```powershell
cm warehouse dimensions
```

Bash:

```bash
cm warehouse dimensions
```

The kit prints the line for each dimension, with the counts of the rows it opened, closed, retired, and left unchanged.

### Try The Fact Load

See what the fact load would change. The kit first compares each file it loads with the export's manifest, and refuses the whole export when one differs.

PowerShell:

```powershell
cm warehouse facts --from <records-folder> --dry-run
```

Bash:

```bash
cm warehouse facts --from <records-folder> --dry-run
```

The kit prints a line for each fact, such as `fact_install: 120 read, 3 added, 0 changed, 117 unchanged`. Then it prints the `has no`, `names no`, and `Not loaded:` lines that Load The Facts describes, where there are any, and a `has no` or `names no` line makes the kit exit 1. It prints a line for each of the two dimensions it reads from the export, `dim_iteration` and `dim_area_path`, such as `dim_iteration: 2 opened, 0 closed, 0 retired, 6 unchanged`, with no line for each of their rows. Then it prints a line for each fact row it would add or change, such as `fact_install: add 121`, with the row's identity. Its last line is `Dry run: nothing written`.

### Load The Facts

Load the facts. The whole load is one transaction.

PowerShell:

```powershell
cm warehouse facts --from <records-folder>
```

Bash:

```bash
cm warehouse facts --from <records-folder>
```

The kit prints the line for each fact and for each of the two dimensions it reads from the export. A line such as `dim_iteration: left as it was, since the export has no iteration records` means the export has no `iteration` file, and the warehouse keeps the iterations it had; export again with the types Export The Records For The Warehouse names. A line such as `fact_install: dim_site_system has no North Planner` names a Name no dimension row has. A line such as `fact_install: install 3 names no system` names an install whose site, system, or release is empty. Either makes the kit exit 1, and the fact is kept with the unknown key. A line `Not loaded:` names the record types in the export that the load does not read.

### Add The Missing Items

Have an item added for each Name the load printed. The person who keeps the CMDB adds the item in CMDB-kit and writes the CM tables again, with `cmdb records load`, or with `cmdb sets amend` once the cutover is recorded. Then load the dimensions and the facts again. The fact takes the item's key, and the load counts it as changed. For an install that names no site, system, or release, correct the install report and load it again with [Load Install Reports And Run The Site Comparison](Load-Install-Reports-And-Run-The-Site-Comparison.md). Then export, and load the facts again.

## Check

Load the dimensions and the facts a second time, with the same export. Each dimension's line shows `0 opened, 0 closed, 0 retired`, those of the facts load among them, and each fact's line `0 added, 0 changed`. The kit exits 0, or 1 while a Name it printed still joins no dimension row.

Read the load control table with `cm warehouse control`, as [Warehouse Tables](../Reference/Warehouse-Tables.md) shows under Load Control. It has a row for `dimensions` in the settings file's workspace and network and a row for `facts` in the export's, each with the time the load last ran to its end. The `facts` row's watermark is the time of the export it loaded. Where the warehouse also has the other network's facts, that network has its own `facts` row.

## Workspace Folder For Each Project

Where a network has a workspace folder for each project, load the warehouse from each folder in turn, with the same commands. Put the `warehouse` section in the settings file of each folder you load from. The facts load adds the rows an export has, changes the rows that differ, and removes none, so the facts of each folder are in the warehouse together. Give each folder its own workspace name, as [Set Up The Settings File](Set-Up-The-Settings-File.md) says under Second Project, since a fact's `observed_in_run` names the workspace of the export that wrote it.

The kit knows a fact by its network, its workspace, and its number, so the facts of two folders on one network stay apart, though each store numbers its installs from 1. The iterations and the area paths start with their project's name, and a facts load changes those of the projects its export has, so each project's stay when another project's folder loads. The load control table keeps a `facts` row for each workspace, with the time of the export loaded last.

## Untested

- The dashboards themselves. The counts each dashboard shows were run as queries on the warehouse, and equal what the kit's reports print for the same store. The site comparison's installs equal what `cm install list` prints. The change status counts equal what `cm status changes` prints. Both count a Feature, with or without a parent, and a Bug with no parent, by the state of its latest move. To prove the dashboards, point the change status and site comparison workbooks at the warehouse after a load, and compare their counts with the two reports.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check` | The warehouse's tables differ from the plan, or still have an index the plan replaces, such as the identity index of a warehouse built before the `network` column | Run the check, then build what it lists, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) shows |
| A line naming a CM table, then `the plan is not ready, run cm warehouse tables plan` | The CM database lacks a CM table that a dimension reads | Have CMDB-kit build its tables, then plan again |
| `No manifest: <records-folder>/manifest.json` | The folder is not a record export | Give the folder `cm record export` wrote, or the one `cm transfer receive` checked |
| `manifest.json: not JSON`, or `manifest.json: not the manifest of a record export` | The folder's `manifest.json` is another file | Give the folder `cm record export` wrote |
| `manifest.json lists no <record-type>; export it with cm record export --type <record-type>` | The export left out a record type the load reads | Export again, as [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) gives the command |
| `<file>: the manifest lists it and the folder lacks it` | A file was left behind when the folder was copied | Copy the whole folder |
| `<file>: its size differs from the manifest`, or `its hash differs from the manifest` | The file changed after the export, as when a spreadsheet saved it | Export again. Open the files read-only |
| `<file>: has` a count `rows and the manifest states` another | The file changed after the export | Export again |
| `<file>: lacks the field <field>` | The export came from a kit that writes other fields | Install the same version of the kit on both networks |
| `<file>: <field> <value> is not a whole number`, `is not a time`, or `is not a day` | A value in the export is not of its field's kind | Correct the record, export again, and load again |
| The first line of a statement, then the server's reason | The server refused a statement, and the load changed no row | Read the reason. For a missing right, grant it to the sign-in on the server |
| `Cannot reach <cm-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_PASSWORD is not set`, or the same with `<warehouse-database>` | The terminal has no password for a SQL login | Set the password, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) shows under Set The Password |
| `Cannot reach <cm-database> on <sql-server>:<sql-port>:`, or the same with `<warehouse-database>`, then the server's reason, other than the line above | The server is down or blocked, the database is absent, or the server refused the sign-in | Check the server's name and port in the settings file, and the password variable |
