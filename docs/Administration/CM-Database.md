# CM Database

Build the CM database's tables and the warehouse's tables, and give the lead access to the design databases. The database designer does this when the database is new and after a model change. Where the kits' login cannot create tables, a database administrator runs the script the kit writes.

## Steps

### Plan The CM Tables (A/B)

Print the tables the model needs. For the commands, see CMDB-kit's manual, page Build The CM Tables, under Plan.

### Write The CM Tables Script (A/B)

Where the kit's login cannot create tables, write the script of what the database lacks, for a database administrator to run. For the commands, see CMDB-kit's manual, page Build The CM Tables, under Script.

### Apply The CM Tables (A/B)

Where the kit's login can create tables, create what the database lacks. For the commands, see CMDB-kit's manual, page Build The CM Tables, under Apply.

### Add The Warehouse Section (A/B)

Add the `warehouse` section to cm-kit's settings file. For the commands, see [Build The Warehouse Tables](../Tasks/Build-The-Warehouse-Tables.md).

### Set The Warehouse Password (A/B)

Put the warehouse login's password in the variable cm-kit reads, where the warehouse uses a SQL login. For the commands, see [Build The Warehouse Tables](../Tasks/Build-The-Warehouse-Tables.md).

### Plan The Warehouse Tables (A/B)

Print the warehouse's tables, planned from the CM tables. For the commands, see [Build The Warehouse Tables](../Tasks/Build-The-Warehouse-Tables.md).

### Write The Warehouse Script (A/B)

Where the kit's login cannot create tables, write the script of the warehouse's tables, for a database administrator to run. Leave out `--empty` where the database has part of the warehouse. For the commands, see [Build The Warehouse Tables](../Tasks/Build-The-Warehouse-Tables.md).

### See What The Kit Would Create (A/B)

Print what the kit would create, with a dry run. For the commands, see [Build The Warehouse Tables](../Tasks/Build-The-Warehouse-Tables.md).

### Create The Warehouse Tables (A/B)

Where the kit's login can create tables, create the warehouse's tables. For the commands, see [Build The Warehouse Tables](../Tasks/Build-The-Warehouse-Tables.md).

### Fill The Manuals Again (A/B)

Fill the manuals again, so the copies show the warehouse section's values. For the commands, see [Fill The Manual With Your Values](../Tasks/Fill-The-Manual-With-Your-Values.md), under Fill The Manual.

### Give The Lead Access To The Design Databases (B)

A database administrator gives the lead's login the right to read each design database's objects. For the commands, see [Give The Lead Access To The Database Designs](../Tasks/Give-The-Lead-Access-To-The-Database-Designs.md).
