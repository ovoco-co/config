# Record What A Site Should Run

Load the sheet that says which release and updates each site system should run. The configuration management lead does this when a release or an update is assigned to a site, and when a site system is added or retired. [Install](../Overviews/Install.md) describes the module, and [Install Files](../Reference/Install-Files.md) shows the sheet's layout.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. [Set Up The Settings File](Set-Up-The-Settings-File.md) covers them. These commands need no token.
- The expected sheet, `install-expected.csv`. Where the team runs CMDB-kit, its `cmdb exchange write` writes the sheet from the configuration items into the folder you give it, as CMDB-kit's manual gives on Write The Exchange. The sheet lists a site system once the CMDB records, at the system's location, a capability configuration of the release that is shipped or installed. So a release the customer assigns to a site reaches the sheet only after that record is made. Where the sheet lacks a site system, ask the person who keeps the CMDB to record it. CMDB-kit's manual gives the sources of the sheet on Exchange Files. Where the team runs no CMDB-kit, you make the sheet in a spreadsheet program.

## Steps

### Take The Sheet

Take the sheet from the folder the exchange wrote it in. Where the team runs no CMDB-kit, make the sheet in a spreadsheet, with these column names in its first row and one row for a site system. Put a semicolon between the updates of a system.

```text
Site,System,Release,Updates
North,Planner 1,Release-1.0.0-FR-B2,Update-A;Update-B
```

The exchange writes the site systems of every product into one sheet. Where the team keeps a workspace folder for each project, delete the other projects' rows from this folder's copy, since a load removes from the store each site system its sheet lacks. Add no row by hand. The exchange writes the sheet again at each write, so a row you added is missing from the next sheet it writes, and leaves the store when you load that sheet. Have the site system's configuration recorded in the CMDB instead, and write the exchange again.

### Save The Sheet As CSV

`<sheet-file>` in the commands below is the path of the sheet. For a sheet made in a spreadsheet, save it as a CSV file first.

### Try The Load

Load the sheet as a dry run, which reads the file and leaves the store unchanged.

PowerShell:

```powershell
cm install expect <sheet-file> --dry-run
```

Bash:

```bash
cm install expect <sheet-file> --dry-run
```

The kit prints a report with the line `Dry run: nothing written`. The `Read` line counts the rows. The `Added`, `Changed`, and `Removed` lines name the site systems that differ from the last sheet you loaded. The `Skipped` line reads `none`, or names a row by its line number with the reason. For a sheet with a skipped row, the dry run prints `A real run would write nothing: correct the skipped rows first` and leaves out the `Added`, `Changed`, `Removed`, and `Unchanged` lines.

### Correct The Skipped Rows

Where the `Skipped` line names a row, correct the row in the sheet, save it, and run the dry run again until the line reads `none`. A real load of a sheet with a skipped row leaves the store as it was. It prints `Nothing written: correct the skipped rows and load the sheet again` and names the row.

### Load The Sheet

Load the sheet.

PowerShell:

```powershell
cm install expect <sheet-file>
```

Bash:

```bash
cm install expect <sheet-file>
```

The kit prints the report again, without the dry run line.

## Check

Load the same sheet once more. The `Added`, `Changed`, and `Removed` lines read `none`, and the `Unchanged` line gives the count of site systems.

The sheet is the whole record of what the sites should run. A site system you leave off the sheet is removed from the store by the next load, and the report names it on its `Removed` line. Keep a sheet made in a spreadsheet where you keep your controlled files.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No file: <sheet-file>` | The path is wrong | Correct the path in the command |
| `<sheet-file> has no Release column`, or another column | The first row of the sheet lacks that column name | Add the column name, as Take The Sheet shows |
| `Skipped: line 4 (no Release)`, or another line and column | That row has an empty cell in that column | Fill in the cell |
| `Skipped: line 5 (North / Planner 1 is on line 2 already)` | A second row names the same site system | Delete one of the rows |
| `No record store` | The store is missing from the workspace folder | Run `cm record create` |
