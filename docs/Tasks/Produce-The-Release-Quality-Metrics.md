# Produce The Release Quality Metrics

Print a period's release quality metrics from the warehouse and get them as a file. Security findings are read beside the scan coverage, database findings beside the design coverage, and the sites at the expected release beside the delivery lead time of [Produce The Release And Delivery Metrics](Produce-The-Release-And-Delivery-Metrics.md). The release metrics have a row for each release type, and the sites a row for each site. The configuration management lead or an analyst does this each month, and at the end of each program increment. The lead gives the security figures to the chief engineer and the information system security officer, the database figures to the database administrator group, and the sites to the field service lead, and the file to the customer. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts and how to read it under Release Quality Metrics, and [Reports](../Reference/Reports.md) explains the lines and columns under Release Quality Metrics Report.

## Prerequisites

- The warehouse's tables built, and the terminal set up as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives, including the password, where the settings file's `authentication` is `sql`, as it is where the file has no `authentication` line. The command needs the right to read the warehouse's tables.
- The settings file's `release.types` section, as [Produce The Release And Delivery Metrics](Produce-The-Release-And-Delivery-Metrics.md) gives under Prerequisites, and the `release` section's `blocking_categories` and `blocking_levels` lines where the program sets them, as [Settings File](../Reference/Settings-File.md) gives under Release Section.
- At least one iteration of the project with days that overlap the period, as [Produce The Release And Delivery Metrics](Produce-The-Release-And-Delivery-Metrics.md) gives under Prerequisites.
- The rights and the token the loads need, which [Load And Audit A Release](Load-And-Audit-A-Release.md), [Load The Work Items](Load-The-Work-Items.md), [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md), and [Load The Warehouse](Load-The-Warehouse.md) give.

## Steps

1. Check the warehouse's tables, as the step of [Produce The Increment Commitment](Produce-The-Increment-Commitment.md) that checks them gives. A warehouse built by an earlier kit lacks `fact_release_scan`, `fact_design_finding`, `fact_design_reading`, and `fact_site_expected`, and the check lists them on lines that start `lacks:`. Build them with `cm warehouse tables apply`, as that step gives.

2. Load the records the metrics read, export them, and load the facts into the warehouse, so the metrics read them as they stand.

   - The tag load reads the releases. [Load And Audit A Release](Load-And-Audit-A-Release.md) gives it in its step that loads the tags.
   - The scans load reads each release's scan results. [Record Scan Results And The Promotion Decision](Record-Scan-Results-And-The-Promotion-Decision.md) gives it in its steps that load the sheet and a tool's SARIF file.
   - The design load and the design audit read each release's database design and its findings, where the team keeps a design database. [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) and [Audit The Database Design Of A Release](Audit-The-Database-Design-Of-A-Release.md) give them.
   - The expected sheet and the install load read what each site system should run and what it runs. [Record What A Site Should Run](Record-What-A-Site-Should-Run.md) and [Load Install Reports And Run The Site Comparison](Load-Install-Reports-And-Run-The-Site-Comparison.md) give them.
   - The work items load reads the iterations' days. [Load The Work Items](Load-The-Work-Items.md) gives it.
   - The export writes the records, with the types that [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) names.
   - The facts load reads the export. [Load The Warehouse](Load-The-Warehouse.md) gives it in its steps that see what the facts load would change and then load the facts.

   The metrics read only the facts, so the dimension load is not needed for them. A facts load line that names a site, a system, or a release the CMDB lacks makes the facts load exit 1. The facts are written all the same, and these metrics read them.

3. Print the metrics of a period. In place of `<from>` and `<to>`, type the first and last day of the period, each as `YYYY-MM-DD`.

   PowerShell:

   ```powershell
   cm status release-quality --period <from>:<to>
   ```

   Bash:

   ```bash
   cm status release-quality --period <from>:<to>
   ```

   The first line reads `Release quality metrics for`, then the period and the project's iterations whose days overlap it, and the time of the warehouse's last facts load. Where the period runs past the day of that load, the first line says `counted to`, then that day. A table follows with one row for each metric and group, with the figure and the rule it was counted by. Lines after it name the releases and the site systems a data check found. The last line reads `File:`, then the path of the CSV file the kit wrote.

