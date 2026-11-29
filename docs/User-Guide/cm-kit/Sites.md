# Sites

Install records what each site system should run and what the install reports say it runs, and compares the two. The configuration management lead runs it when a release is assigned to a site and when the install reports come in. A site system is one system at one site. Install reads the files you give it, and works from them alone.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Site Records

### Behavior

Install compares what each site system should run with what its latest install report says it runs.

- You keep a sheet with one row for a site system. The row names the site and the system, the release the system should run, and its updates. The expect command loads the sheet and makes the store equal to it. Its report names the site systems that were added, changed, and removed since the last load. To correct what a site system should run, have the sheet corrected at its source, and load it again. See Expected Installs.

#### Report Command

The field service representatives report an install in a table. A row names the site system and gives the day of the install. It gives the release and the updates installed, with the media used and the person who installed it. The report command loads the table and writes an install once, so you can load a table that repeats rows you loaded before.

The kit knows an install by its site, system, date, and release. To correct another cell of an install, such as its updates, fix its row in the table and load the table again. The report names the install on its `Corrected` line.

- The list command lists the installs, newest first.
- The compare command takes the latest install of a site system and compares its release and updates with what the system should run. It lists the site systems that differ and exits 1 when one does. It also writes the comparison as a CSV file.

### Commands

| Command | Result |
| --- | --- |
| `cm install expect <sheet-file>` | Loads the sheet of what the site systems should run |
| `cm install report <table-file>` | Loads a table of install reports |
| `cm install list` | Lists the installs, newest first |
| `cm install compare` | Lists the site systems whose latest install differs from what they should run |

The steps are under Expected Installs and Site Comparison. [Install Files](../../Reference/Install-Files.md) shows the layout of the sheet and the table.

### Records

Install owns the site expected record and the install record. It also owns the report files under `output/reports` whose names start with `install-compare-`. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who reports an install and who takes the comparison.

## Expected Installs

Load the sheet that says which release and updates each site system should run. The configuration management lead does this when a release or an update is assigned to a site, and when a site system is added or retired. Site Records describes the module, and [Install Files](../../Reference/Install-Files.md) shows the sheet's layout.

This section needs the following.

- The expected sheet, `install-expected.csv`. Where the team runs the CMDB module, its `cm cmdb exchange write` writes the sheet from the configuration items into the folder you give it. See the CMDB module's pages, User Guide, Exchange, Exchange Write. The sheet lists a site system once the CMDB records, at the system's location, a capability configuration of the release that is shipped or installed. So a release the customer assigns to a site reaches the sheet only after that record is made. Where the sheet lacks a site system, ask the person who keeps the CMDB to record it. For the sources of the sheet, see the CMDB module's pages, Reference, File Layouts, Exchange Files. A team that keeps its configuration items outside the CMDB module makes the sheet in a spreadsheet program.

### Sheet

Take the sheet from the folder the exchange wrote it in. A team outside the CMDB module makes the sheet in a spreadsheet, with these column names in its first row and one row for a site system. Put a semicolon between the updates of a system.

```text
Site,System,Release,Updates
North,Planner 1,Release-1.0.0-FR-B2,Update-A;Update-B
```

The exchange writes the site systems of every product into one sheet. Where the team keeps a workspace folder for each project, delete the other projects' rows from this folder's copy, since a load removes from the store each site system its sheet lacks. Bring each row in through the CMDB. The exchange writes the sheet again at each write, so a row added by hand is missing from the next sheet it writes, and leaves the store when you load that sheet. Have the site system's configuration recorded in the CMDB, and write the exchange again.

`<sheet-file>` in the commands below is the path of the sheet. For a sheet made in a spreadsheet, save it as a CSV file first.

### Dry Run

Load the sheet as a dry run, which reads the file and leaves the store unchanged.

PowerShell:

```powershell
cm install expect <sheet-file> --dry-run
```

Git Bash:

```bash
cm install expect <sheet-file> --dry-run
```

The kit shows a report with the line `Dry run: nothing written`. The `Read` line counts the rows. The `Added`, `Changed`, and `Removed` lines name the site systems that differ from the last sheet you loaded. The `Skipped` line reads `none`, or names a row by its line number with the reason. For a sheet with a skipped row, the dry run shows `A real run would write nothing: correct the skipped rows first` and leaves out the `Added`, `Changed`, `Removed`, and `Unchanged` lines.

### Skipped Rows

Correct each row the `Skipped` line names in the sheet, save it, and run the dry run again until the line reads `none`. A real load of a sheet with a skipped row leaves the store as it was. It shows `Nothing written: correct the skipped rows and load the sheet again` and names the row.

### Load

Load the sheet.

PowerShell:

```powershell
cm install expect <sheet-file>
```

Git Bash:

