# Produce The Increment Commitment

Print the Features a program increment committed to, with the story points planned, now, and done, from the warehouse, and get them as files. The configuration management lead or an analyst does this at the end of each increment, and during it when the product owner asks how the increment stands. The lead gives the files to the team lead, the product owner, and the customer. [Work Metrics](../Reference/Work-Metrics.md) says what the commitment counts and how to read it, under Increment Commitment, and [Reports](../Reference/Reports.md) explains the lines and columns under Increment Commitment Report.

## Prerequisites

- The warehouse's tables built, and the terminal and the token set up for the loads and the warehouse, as [Produce The Work Metrics](Produce-The-Work-Metrics.md) gives under Prerequisites.
- The increment's iteration on the server, with its first and last days set. A project administrator sets the days in the project's settings, under Boards, then Project configuration, then Iterations.
- The Feature field that names the increment a Feature is planned for, such as Planned Program Increment, and the Feature field with the change request's type, such as CR Type. `cm record fields Feature` lists the Feature's fields with their reference names, as [Convert A Change Request Export](Convert-A-Change-Request-Export.md) shows.
- The settings file's `intake` section with its `category_field` line, the `intake.fields` section that maps that export field to the Feature's field, and the `intake.categories` section that maps each change request type to `ER` or `DR`. [Settings File](../Reference/Settings-File.md) gives them. Give each change request type a Feature can have a line, since a Feature whose type has none is left out of the totals as `No category`. `cm record fields Feature` lists the field's types in its `Allowed values` column.

## Steps

### Name The Increment

Name the increment in your settings file. Open the file in a text editor, and add the `work_tracking.increments` section below the `work_tracking` section's lines, with a line for the increment and its iteration path. Write each backslash of the path twice. The kit reads a Feature's increment from the field `Custom.PlannedProgramIncrement`. Where your Feature's field has another reference name, add the `planned_increment_field` line to the `work_tracking` section with that name too. Save the file.

```toml
[work_tracking.increments]
"<increment>" = "<increment-iteration-path>"
```

The iteration path is the one a work item in the increment's iteration shows in its Iteration field: the project's name, then each level after a backslash, such as `<project>\PI 63`, which the settings line writes as `<project>\\PI 63`. The project's settings page under Boards, then Project configuration, then Iterations, shows an extra `Iteration` level after the project's name, which the line leaves out.

Add a line to the `work_tracking.increments` section for each later increment, once its iteration is on the server.

### Check The Warehouse Tables

Check that the warehouse has the columns the commitment reads. A warehouse built before the kit kept a work item's increment lacks them.

PowerShell:

```powershell
cm warehouse tables check
```

Bash:

```bash
cm warehouse tables check
```

Where it lists lines that start `lacks:` or `describes otherwise:`, build them as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives, with `cm warehouse tables apply`, and run the check again. It then reads `ready`. A `describes otherwise:` line is a description of a table or a column, which the apply sets.

### Update The Warehouse

Load the work items, export the records, and load the facts into the warehouse, as [Produce The Work Metrics](Produce-The-Work-Metrics.md) gives under Update The Warehouse. A load reads only the work items that changed since the last load, so the first time you produce the commitment, give `--reload` to `cm record load work-items`, in its dry run and in its load, as [Load The Work Items](Load-The-Work-Items.md) gives under Fill The Values Of An Earlier Store. The reload adds the new revisions and fills the increment and the change request type of the revisions the store has. Later loads need no `--reload`.

### Print The Commitment

Print the increment's commitment. In place of `<increment>`, type the increment's name as a Feature's increment field names it.

PowerShell:

```powershell
cm status commitment --pi <increment>
```

Bash:

```bash
cm status commitment --pi <increment>
```

The first line reads `Increment commitment for`, then the increment. It names the increment's iteration and days, and the area, and it ends with the time of the warehouse's last facts load. Where the increment runs past the day of that load, the days end on that day. The second line gives the count of committed Features. A table of figures follows, each with the rule it was counted by, then a table with one row for each Feature the report lists. Lines after it name the Features the increment did not commit and the data checks. The last lines read `File:`, then the path of each CSV file the kit wrote.

### Print The Team Commitment

Print the commitment of one team. In place of `<area-path>`, type the team's area path in single quotes. The report then lists only the Features whose area path is that path or one under it.

PowerShell:

```powershell
cm status commitment --pi <increment> --area '<area-path>'
```

Bash:

```bash
cm status commitment --pi <increment> --area '<area-path>'
```

### Correct The Features

Read the Features the data checks name, and correct them on the server where the team agrees. A line `States no increment, out of the totals` names a Feature in the increment's iteration whose increment field is empty. Open the Feature on the server, type the increment the planning agreed in its increment field, such as Planned Program Increment, and select Save. A line `No category, out of the totals` names a Feature whose change request type the `intake.categories` section does not map. Set its type in the Feature's change request type field, such as CR Type, and save it, or add the type to the section. After a correction, run the loads again, as Update The Warehouse gives, with no `--reload`, then the report. A line `Taken on after planning` names the Features in the iteration that name another increment, and a line `Increment changed after the first day` names committed Features whose field was changed after planning. Neither needs a correction, and the team lead reads both beside the figures. A committed Feature with no children counts 0 points planned, now, and done, so a row of zeros is a Feature whose work the team has not broken down yet.

## Check

The folder `output/reports` in the workspace folder has a file for each table of the run. Their names start with `status-commitment-figures-` and `status-commitment-`, then the time of the run. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when every Feature in the increment's iteration names an increment and has a category. It exits 1 when one names no increment, or has no category, so a scheduled job can report it. A Feature moved out, a Feature taken on after planning, and a changed increment field leave the exit as it is. It exits 2 when it cannot count, with the message in the Failures table.

Run the command again on the same warehouse and the figures are the same. The warehouse keeps each revision of a work item, so an increment that has ended reads the same after later changes to its Features.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server` | The settings file has no `warehouse` section | Add it, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts, as Update The Warehouse gives |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check`, from the facts load | The warehouse lacks the columns the commitment reads | Check and build the tables, as Check The Warehouse Tables gives |
| `Iteration <increment-iteration-path> of increment <increment> is not in the warehouse's dim_iteration` | The path in the `work_tracking.increments` section is misspelled, has the extra `Iteration` level the project's settings page shows, or the export the facts load read had no `iteration` file | Copy the path from a work item's Iteration field on the server. Where it is right, export with the `iteration` type, and load the facts again |
| `Iteration <increment-iteration-path> of increment <increment> has no start or finish day` | The increment's iteration has no days on the server | Have a project administrator set its days, then run Update The Warehouse again |
| `The warehouse's last facts load, <time>, is before`, then the increment's first day | The increment starts after the last facts load | Load the facts again on or after the increment's first day |
| The first line reads `no iteration` | The `work_tracking.increments` section has no line for the increment, or names it with another spelling | Add the line, as Name The Increment gives |
| Every Feature reads `states no increment` | The load has not read the increment field, or the field's reference name is misspelled | Check the name with `cm record fields Feature`, then load with `--reload`, as Update The Warehouse gives |
