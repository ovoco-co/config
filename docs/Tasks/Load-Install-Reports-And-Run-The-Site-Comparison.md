# Load Install Reports And Run The Site Comparison

Load the installs the field service representatives reported, then list the site systems that differ from what they should run. The configuration management lead does this when the monthly install reports arrive. [Install](../Overviews/Install.md) describes the module, and [Install Files](../Reference/Install-Files.md) shows the table's layout.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. These commands need no token.
- The sheet of what the sites should run, loaded. [Record What A Site Should Run](Record-What-A-Site-Should-Run.md) covers it.
- The install table from the field service representatives' reports, saved as a CSV file. [Install Files](../Reference/Install-Files.md) gives its column names under Install Table, and says what goes in each. The `Case` column, for the service case or work order of an install, can be left out.

## Steps

### Try The Load

Load the table as a dry run. `<table-file>` is the path of the CSV file.

PowerShell:

```powershell
cm install report <table-file> --dry-run
```

Bash:

```bash
cm install report <table-file> --dry-run
```

The kit prints a report with the line `Dry run: nothing written`. The `Read` line counts the rows of the table. The `New` line counts the installs the store lacks, and the `Already loaded` line counts the ones it has. The `Corrected` line names an install the store has whose other cells differ in this table, and the load replaces those cells. The `Skipped` line reads `none`, or names a row by its line number with the reason.

### Correct The Skipped Rows

Correct a skipped row in the table, or ask the person who reported it, and run the dry run again. A real load of a table with a skipped row writes the other rows and exits 1.

### Load The Table

Load the table.

PowerShell:

```powershell
cm install report <table-file>
```

Bash:

```bash
cm install report <table-file>
```

The kit prints the report again, without the dry run line.

### Run The Comparison

Run the comparison.

PowerShell:

```powershell
cm install compare
```

Bash:

```bash
cm install compare
```

The first line reads `As of`, then the earlier of the times the sheet and the table were last loaded. The table under it has one row for a site system that differs, with the reason in the `Difference` column. The last line gives the path of the CSV file the kit wrote.

### List The Installs At A Site

To see the installs behind a row, list the installs at its site. `<site>` is the site's name.

PowerShell:

```powershell
cm install list --site <site>
```

Bash:

```bash
cm install list --site <site>
```

The kit prints that site's installs, newest first.

## Check

`cm install compare` exits 0 and prints `(no rows)` when the latest install of each site system matches what it should run. It exits 1 when it lists a row. The table shows what each difference means.

| Difference | Meaning | Next action |
| --- | --- | --- |
| `not installed` | The sheet has the site system, and no install is reported for it | Ask the field service lead when the install is planned |
| `release differs` | The latest install is of another release than the sheet names | Confirm which is right with the field service lead. Where the sheet is wrong, have it corrected at its source, as [Record What A Site Should Run](Record-What-A-Site-Should-Run.md) gives, and load it again. Where the install is wrong, plan the install |
| `updates differ` | The release matches, and the set of updates is another one | The same |
| `not expected` | An install is reported for a site system the sheet lacks | Have the site system added to the sheet at its source, or have the report corrected |

To list the matching site systems as well, add `--all` to the command.

PowerShell:

```powershell
cm install compare --all
```

Bash:

```bash
cm install compare --all
```

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No file: <table-file>` | The path is wrong | Correct the path in the command |
| `<table-file> has no Media column`, or another column | The first row of the table lacks that column name | Add the column name |
| `Skipped: line 3 (date 10/01/2026 is not year-month-day)` | The date is written another way | Write the date as year, month, and day with hyphens, as in `2026-10-01` |
| `No expected load has run; run cm install expect <file>` | The sheet has not been loaded | Load the sheet |
| `No installs load has run; run cm install report <file>` | No table has been loaded | Load a table |
