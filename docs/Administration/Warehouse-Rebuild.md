# Warehouse Rebuild

Drop the warehouse's tables, build them again, and load them. The configuration management lead does this on a warehouse whose rows all come from the loads.

## Schedule

Rebuild after the CM database is rebuilt.

## Steps

### Back Up The Warehouse (A/B)

Back up the warehouse, the one copy of what the rebuild loses. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md).

### See What The Drop Does (A/B)

Print what the drop would remove. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md).

### Drop The Warehouse Tables (A/B)

Drop the tables in one transaction. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md).

### Build The Warehouse Tables (A/B)

Build the tables again. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md).

### Load The Dimensions (A/B)

Load the dimensions from the CM tables. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md).

### Write The Record Export (A/B)

Where the warehouse is on this network, write the record export. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md).

### Load The Facts (A/B)

Load the facts from each export. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md).

### Check The Rebuild (A/B)

Check the warehouse's tables and rows. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md), under Check.
