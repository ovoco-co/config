# Load The PI Objectives And Read The Predictability

Load the release train's PI objectives into the store, and read each team's predictability, the business value it achieved over the value it planned, from the warehouse. The configuration management lead loads the sheet after each increment's planning, with the planned values, and again at the increment's end, with the values the business owners gave each objective. The release train engineer and each team lead read the predictability at the end, and the lead gives the file to the product owner and the customer. [Work Metrics](../Reference/Work-Metrics.md) gives the rule under PI Predictability, and [Reports](../Reference/Reports.md) explains the lines and columns under PI Predictability Report.

## Prerequisites

- The release train's objectives sheet for the increment, a CSV file whose layout [Status Files](../Reference/Status-Files.md) gives under Objectives Sheet. `<sheet>` on this page is its path.
- The warehouse's tables built, and the terminal set up for the warehouse, as [Produce The Work Metrics](Produce-The-Work-Metrics.md) gives under Prerequisites.
- The increment in the settings file's `work_tracking.increments` section with its iteration path, and its iteration's days set on the server, as [Produce The Increment Commitment](Produce-The-Increment-Commitment.md) gives. The predictability names the objectives with no achieved value once that iteration's last day has passed.

## Steps

### Try The Load

Check the sheet as a dry run. The kit reads each row, and the store is left as it was.

PowerShell:

```powershell
cm record load objectives <sheet> --dry-run
```

Bash:

```bash
cm record load objectives <sheet> --dry-run
```

The report reads `Load objectives from`, then the sheet and the time, then `Dry run: nothing written`, and a line `Read:` with each increment and its count of objectives. A line `Skipped line`, then a line number and a fault, names a row the load would not keep. Correct each such row in the sheet, save it as CSV again, and run the dry run again until it names none.

### Load The Sheet

Load the sheet.

PowerShell:

```powershell
cm record load objectives <sheet>
```

Bash:

```bash
cm record load objectives <sheet>
```

The report is the dry run's, without its `Dry run` line. The store keeps this load beside the earlier ones, so the load at planning stays when the load at the end is added.

### Check The Warehouse Tables

Check the warehouse's tables, as [Produce The Increment Commitment](Produce-The-Increment-Commitment.md) gives under Check The Warehouse Tables. A warehouse built before the kit kept the objectives lacks their table.

### Update The Warehouse

Export the records with the `pi_objective` type among the types [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) names, and load the facts, as [Load The Warehouse](Load-The-Warehouse.md) gives under Try The Fact Load and Load The Facts.

### Read The Predictability

Read the predictability. In place of `<increment>`, type the increment's name as the sheet gives it.

PowerShell:

```powershell
cm status predictability --pi <increment>
```

Bash:

```bash
cm status predictability --pi <increment>
```

The first line reads `PI predictability for`, then the increment and the area, with the time of the objectives load it read and the time of the warehouse's facts load. The second line gives the rule. A table follows with one row for each team and a last row for the program. After the increment's last day, a line `Not assessed:` names each objective with no achieved value. The last line reads `File:`, then the path of the CSV file the kit wrote.

### Read The Team Predictability

Read one team's predictability. In place of `<area-path>`, type the team's area path in single quotes.

PowerShell:

```powershell
cm status predictability --pi <increment> --area '<area-path>'
```

Bash:

```bash
cm status predictability --pi <increment> --area '<area-path>'
```

The table has the team's row, the rows of the teams under it, and the program's row for those teams together.

## Check

The folder `output/reports` in the workspace folder has a file whose name starts with `status-predictability-`, then the time of the run. Its last column, `As of`, gives the time of the warehouse's facts load.

`cm record load objectives` exits 0 when it reads every row, and 1 when it skips a row, which leaves the store unchanged. `cm status predictability` exits 0, or 1 when the increment's last day has passed and an objective has no achieved value. Load the sheet again with the values, then export and load the facts again. Either command exits 2 when it cannot run, with the message in the Failures table.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `<sheet> has no <column> column` | The sheet's first row lacks a column the load needs | Add the column, as [Status Files](../Reference/Status-Files.md) gives |
| `No file: <sheet>` | The path is misspelled | Give the sheet's path |
| `Give the objectives sheet: cm record load objectives <sheet>` | No sheet was given | Give the sheet's path after `objectives` |
| `The warehouse has no objectives of <increment>; load the sheet with cm record load objectives, export the records, and load the facts` | The objectives are not in the warehouse, or the name differs from the sheet's | Load and export as the steps give, and type the increment as the sheet gives it |
| `fact_pi_objective: left as it was, since the export has no pi_objective records`, from the facts load | The export left out the `pi_objective` type | Export again with it, then load the facts |
| No line names an objective with no achieved value though the increment has ended | The settings file names no iteration for the increment, or its iteration has no last day | Add the increment's line to the `work_tracking.increments` section, or set the iteration's days on the server, then load the work items and the warehouse again |
