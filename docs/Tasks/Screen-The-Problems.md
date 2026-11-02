# Screen The Problems

Screen the open problems the way the project plan requires, from the warehouse, and get the screenings as files. One screening names each non-conformance: a problem of Board Priority 1 in a release a site system runs. The other names each problem whose Cause recurs often enough to need a corrective action. Software Quality Assurance or the configuration management lead does this each month, and takes the problems that screen `yes` to the board. [Work Metrics](../Reference/Work-Metrics.md) gives the rules under Problem Screening, and [Reports](../Reference/Reports.md) explains the lines and columns under Problem Screening Report.

## Prerequisites

- The problem reports' loads, as [Produce The Problem Reports](Produce-The-Problem-Reports.md) gives, so the warehouse has the problems with their Board Priority, found in release, fixed in release, and Cause.
- The releases in the CM database, each Version with what it is a version of and its version number, and the site systems, which the dimension load brings to the warehouse. [Load The Warehouse](Load-The-Warehouse.md) gives the dimension load. The person who keeps the CMDB keeps the Versions in CMDB-kit and can list their names. A problem's Found In Release field names a Version by its name, and each release tag is named as its Version is, such as `<release>`, so the screening can place a problem's found in and fixed in releases.
- The installs at the site systems in the store, as [Load Install Reports And Run The Site Comparison](Load-Install-Reports-And-Run-The-Site-Comparison.md) gives, so the warehouse knows which release each site system runs.

## Steps

### Load The Records

Load the work items, the code, and the tags, as Load The Records on [Produce The Problem Reports](Produce-The-Problem-Reports.md) gives. Then export the records, as the command that writes them on [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) gives. The export writes the installs too.

### Fill The Warehouse

Load the dimensions, then the facts, as [Load The Warehouse](Load-The-Warehouse.md) gives in its steps. The dimension load brings the CM database's releases and site systems to the warehouse as they stand, and the facts load then matches each install to its release and its site system.

### Screen The Open Problems

Screen the open problems. In place of `<day>`, type the first day of the period whose problems count toward a shared Cause, such as the first day of the program increment. Without `--since`, every problem counts.

PowerShell:

```powershell
cm status screening --since <day>
```

Bash:

```bash
cm status screening --since <day>
```

The first line reads `Problem screening`, then the day, the area, and the time of the warehouse's last facts load. The second line gives the count of open problems screened. A table of figures follows, each with the rule it was counted by, then a table with one row for each open problem. Each row has the non-conformance screening and the corrective action screening, each `yes`, `no`, or `undetermined`, with its reason. The last lines read `File:`, then the path of each CSV file the kit wrote.

### Screen A Team

Screen one team's open problems. In place of `<area-path>`, type the team's area path in single quotes.

PowerShell:

```powershell
cm status screening --since <day> --area '<area-path>'
```

Bash:

```bash
cm status screening --since <day> --area '<area-path>'
```

The report is the one Screen The Open Problems prints, with `area` and the area path in place of `all areas`, and its own two CSV files.

### Read The Screenings

Read the screenings. A non-conformance reads `yes` where the problem has Board Priority 1 and a site system runs a release of the problem's product line from its found in release up to, and not including, its fixed in release. The reason names the release and the site system. A corrective action reads `yes` where at least two other problems found since the day share the problem's Cause, and the reason gives the count. Take each `yes` to the board.

### Supply The Missing Inputs

Supply the inputs an `undetermined` screening names, and screen again. A reason names every input the screening lacks, divided by semicolons, so one round of corrections settles it. `No Board Priority`, `No found in release`, and `No Cause` name a field to set on the problem, as Correct The Flagged Problems on [Produce The Problem Reports](Produce-The-Problem-Reports.md) gives. `Its found in release, <release>, names no Version` means the CM database has no Version of that name. Correct the problem's Found In Release field to the Version's name, or have the Version added to the CMDB. `Its fixed in release, <tag>, names no Version` means the release tag that delivers the fix is not a Version's name. Have the Version added under the tag's name, since the screening cannot tell whether the fix has shipped. `No install in the warehouse` means the store has no install record, so load the install reports. After a correction, run the loads again, then the screening.

## Check

The folder `output/reports` in the workspace folder has a file for each table of the run. Their names start with `status-screening-figures-` and `status-screening-`, then the time of the run. Each file's last column, `As of`, gives the time of the warehouse's facts load the screenings read.

The command exits 0 when every screening reads `no`, and 1 when one reads `yes` or `undetermined`, so a scheduled job can report it. It exits 2 when it cannot read the warehouse or `--since` is not a day, with the message in the Failures table.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server` | The settings file has no `warehouse` section | Add it, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts, as Fill The Warehouse gives |
| `--since has to be a day, YYYY-MM-DD` | The day is written another way | Write the year, the month, and the day, divided by hyphens |
| The figure `Site systems with an install` reads 0, and each screening at Board Priority 1 names `No install in the warehouse` | The store has no install record, or the export left out the `install` type | Load the install reports, then export with the types [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) names, and load the facts |
| A problem reads `In no release a site system runs` though a site system runs its release | The install report names the release another way than the Version, or the problem's fixed in release names a Version at or before the one installed | Check the release's name in the install record against the Version's name, and the problem's fixed in release |
