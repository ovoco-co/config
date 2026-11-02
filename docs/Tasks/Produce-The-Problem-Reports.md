# Produce The Problem Reports

Print the problem status and the Pareto of causes from the warehouse, and get them as files. A problem is a Bug, or another work item of a type the settings file's `defect_types` line names, or a Feature of category DR. The configuration management lead or an analyst does this each month for the metrics report, and once a program increment for the Pareto. The lead gives the files to Software Quality Assurance, the team lead, and the customer. [Work Metrics](../Reference/Work-Metrics.md) says what each report counts and how to read it, under Problem Status and Pareto Of Causes, and [Reports](../Reference/Reports.md) explains the lines and columns under Problem Status Report and Pareto Of Causes Report.

## Prerequisites

- The warehouse's tables built, and the terminal and the token set up for the loads and the warehouse, as [Produce The Work Metrics](Produce-The-Work-Metrics.md) gives under Prerequisites.
- The Bug's and the Feature's fields for a problem's Cause, Board Priority, and Found In Release. The kit reads them from `Custom.Cause`, `Custom.BoardPriority`, and `Custom.FoundInRelease`. Where your process names them another way, add the `cause_field`, `board_priority_field`, and `found_in_release_field` lines to the settings file's `work_tracking` section with their reference names, as [Settings File](../Reference/Settings-File.md) gives. `cm record fields Bug` lists the Bug's fields with their reference names.
- For a Feature of category DR, the settings file's `intake.categories` section, as [Produce The Increment Commitment](Produce-The-Increment-Commitment.md) gives under Prerequisites.

## Steps

### Check The Warehouse Tables

Check that the warehouse has the columns and the table the problem reports read, as the commands that check the warehouse's columns on [Produce The Increment Commitment](Produce-The-Increment-Commitment.md) give. A warehouse built before the kit kept a problem's values lacks them.

### Load The Records

Load the work items, the code, and the tags, in that order, as [Load The Work Items](Load-The-Work-Items.md) and [Load And Audit A Release](Load-And-Audit-A-Release.md) give. The problem reports need no files load, which that page runs between the code and the tags. The tag load works out each problem's fixed in release from the tags and the pull requests the code load read, so it comes last. Its report gives no count of those releases. `cm record status` gives it, on its `work_item_release` row. The first time you produce the problem reports, give `--reload` to `cm record load work-items`, in its dry run and in its load, as [Load The Work Items](Load-The-Work-Items.md) gives under Fill The Values Of An Earlier Store, so the load reads the problem fields of each work item. Later loads need no `--reload`. Where you cannot tell whether the folder's load has read them, give `--reload`: it reads each work item's revisions, so it takes longer, and fills only the values that differ.

### Load The Facts

Export the records with the types [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) names, and load the facts, first as a dry run and then for real, as [Load The Warehouse](Load-The-Warehouse.md) gives.

### Print The Problem Status

Print the problem status.

PowerShell:

```powershell
cm status problems
```

Bash:

```bash
cm status problems
```

The first line reads `Problem status`, then the area, and it ends with the time of the warehouse's last facts load. The second line gives the count of problems. A table of figures follows, each with the rule it was counted by, then a table with one row for each problem, open ones first. Lines after it name the Duplicates the report leaves out and the problems a data check found. The last lines read `File:`, then the path of each CSV file the kit wrote.

### Print The Pareto Of Causes

Print the Pareto of causes. Without `--release`, it counts every problem. With it, in place of `<release>`, type the release as a problem's Found In Release field names it, and it counts the problems found in that release.

PowerShell:

```powershell
cm status pareto --release <release>
```

Bash:

```bash
cm status pareto --release <release>
```

The first line reads `Pareto of causes`, then the release, the area, and the time of the facts load. The second line reads `Problems with a Cause:`, then the count of problems counted with a Cause and the count with none. A table follows with one row for each Cause, largest first. A line names the problems with no Cause, and the last line gives the path of the CSV file.

### Print A Team Report

Print either report for one team. In place of `<area-path>`, type the team's area path in single quotes, after `cm status problems` or after the Pareto's command.

PowerShell:

```powershell
cm status problems --area '<area-path>'
```

Bash:

```bash
cm status problems --area '<area-path>'
```

### Correct The Flagged Problems

Read the problems the data checks name, and correct them on the server where the team agrees. A line `No Board Priority` or `No found in release` names a problem whose field is empty, and a line `No Cause, counted apart` names one with no Cause. Open the problem on the server, set its Board Priority, Found In Release, or Cause field, as the form names them, and select Save. The board sets the priority, and the Cause comes from the team's analysis of the problem's root cause, so set each where the board or the analysis has decided it. After a correction, run the loads again, as Load The Records gives, with no `--reload`, then the reports. A line `Duplicates, left out` names each problem marked a Duplicate of another work item, with that work item's id, and needs no correction where the mark is right.

## Check

The folder `output/reports` in the workspace folder has a file for each table of the runs. Their names start with `status-problems-figures-`, `status-problems-`, and `status-pareto-`, then the time of the run. Each file's last column, `As of`, gives the time of the warehouse's facts load the figures read.

`cm status problems` exits 0 when each problem has a Board Priority and a found in release, and 1 when one lacks either. `cm status pareto` exits 0 when each problem it counts has a Cause, and 1 when one has none. Either exits 2 when it cannot read the warehouse, with the message in the Failures table.

A problem's `Fixed in` column names the earliest release whose tag reaches a commit that a completed pull request linked to the problem, or to one of its children, brought. A problem no release delivers yet has it empty. An open problem with a `Fixed in` release has a fix in that release and is not closed on the server. Have the team verify the fix in that release, and close the problem where the fix works, or reopen the work where it does not.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server` | The settings file has no `warehouse` section | Add it, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts, as Load The Facts gives |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check`, from the facts load | The warehouse lacks the columns or the table the problem reports read | Check and build the tables, as Check The Warehouse Tables gives |
| `fact_work_item_release: left as it was, since the export has no work_item_release records`, from the facts load | The export left out the `work_item_release` type | Export again with the types [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) names, then load the facts |
| Every problem has an empty `Fixed in` column | The tag load has not run since the code load, or the export left out `work_item_release` | Run the tag load after the code load, then export and load the facts again |
| Every problem reads `No Board Priority` | The load has not read the field, or the field's reference name differs | Check the name with `cm record fields Bug`, then load with `--reload`, as Load The Records gives |
| `Duplicates of work items absent from the store`, from the work item load | A problem is marked a Duplicate of a work item outside the project, or one the load did not read | Check the link on the server. The problem is still left out of the reports |
