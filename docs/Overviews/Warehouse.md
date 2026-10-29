# Warehouse

Warehouse builds the reporting warehouse in SQL Server and loads it. The warehouse is the set of database tables your dashboards read. The configuration management lead or the database designer runs it, on the reporting schedule, on each network where the dashboards are. Its tables are of two kinds. A dimension is a table of the configuration items of one type, such as the products or the site systems, as they were on each day. A fact is a table of events: a work item moving from one state to the next, or a release installed on a site system.

## Behavior

The warehouse is the schema `wh` in the CM database, the SQL Server database where CMDB-kit keeps the configuration items, in its CM tables. The settings file's `warehouse` section names the server and the CM database. It can also name a database of its own for the warehouse, on the same server. [Settings File](../Reference/Settings-File.md) lists its lines.

The tables command reads the CM tables' columns from the CM database and plans the warehouse's tables from them. A dimension has a column for each reference, number, flag, date, and text column of its CM table, such as a site system's site or its serial number. A column of another type is left out. The command writes the plan as a script, compares the warehouse database with it, or creates what the warehouse database lacks.

The dimension load reads the CM tables with `SELECT` statements alone, and changes rows only in the warehouse's tables. It brings each dimension to its CM table and keeps the rows it replaces, so a fact joins an item as the item was on the fact's day. [Warehouse History](../Concepts/Warehouse-History.md) explains the rows.

The fact load reads the record export, the CSV files that `cm record export` writes with their manifest. It checks the files it loads, of work items, their state changes, installs, and iterations, against the manifest, and refuses the whole export when one differs. It names the export's other files as not loaded. It makes a row for each state change of a work item and a row for each install. An install names its site, its site system, and its release. The load finds each of them in its dimension. A Name no dimension has takes the unknown key, and the load prints the Name.

Each load runs in one transaction. When the server refuses a statement part way through a load, the kit rolls the load back, and every table is as it was before the load. A second load of the same records changes no dimension or fact row, and records its run in `load_control`. A dry run prints what a load would change and leaves the tables as they were.

## Commands

| Command | Result |
| --- | --- |
| `cm warehouse tables plan` | Prints the warehouse's tables, planned from the CM tables |
| `cm warehouse tables script` | Writes the script of what the warehouse database lacks, to run by hand |
| `cm warehouse tables check` | Reports what the warehouse database lacks, describes otherwise, or types otherwise |
| `cm warehouse tables apply` | Creates what the warehouse database lacks and sets the descriptions |
| `cm warehouse dimensions` | Brings the dimensions to the CM tables |
| `cm warehouse facts --from <records-folder>` | Loads the state changes and the installs from the record export |

The steps are on [Build The Warehouse Tables](../Tasks/Build-The-Warehouse-Tables.md) and [Load The Warehouse](../Tasks/Load-The-Warehouse.md). [Warehouse Tables](../Reference/Warehouse-Tables.md) lists the columns, and [Reports](../Reference/Reports.md) says what each command prints.

## Records

Warehouse writes no record in the store. It owns the tables in the warehouse's schema: the dimensions, the facts, and `load_control`, where each load records its run. It reads the CM tables, which CMDB-kit's `cmdb records load` writes, and the record export, which Record writes. [Exchanges](../Reference/Exchanges.md) says who takes the warehouse.
