# Warehouse

Warehouse builds the reporting warehouse in SQL Server and loads it. The warehouse is the set of database tables your dashboards read. The configuration management lead or the database designer runs it, on the reporting schedule, on each network where the dashboards are. Its tables are of two kinds. A dimension is a table of the configuration items of one type, such as the products or the site systems, as they were on each day. A fact is a table of events, such as a work item moving from one state to the next, or a release installed on a site system.

## Behavior

The warehouse is the schema `wh` in the CM database, the SQL Server database where CMDB-kit keeps the configuration items, in its CM tables. The settings file's `warehouse` section names the server and the CM database. It can also name a database of its own for the warehouse, on the same server. [Settings File](../Reference/Settings-File.md) lists its lines.

### Tables Command

The tables command reads the CM tables' columns from the CM database and plans the warehouse's tables from them. A dimension has a column for each reference, number, flag, date, and text column of its CM table, such as a site system's site or its serial number. A column of another type is left out. The command writes the plan as a script, compares the warehouse database with it, or creates what the warehouse database lacks.

### Dimensions Command

The dimensions command, the dimension load, reads the CM tables with `SELECT` statements alone, and changes rows only in the warehouse's tables. It brings each dimension to its CM table and keeps the rows it replaces, as Dimension History gives.

### Facts Command

The facts command, the fact load, reads the record export, the CSV files that `cm record export` writes with their manifest. It checks the files it loads, of work items, their state changes, installs, and iterations, against the manifest, and refuses the whole export when one differs. It names the export's other files as not loaded. It makes a row for each state change of a work item and a row for each install. An install names its site, its site system, and its release. The load finds each of them in its dimension, as Fact Join gives, and a Name no dimension has takes the unknown key, as Unknown Key gives.

### Load Transaction

Each load runs in one transaction. When the server refuses a statement part way through a load, the kit rolls the load back, and every table is as it was before the load. A second load of the same records changes no dimension or fact row, and records its run in `load_control`. A dry run prints what a load would change and leaves the tables as they were.

## Dimension History

A dimension keeps each version of an item, so a fact joins an item as the item was on the fact's day. A dimension row is one version of an item. Its columns give the dates the version was in effect.

| Column | Value |
| --- | --- |
| `effective_from` | When the row came into effect |
| `effective_to` | When a later row, or the item's retirement, took its place. Empty while the row is in effect |
| `is_current` | 1 on the row in effect today, and 0 on the others |
| `row_status` | `retired` on the last row of an item that is absent from the CM tables. `unknown` on the unknown row. `current` on the other rows, including a closed one |

`is_current` and `effective_to` say which row of an item is in effect. `row_status` says only whether the item is gone.

### Dimension Load

A dimension load reads the time from SQL Server once, and gives that time to each row it changes. It compares each record in the CM tables with the item's current row. The Name is what it compares by.

| The CM tables have | The dimension has | The load |
| --- | --- | --- |
| A record | No current row for its Name | Opens a row |
| A record | A current row with the same values | Leaves the row as it is |
| A record | A current row with a value that differs | Closes the row at the load's time, then opens a row with the record's values |
| No record | A current row | Closes the row at the load's time and marks it `retired` |

A closed or retired row stays in the table, so a past fact still joins the item it named.

### Fact Join

A fact names an item by its Name, as an install names its site system. The load matches the Name without regard to capital letters or to spaces at either end. It joins the row that was in effect at the end of the fact's day.

| The fact's day | The row it joins |
| --- | --- |
| Inside a row's dates | That row |
| Before the item's first row | The first row |
| After the item's last row closed | The last row |
| No day on the fact | The item's current row, or its last row when it is retired |

## Unknown Key

Each dimension has a row with the key -1, named `Unknown`. The first load that is not a dry run adds it. A fact whose Name no dimension row has takes -1, so the fact is kept and the dashboards still count it. The fact load prints each such Name. Have the item added in CMDB-kit and the CM tables written again, then run the dimension load and the fact load again, as [Load The Warehouse](../Tasks/Load-The-Warehouse.md) gives. The fact then takes the item's key, and the fact load counts it as changed.

## Commands

| Command | Result |
| --- | --- |
| `cm warehouse tables plan` | Prints the warehouse's tables, planned from the CM tables |
| `cm warehouse tables script` | Writes the script of what the warehouse database lacks, to run by hand |
| `cm warehouse tables check` | Reports the tables and columns the warehouse database lacks, and the columns whose description or data type differs from the plan |
| `cm warehouse tables apply` | Creates what the warehouse database lacks and sets the descriptions |
| `cm warehouse dimensions` | Brings the dimensions to the CM tables |
| `cm warehouse facts --from <records-folder>` | Loads the state changes and the installs from the record export |

The steps are on [Build The Warehouse Tables](../Tasks/Build-The-Warehouse-Tables.md) and [Load The Warehouse](../Tasks/Load-The-Warehouse.md). [Warehouse Tables](../Reference/Warehouse-Tables.md) lists the columns, and [Reports](../Reference/Reports.md) says what each command prints.

## Records

Warehouse writes no record in the store. It owns the dimensions and the facts in the warehouse's schema, and the `load_control` table, where each load records its run. It reads the CM tables, which CMDB-kit's `cmdb records load` writes, and the record export, which Record writes. [Exchanges](../Reference/Exchanges.md) says who takes the warehouse.