4. Print the metrics of an iteration, where the figures go with the team's iterations. In place of `<iteration-path>`, type the iteration's path as the period's first line names it, in single quotes.

   PowerShell:

   ```powershell
   cm status release-quality --iteration '<iteration-path>'
   ```

   Bash:

   ```bash
   cm status release-quality --iteration '<iteration-path>'
   ```

5. Take the lines the data checks print to their owners.

   - A line `Blocking findings:` names a release whose scans have findings that stop it. Give it to the chief engineer and the information system security officer, and record the scan results and any decision as [Record Scan Results And The Promotion Decision](Record-Scan-Results-And-The-Promotion-Decision.md) gives. An exception the customer recorded lets the release ship, which `cm release status` shows, and leaves the findings counted here, since they are in the release. The line and the exit 1 recur for each period whose days include the release's tag day.
   - A line `Not scanned:` names a release with no scan result. Have the scans run, and load their results.
   - A line `Database findings:` names a release whose design changed in a way no script asked for. Give it to the database administrator group, as [Audit The Database Design Of A Release](Audit-The-Database-Design-Of-A-Release.md) gives.
   - A line `Design not read:` names a release whose database design was not read. Where the team keeps a design database, read it as [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives.
   - A line `Not at the expected release:` names a site system that runs another release, or none. Give it to the field service lead, who reads the site comparison for the updates as well.

   After a correction, run the loads again, as in the step that loads them, then the metrics.

## Check

The folder `output/reports` in the workspace folder has a file whose name starts with `status-release-quality-`, then the time of the run. Open it in a spreadsheet or a reporting tool. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when no release within the days has a blocking finding. It exits 1 when one has, so a scheduled job can report it. It exits 2 when it cannot count, with the message in the Failures table.

A release figure reads `none` where the days have no release of the type that was scanned or read. The sites read `none` where the warehouse has no expected site system. A team that keeps no design database reads 0.000 for the design coverage, with a `Design not read:` line for each release, and acts on neither.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server` | The settings file has no `warehouse` section | Add it, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives |
| `Settings file names no release.types; add them as the manual gives` | The settings file has no `release.types` section | Add it, as [Tag A Release](Tag-A-Release.md) gives |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts, as the step that loads them gives |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check`, from the facts load | The warehouse lacks the tables the metrics read | Check and build the tables, as the step that checks them gives |
| `Give --iteration or --period, one of them` | Neither option was given, or both | Give one |
| `--period has to be two days, YYYY-MM-DD:YYYY-MM-DD`, or `--period has to start on or before the day it ends` | The period is written another way, or its days are the wrong way round | Write the first day, a colon, and the last day |
| `No iteration with days overlaps <from> to <to>` | No iteration of the project has days that fall in the period | Have the project administrator set the iterations' days on the server, then run the loads again |
| `The warehouse's last facts load, <time>, is before <from>`, where `<from>` is the first day of the iteration or the period | The iteration or the period starts after the last facts load | Load the facts again on or after the first day |
| `Iteration <iteration-path> is not in the warehouse's dim_iteration` | The path is misspelled, or the export the facts load read had no `iteration` file | Copy the path from a work item's Iteration field on the server. Where it is right, export with the `iteration` type, and load the facts again |
| `Iteration <iteration-path> has no start or finish day; set its days on the server, then load the work items, export them, and load the warehouse again` | The iteration has no days on the server | Have a project administrator set them, then run the loads again |
| Every scan coverage row reads `0.000` though the releases were scanned | The export had no `release_scan` file, so the warehouse's table was left as it was | Export with the types the step that loads the facts names, and load the facts again |
| Every sites row reads `none` though the expected sheet is loaded | The export had no `site_expected` file | Export with the types the step that loads the facts names, and load the facts again |
