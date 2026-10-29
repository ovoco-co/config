# Warehouse History

A dimension in the warehouse keeps each version of a configuration item, and not only the version in effect today. This page explains how a dimension load changes a dimension's rows, and how a fact finds the version it joins. The configuration management lead and the dashboard authors read it. [Load The Warehouse](../Tasks/Load-The-Warehouse.md) gives the steps of the loads.

## Versions

A dimension row is one version of an item. Its columns give the dates the version was in effect.

| Column | Value |
| --- | --- |
| `effective_from` | When the row came into effect |
| `effective_to` | When a later row, or the item's retirement, took its place. Empty while the row is in effect |
| `is_current` | 1 on the row in effect today, and 0 on the others |
| `row_status` | `retired` on the last row of an item that is absent from the CM tables. `unknown` on the unknown row. `current` on the other rows, including a closed one |

`is_current` and `effective_to` say which row of an item is in effect. `row_status` says only whether the item is gone.

## Load

A dimension load reads the time from SQL Server once, and gives that time to each row it changes. It compares each record in the CM tables with the item's current row. The Name is what it compares by.

| The CM tables have | The dimension has | The load |
| --- | --- | --- |
| A record | No current row for its Name | Opens a row |
| A record | A current row with the same values | Leaves the row as it is |
| A record | A current row with a value that differs | Closes the row at the load's time, then opens a row with the record's values |
| No record | A current row | Closes the row at the load's time and marks it `retired` |

A closed or retired row stays in the table, so a past fact still joins the item it named.

## Joins

A fact names an item by its Name, as an install names its site system. The load matches the Name without regard to capital letters or to spaces at either end. It joins the row that was in effect at the end of the fact's day.

| The fact's day | The row it joins |
| --- | --- |
| Inside a row's dates | That row |
| Before the item's first row | The first row |
| After the item's last row closed | The last row |
| No day on the fact | The item's current row, or its last row when it is retired |

## Unknown Key

Each dimension has a row with the key -1, named `Unknown`. The first load that is not a dry run adds it. A fact whose Name no dimension row has takes -1, so the fact is kept and the dashboards still count it. The fact load prints each such Name. Have the item added in CMDB-kit and the CM tables written again, as [Load The Warehouse](../Tasks/Load-The-Warehouse.md) gives in the step for the printed Names. Then run the dimension load and the fact load again. The fact takes the item's key, and the fact load counts it as changed.