```bash
cm install expect <sheet-file>
```

The kit shows the report again, with the `Dry run: nothing written` line left out.

Load the same sheet once more. The `Added`, `Changed`, and `Removed` lines read `none`, and the `Unchanged` line gives the count of site systems.

The sheet is the whole record of what the sites should run. A site system you leave off the sheet is removed from the store by the next load, and the report names it on its `Removed` line. Keep a sheet made in a spreadsheet where you keep your controlled files.

## Site Comparison

Load the installs the field service representatives reported, then list the site systems that differ from what they should run. The configuration management lead does this when the monthly install reports arrive. Site Records describes the module, and [Install Files](../../Reference/Install-Files.md) shows the table's layout.

This section needs the following.

- The sheet of what the sites should run, loaded. Expected Installs covers it.
- The install table from the field service representatives' reports, saved as a CSV file. [Install Files](../../Reference/Install-Files.md) gives its column names under Install Table, and says what goes in each. The `Case` column, for the service case or work order of an install, can be left out.

### Dry Run

Load the table as a dry run. `<table-file>` is the path of the CSV file.

PowerShell:

```powershell
cm install report <table-file> --dry-run
```

Git Bash:

```bash
cm install report <table-file> --dry-run
```

The kit shows a report with the line `Dry run: nothing written`. The `Read` line counts the rows of the table. The `New` line counts the installs the store lacks, and the `Already loaded` line counts the ones it has. The `Corrected` line names an install the store has whose other cells differ in this table, and the load replaces those cells. The `Skipped` line reads `none`, or names a row by its line number with the reason.

### Skipped Rows

Correct a skipped row in the table, or ask the person who reported it, and run the dry run again. A real load of a table with a skipped row writes the other rows and exits 1.

### Load

Load the table.

PowerShell:

```powershell
cm install report <table-file>
```

Git Bash:

```bash
cm install report <table-file>
```

The kit shows the report again, with the `Dry run: nothing written` line left out.

### Comparison

Run the comparison.

PowerShell:

```powershell
cm install compare
```

Git Bash:

```bash
cm install compare
```

The first line reads `As of`, then the earlier of the times the sheet and the table were last loaded. The table under it has one row for a site system that differs, with the reason in the `Difference` column. The last line gives the path of the CSV file the kit wrote.

### Installs At One Site

To see the installs behind a row, list the installs at its site. `<site>` is the site's name.

PowerShell:

```powershell
cm install list --site <site>
```

Git Bash:

```bash
cm install list --site <site>
```

The kit shows that site's installs, newest first.

`cm install compare` exits 0 and shows `(no rows)` when the latest install of each site system matches what it should run. It exits 1 when it lists a row. The table shows what each difference means.

| Difference | Meaning | Next action |
| --- | --- | --- |
| `not installed` | The sheet has the site system, and the install table is still to report an install of it | Ask the field service lead when the install is planned |
| `release differs` | The latest install is of another release than the sheet names | Confirm which is right with the field service lead. Where the sheet is wrong, have it corrected at its source, and load it again. See Expected Installs. Where the install is wrong, plan the install |
| `updates differ` | The release matches, and the set of updates is another one | The same |
| `not expected` | An install is reported for a site system the sheet lacks | Have the site system added to the sheet at its source, or have the report corrected |

To list the matching site systems as well, add `--all` to the command.

PowerShell:

```powershell
cm install compare --all
```

Git Bash:

```bash
cm install compare --all
```

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No file: <sheet-file>` | The path is wrong | Correct the path in the command |
| `<sheet-file> has no Release column`, or another column | The first row of the sheet lacks that column name | Add the column name. See Expected Installs. |
| `Skipped: line 4 (no Release)`, or another line and column | That row leaves the cell in that column blank | Fill in the cell |
| `Skipped: line 5 (North / Planner 1 is on line 2 already)` | A second row names the same site system | Delete one of the rows |
| `Skipped: line 1 (the sheet has no rows)` | The sheet has its column names alone | Add the rows, or take the sheet from the exchange again |
| `The report file could not be written, so the load wrote nothing` | The kit could not save the load's report under `output/reports`, so it left the store as it was | Correct the folder's permissions, and load the sheet again |
| `No record store` | The store is missing from the workspace folder | Run `cm record create` |
| `No file: <table-file>` | The path is wrong | Correct the path in the command |
| `<table-file> has no Media column`, or another column | The first row of the table lacks that column name | Add the column name |
| `Skipped: line 3 (date 10/01/2026 is not year-month-day)` | The date is written another way | Write the date as year, month, and day with hyphens, as in `2026-10-01` |
| `No expected load has run; run cm install expect <file>` | The sheet has not been loaded | Load the sheet |
| `No installs load has run; run cm install report <file>` | The install table is still to be loaded | Load a table |
