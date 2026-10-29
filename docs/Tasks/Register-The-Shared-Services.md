# Register The Shared Services

Load the sheet of the shared services the team runs, and see which are near the end of their support. The configuration management lead does this when a service is added, moved, or upgraded, and before the monthly status report. [Service](../Overviews/Service.md) describes the module, and [Service Files](../Reference/Service-Files.md) shows the sheet's layout.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. [Set Up The Settings File](Set-Up-The-Settings-File.md) covers them. These commands need no token.
- The services sheet, `services.csv`. Where the team runs CMDB-kit, its `cmdb exchange write` writes the sheet from the configuration items into the folder you give it, as CMDB-kit's manual gives on Write The Exchange. The write leaves out a service with no owner in the CMDB, and names it. Where the team runs no CMDB-kit, you make the sheet in a spreadsheet program.
- The facts of each service. You need its owner, its host, and its version. You also need the day its support ends and the names of the services it depends on.

## Steps

1. Take the sheet from the folder the exchange wrote it in. Add no row to it by hand. The exchange writes the sheet again at each write, so a row you added is missing from the next sheet it writes, and leaves the store when you load that sheet. Record a missing service in the CMDB instead, with its owner, and write the exchange again.

   Where the team runs no CMDB-kit, or the exchange wrote no sheet because no service in the CMDB has an owner, make the sheet in a spreadsheet, with these column names in its first row and one row for a service. In the second case, also give the rows to the person who keeps the CMDB, so the exchange writes the sheet at its next write.

   ```text
   Service,Owner,Host,Version,Support End,Depends On,Criticality
   Work Tracking,K. Osei,server-1,2022.1,2027-01-10,Database,High
   Database,K. Osei,server-4,2019,2026-12-01,,High
   Build Agents,L. Park,server-2,4.2,,Work Tracking,High
   ```

   Write a date as year, month, and day with hyphens, and leave `Support End` empty for a service with no end of support. In `Depends On`, name the services this one needs, with a semicolon between them, spelled as their own rows spell them.

2. Load the sheet as a dry run. `<services-file>` is the path of the sheet. For a sheet made in a spreadsheet, save it as a CSV file first.

   PowerShell:

   ```powershell
   cm service register <services-file> --dry-run
   ```

   Bash:

   ```bash
   cm service register <services-file> --dry-run
   ```

   The kit prints a report with the line `Dry run: nothing written`. The `Added`, `Changed`, and `Removed` lines name the services that differ from the last sheet you loaded. The `Skipped` line and the `Unknown dependencies` line read `none`.

3. Load the sheet.

   PowerShell:

   ```powershell
   cm service register <services-file>
   ```

   Bash:

   ```bash
   cm service register <services-file>
   ```

   The kit prints the report again, without the dry run line.

4. List the services whose support has ended or ends soon.

   PowerShell:

   ```powershell
   cm service support
   ```

   Bash:

   ```bash
   cm service support
   ```

   The first line gives the time of the load. The table has one row for a service whose support has ended, or ends within 90 days of that load, with the days left. To look further ahead, add `--days` with a number. Use the number of days the team needs to plan and finish an upgrade, counted from the notice that a service's support ends, so the report names a service while there is still time to upgrade it.

   PowerShell:

   ```powershell
   cm service support --days 365
   ```

   Bash:

   ```bash
   cm service support --days 365
   ```

## Check

List the register.

PowerShell:

```powershell
cm service list
```

Bash:

```bash
cm service list
```

The kit prints one row for a service, in order of name.

`cm service support` exits 0 and prints `(no rows)` when no service is near the end of its support. It exits 1 when it lists a service. A row reads `ended` or `ends soon` in its `Support` column.

The sheet is the whole register. A service you leave off the sheet is removed from the store by the next load, and the report names it on its `Removed` line. A sheet with a skipped row, or with no rows, is not loaded. The kit prints `Nothing written` and leaves the store as it was. A sheet whose one fault is an unknown dependency is loaded, and the load exits 1.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `<services-file> has no Owner column`, or another column | The first row of the sheet lacks that column name | Add the column name |
| `Skipped: line 4 (date next year is not year-month-day)` | A support end is written another way | Write it as `2027-01-10`, or leave it empty |
| `Skipped: line 6 (Database is on line 3 already)` | A later row names a service again, and the kit skips the later row, whether or not the first row was skipped for another fault | Delete one of the rows |
| `Unknown dependencies: Wiki needs Mail` | A row depends on a service with no row of its own | Add a row for that service, or correct the spelling |
| `No services load has run; run cm service register <file>` | The sheet has not been loaded | Load the sheet |
