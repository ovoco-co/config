# Produce The Work Metrics

Print an iteration's work metrics from the warehouse and get them as files. The metrics are velocity, burndown and burnup, cycle time and lead time, cumulative flow, work by type, and defect rate. The configuration management lead or an analyst does this at the end of each iteration, and when a reader asks for the figures of an iteration still running. The lead gives the files to the team lead, the product owner, and the customer. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts and how to read it, and [Reports](../Reference/Reports.md) explains the lines and columns under Work Metrics Report. [Produce A Status Report](Produce-A-Status-Report.md) covers the reports read from the store.

## Prerequisites

- The warehouse's tables built, and the terminal set up as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives, including the password, where the settings file's `authentication` is `sql`. The command needs the right to read the warehouse's tables.
- The iteration's first and last days set on the server. A project administrator sets them in the project's settings, under Boards, then Project configuration, then Iterations, and that page shows them. An iteration with no days has no metrics.
- The rights and the token the loads need, which [Load The Work Items](Load-The-Work-Items.md), [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md), and [Load The Warehouse](Load-The-Warehouse.md) give.

## Steps

### Update The Warehouse

Load the work items, export the records, and load the facts into the warehouse, so the metrics read the work items as they stand. [Load The Work Items](Load-The-Work-Items.md) gives the first. [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) gives the second, with the `iteration` type it names, since the metrics read the iterations' days from it. [Load The Warehouse](Load-The-Warehouse.md) gives the third under Try The Fact Load and Load The Facts. The metrics read only the facts, so the dimension load is not needed for them. Run the three each time, since a work item can change on the server at any time.

### Print The Iteration Metrics

Print the metrics of the iteration. In place of `<iteration-path>`, type the iteration's path as the server shows it, the project's name then each level after a backslash, in single quotes.

PowerShell:

```powershell
cm status metrics --iteration '<iteration-path>'
```

Bash:

```bash
cm status metrics --iteration '<iteration-path>'
```

The first line reads `Work metrics for`, then the iteration and its days. It ends with the area and the time of the warehouse's last facts load. Where the iteration runs past the day of that load, the days end on that day, and the server's last day is later. The second line gives the count of members, which are the work items the metrics count. A table follows with one row for a figure, its value, and the rule it was counted by. A line then says how the days table is counted, and the days table has one row for each day of the iteration up to the day of the last facts load. Lines after it name the work items a data check found. The last lines read `File:`, then the path of each CSV file the kit wrote.

### Print The Team Metrics

Print the metrics of one team. A team is an area path, which the server shows in a work item's Area field. In place of `<area-path>`, type the team's area path in single quotes. The metrics then count the work items whose area path is that path or one under it.

PowerShell:

```powershell
cm status metrics --iteration '<iteration-path>' --area '<area-path>'
```

Bash:

```bash
cm status metrics --iteration '<iteration-path>' --area '<area-path>'
```

The first line names the area. Without `--area`, the first line reads `all areas`, and the figures are the whole program's.

### Print The Period Metrics

Print the metrics of a period, where the figures span iterations, such as a program increment. In place of `<from>` and `<to>`, type the first and last day of the period.

PowerShell:

```powershell
cm status metrics --period <from>:<to>
```

Bash:

```bash
cm status metrics --period <from>:<to>
```

The first line names the period and the iterations whose days overlap it. The members are the work items in those iterations at the end of the period's last day, and the days table runs over the period's days.

### Correct The Work Items

Read the work items the data checks name, and correct them on the server where the team agrees. A line `Finished with no points, counted as 0` names a finished work item with no story points. A line `Finished defects with no severity, counted apart` names a finished Bug with no severity. A line `Finished with no move into a started state, timed from the first revision` names a work item that went to a finished state with no step through a started one. After a correction, run the loads again, as Update The Warehouse gives, then the metrics. A line `Added to the scope after the first day` names the work items that joined the iteration on a later day, which is what the team reads in the burndown, and needs no correction. A line `Past the 85th percentile of cycle time` names the work items that took longest, which the team lead reads for waits, and needs no correction either.

## Check

The folder `output/reports` in the workspace folder has a file for each table of the run. Their names start with `status-metrics-`, `status-metrics-days-`, and `status-metrics-items-`, then the time of the run. Open one in a spreadsheet or a reporting tool. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when no data check names a finished work item. It exits 1 when one names a work item with no points, a defect with no severity, or a work item with no start, so a scheduled job can report it. A work item added to the scope leaves the exit as it is. It exits 2 when it cannot count, with the message in the Failures table. An area path that matches no work item gives `Members: 0` on the second line and exits 0, so check that line when a scheduled job runs the command.

Run the command again on the same warehouse and the figures are the same. The warehouse keeps each revision of a work item, so a later change to a work item leaves the figures of an iteration that ended before it as they were.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server` | The settings file has no `warehouse` section | Add it, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts, as Update The Warehouse gives |
| `Give --iteration or --period, one of them` | Neither option was given, or both | Give one |
| `Iteration <iteration-path> is not in the warehouse's dim_iteration` | The path is misspelled, or the export the facts load read had no `iteration` file | Copy the path from a work item's Iteration field on the server. Where it is right, export with the `iteration` type, and load the facts again |
| `Iteration <iteration-path> has no start or finish day; set its days on the server, then load the work items, export them, and load the warehouse again` | The iteration has no days on the server | Have a project administrator set its days, then run Update The Warehouse again |
| `--period has to be two days, YYYY-MM-DD:YYYY-MM-DD`, or `--period has to start on or before the day it ends` | The period is written another way, or its days are the wrong way round | Write the first day, a colon, and the last day |
| `No iteration with days overlaps <from> to <to>` | No iteration in the warehouse has days that fall in the period | Check the days, or set the iterations' days on the server and run Update The Warehouse again |
| `The warehouse's last facts load, <time>, is before <from>`, where `<from>` is the first day of the iteration or the period | The iteration, or a period that overlaps an iteration with days, starts after the last facts load | Load the facts again on or after the first day |
| `Members: 0` on the second line | No work item is in the iteration and the area at the end of its last day | Check the area path's spelling against a work item's Area field |
