# Metrics

This chapter prints the metrics the program reports, from the warehouse. The configuration management lead or an analyst prints them at the end of each iteration and each program increment, and gives the files to the team leads, the product owners, and the customer. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts, and Warehouse on [Reports](Reports.md) covers the loads the metrics read.

## Before You Begin

- The warehouse's tables built, and the terminal set up for the warehouse, including the password, where the settings file's `authentication` is `sql`, as it is where the file has no `authentication` line. See [CM Database](../Configuration/CM-Database.md). Each command needs the right to read the warehouse's tables.
- The rights and the token the loads need, which Release Audit on [Releases](Releases.md), Work Item Load on [Records](Records.md), and Warehouse on [Reports](Reports.md) give.

## Work Metrics

Print an iteration's work metrics from the warehouse and get them as files. The metrics are velocity, burndown and burnup, cycle time and lead time, cumulative flow, work by type, and defect rate. The configuration management lead or an analyst does this at the end of each iteration, and when a reader asks for the figures of an iteration still running. The lead gives the files to the team lead, the product owner, and the customer. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts and how to read it, and [Reports](../Reference/Reports.md) explains the lines and columns under Work Metrics Report. Status Reports on [Reports](Reports.md) covers the reports read from the store.

This section needs the following.

- The iteration's first and last days set on the server. A project administrator sets them in the project's settings, under Boards, then Project configuration, then Iterations, and that page shows them. An iteration with no days has no metrics.
- The rights and the token the loads need, which Work Item Load on [Records](Records.md), Warehouse on [Reports](Reports.md), and Warehouse on [Reports](Reports.md) give.

### Warehouse Update

Load the work items, export the records, and load the facts into the warehouse, so the metrics read the work items as they stand. Work Item Load on [Records](Records.md) gives the first. Warehouse on [Reports](Reports.md) gives the second, with the `iteration` type it names, since the metrics read the iterations' days from it. Warehouse on [Reports](Reports.md) gives the third. The metrics read only the facts, so the dimension load is not needed for them. Run the three each time, since a work item can change on the server at any time.

### Iteration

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

### Team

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

### Period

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

### Work Item Corrections

Read the work items the data checks name, and correct them on the server where the team agrees. A line `Finished with no points, counted as 0` names a finished work item with no story points. A line `Finished defects with no severity, counted apart` names a finished Bug with no severity. A line `Finished with no move into a started state, timed from the first revision` names a work item that went to a finished state with no step through a started one. After a correction, run the loads again, then the metrics. A line `Added to the scope after the first day` names the work items that joined the iteration on a later day, which is what the team reads in the burndown, and needs no correction. A line `Past the 85th percentile of cycle time` names the work items that took longest, which the team lead reads for waits, and needs no correction either.

The folder `output/reports` in the workspace folder has a file for each table of the run. Their names start with `status-metrics-`, `status-metrics-days-`, and `status-metrics-items-`, then the time of the run. Open one in a spreadsheet or a reporting tool. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when no data check names a finished work item. It exits 1 when one names a work item with no points, a defect with no severity, or a work item with no start, so a scheduled job can report it. A work item added to the scope leaves the exit as it is. It exits 2 when it cannot count, with the message in the Troubleshooting table. An area path that matches no work item gives `Members: 0` on the second line and exits 0, so check that line when a scheduled job runs the command.

Run the command again on the same warehouse and the figures are the same. The warehouse keeps each revision of a work item, so a later change to a work item leaves the figures of an iteration that ended before it as they were.

## Engineering Metrics

Print an iteration's engineering metrics from the warehouse and get them as a file. The metrics come in pairs. Peer review is read beside review time, build health beside time to restore, and requirements test coverage beside statement coverage. Each has a row for each repository and a row for the program. The configuration management lead or an analyst does this at the end of each iteration. The lead gives the file to the chief engineer, the build engineer, the systems engineering lead, Software Quality Assurance, and the team lead. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts and how to read it under Engineering Metrics, and [Reports](../Reference/Reports.md) explains the lines and columns under Engineering Metrics Report.

This section needs the following.

- The iteration's first and last days set on the server. See Work Metrics.
- The kit set up to read ATC. See ATC Runs on [Change Control](Change-Control.md). Without ATC runs in the store, the build health and the coverage read `none`.
- The rights and the token the loads need, which Branch List on [Change Control](Change-Control.md), Warehouse on [Reports](Reports.md), and Warehouse on [Reports](Reports.md) give.

### Warehouse Update

Check the warehouse's tables. See Increment Reports. A warehouse built by an earlier kit lacks `fact_pull_request` and `fact_atc_run`, and the check lists them on lines that start `lacks:`.

Load the code, collect the ATC runs, load the work items, export the records, and load the facts into the warehouse, so the metrics read the pull requests and the runs as they stand.

- The code load reads the pull requests and their votes. Branch List on [Change Control](Change-Control.md) gives it. The files load, which that section also runs, is not needed for these metrics.
- The collect reads the ATC runs and their measures. ATC Runs on [Change Control](Change-Control.md) gives it.
- The work items load reads the iterations' days. Work Item Load on [Records](Records.md) gives it.
- The export writes the records, with the `iteration`, `pull_request`, `pull_request_vote`, `atc_run`, and `atc_measure` types that Warehouse on [Reports](Reports.md) names.
- The facts load reads the export. Warehouse on [Reports](Reports.md) gives it.

Run them each time, since a pull request or a build can change at any time.

### Iteration

Print the metrics of the iteration. In place of `<iteration-path>`, type the iteration's path as the server shows it, the project's name then each level after a backslash, in single quotes.

PowerShell:

```powershell
cm status engineering --iteration '<iteration-path>'
```

Bash:

```bash
cm status engineering --iteration '<iteration-path>'
```

The first line reads `Engineering metrics for`, then the iteration and its days. It ends with `all repositories` and the time of the warehouse's last facts load. Where the iteration runs past the day of that load, the days end on that day, and the server's last day is later. A table follows with one row for each metric and repository, and one for each metric and the program, with the figure and the rule it was counted by. Lines after it name the pull requests and the runs a data check found. The last line reads `File:`, then the path of the CSV file the kit wrote.

### Repository

Print the metrics of one repository. In place of `<repository>`, type a repository the settings file's `code` section names.

PowerShell:

```powershell
cm status engineering --iteration '<iteration-path>' --repository <repository>
```

Bash:

```bash
cm status engineering --iteration '<iteration-path>' --repository <repository>
```

The first line names the repository, and the program's rows count that repository alone.

### Period

Print the metrics of a period, where the figures span iterations, such as a program increment. In place of `<from>` and `<to>`, type the first and last day of the period, each as `YYYY-MM-DD`.

PowerShell:

```powershell
cm status engineering --period <from>:<to>
```

Bash:

```bash
cm status engineering --period <from>:<to>
```

The first line names the period and the iterations whose days overlap it. The days counted end on the day of the last facts load, as under Work Metrics.

### Data Checks

Take the lines the data checks print to their owners.

- A line `Completed without another person's review` names each pull request completed with no approval from anyone but its author. Give it to the chief engineer, who has it reviewed. Run `cm pipeline audit`. See Unit Test Audit on [Change Control](Change-Control.md). Its row of the pull request names who completed it, and the page says under Completed Without Review what to do next.
- A line `Completed with its policy bypassed` names each pull request whose completion overrode the branch's policies. Give it to the chief engineer.
- A line `Failed and not restored` names each failed build of an integration branch with no later passed build. Give it to the build engineer. See Stopped Builds on [Change Control](Change-Control.md).
- A line `The latest run has no traceability summary` names a repository whose latest build stored no trace. Give it to the pipeline engineer. The coverage reads an earlier build until a later one has a trace.

A line `Failed:` gives a failed build and the hours until the branch passed again, and a line `Past the 85th percentile of review time` names the pull requests that took longest. They are for the owners to read, and call for no correction.

The folder `output/reports` in the workspace folder has a file whose name starts with `status-engineering-`, then the time of the run. Open it in a spreadsheet or a reporting tool. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when each pull request completed into an integration branch had another person's review and each failed build was restored. It exits 1 when a pull request was completed without another person's review, or a failed build has no later passed build, so a scheduled job can report it. It exits 2 when it cannot count, with the message in the Troubleshooting table.

A figure that reads `none` had no pull request or build to count within the days. For the peer review and the review time, no pull request was completed into the integration branch. For the build health, ATC stored no build of the integration branch. For the coverage, no build had the summary, or the build's summary counts no requirement of that level, or no statement. A coverage row that reads `none` with a build read that build's summary.

## Release Metrics

Print a period's release and delivery metrics from the warehouse and get them as a file. Release frequency and delivery lead time are each read beside the change failure rate, and on-time delivery beside acceptance. The release metrics have a row for each release type, and the deliverable metrics a row for each contract. The configuration management lead or an analyst does this each month, and at the end of each program increment. The lead gives the release figures to the chief engineer and the field service lead, and the deliverable figures to the document owners, and the file to the customer. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts and how to read it under Release And Delivery Metrics, and [Reports](../Reference/Reports.md) explains the lines and columns under Release And Delivery Metrics Report.

This section needs the following.

- The settings file's `release.types` section, which names each release type and the form of its tags. See Release Tag on [Releases](Releases.md).
- At least one iteration of the project with days that overlap the period. See Work Metrics. Where the project's iterations have no days, ask the project administrator to set the team's days.

### Warehouse Update

Check the warehouse's tables. See Increment Reports. A warehouse built by an earlier kit lacks `fact_release` and `fact_submission`, and the check lists them on lines that start `lacks:`.

Load the records the metrics read, export them, and load the facts into the warehouse, so the metrics read them as they stand.

- The tag load reads the releases. Release Audit on [Releases](Releases.md) gives it.
- The install load reads the install reports. Site Comparison on [Sites](Sites.md) gives it under Increment Reports and Site Comparison on Sites.
- The submissions load reads the submissions sheet with the customer's decisions. Deliverables on [Documents](Documents.md) gives it under Increment Reports.
- The work items load reads the defects and the release each was found in, and the iterations' days. Work Item Load on [Records](Records.md) gives it.
- The export writes the records, with the `iteration`, `tag`, and `submission` types that Warehouse on [Reports](Reports.md) names among the rest.
- The facts load reads the export. Warehouse on [Reports](Reports.md) gives it.

Run them each time, since a decision, an install, or a defect can be added at any time. The metrics read only the facts, so the dimension load is not needed for them. A facts load line that names a site, a system, or a release the CMDB lacks makes the facts load exit 1, and leaves these metrics as they are, since the lead time reads the release's name as the install report gives it.

### Period

Print the metrics of a period. In place of `<from>` and `<to>`, type the first and last day of the period, each as `YYYY-MM-DD`, such as the first and last day of a month.

PowerShell:

```powershell
cm status delivery --period <from>:<to>
```

Bash:

```bash
cm status delivery --period <from>:<to>
```

The first line reads `Release and delivery metrics for`, then the period and the iterations whose days overlap it, and the time of the warehouse's last facts load. Where the period runs past the day of that load, the days end on that day, and the first line says `counted to`, then that day. A table follows with one row for each metric and group, with the figure and the rule it was counted by. Lines after it name the releases, the installs, and the deliverables a data check found. The last line reads `File:`, then the path of the CSV file the kit wrote.

### Iteration

Print the metrics of an iteration, where the figures go with the team's iterations. In place of `<iteration-path>`, type the iteration's path as the server shows it, in single quotes.

PowerShell:

```powershell
cm status delivery --iteration '<iteration-path>'
```

Bash:

```bash
cm status delivery --iteration '<iteration-path>'
```

### Data Checks

Take the lines the data checks print to their owners.

- A line `Late:` or `Overdue:` names a deliverable submitted after its due day, or not yet submitted. Give it to the document's owner, and correct the submissions sheet where it is wrong. See Deliverables on [Documents](Documents.md).
- A line `Not accepted:` names a decision that sent a deliverable back. Give it to the document's owner for the next revision.
- A line `Installed with no release tag:` names an install whose release is no release tag. Correct the install report where the release is misspelled. See Site Comparison on [Sites](Sites.md). Where the release is right, load the tags, since the tag load has not read its tag.
- A line `Failed:` names a release a defect was found in, with the defects. Give it to the chief engineer.

After a correction, run the loads again, then the metrics. See Work Metrics.

The folder `output/reports` in the workspace folder has a file whose name starts with `status-delivery-`, then the time of the run. Open it in a spreadsheet or a reporting tool. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when each submission due within the days was made on time and each deliverable's latest decision accepted it. It exits 1 when a submission is late or overdue, or a deliverable's latest decision within the days did not accept it, so a scheduled job can report it. It exits 2 when it cannot count, with the message in the Troubleshooting table.

A figure reads `none` where the days have no record of the kind it counts. For the release frequency, that is no release of the type, and for the acceptance, no decision.

## Release Quality Metrics

Print a period's release quality metrics from the warehouse and get them as a file. Security findings are read beside the scan coverage, database findings beside the design coverage, and the sites at the expected release beside the delivery lead time of Release Metrics. The release metrics have a row for each release type, and the sites a row for each site. The configuration management lead or an analyst does this each month, and at the end of each program increment. The lead gives the security figures to the chief engineer and the information system security officer, the database figures to the database administrator group, and the sites to the field service lead, and the file to the customer. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts and how to read it under Release Quality Metrics, and [Reports](../Reference/Reports.md) explains the lines and columns under Release Quality Metrics Report.

This section needs the following.

- The settings file's `release.types` section, and the `release` section's `blocking_categories` and `blocking_levels` lines where the program sets them. See Release Metrics. See Release Section on [Settings File](../Reference/Settings-File.md).
- At least one iteration of the project with days that overlap the period. See Release Metrics.

### Warehouse Update

Check the warehouse's tables. See Increment Reports. A warehouse built by an earlier kit lacks `fact_release_scan`, `fact_design_finding`, `fact_design_reading`, and `fact_site_expected`, and the check lists them on lines that start `lacks:`. Build them with `cm warehouse tables apply`. See that page.

Load the records the metrics read, export them, and load the facts into the warehouse, so the metrics read them as they stand.

- The tag load reads the releases. Release Audit on [Releases](Releases.md) gives it.
- The scans load reads each release's scan results. Scans And Promotion on [Releases](Releases.md) gives it under Increment Reports and Scans And Promotion on Releases.
- The design load and the design audit read each release's database design and its findings, where the team keeps a design database. Design Comparison on [Database Designs](Database-Designs.md) and Design Audit on [Database Designs](Database-Designs.md) give them.
- The expected sheet and the install load read what each site system should run and what it runs. Expected Installs on [Sites](Sites.md) and Site Comparison on [Sites](Sites.md) give them.
- The work items load reads the iterations' days. Work Item Load on [Records](Records.md) gives it.
- The export writes the records, with the types that Warehouse on [Reports](Reports.md) names.
- The facts load reads the export. Warehouse on [Reports](Reports.md) gives it.

The metrics read only the facts, so the dimension load is not needed for them. A facts load line that names a site, a system, or a release the CMDB lacks makes the facts load exit 1. The facts are written all the same, and these metrics read them.

### Period

Print the metrics of a period. In place of `<from>` and `<to>`, type the first and last day of the period, each as `YYYY-MM-DD`.

PowerShell:

```powershell
cm status release-quality --period <from>:<to>
```

Bash:

```bash
cm status release-quality --period <from>:<to>
```

The first line reads `Release quality metrics for`, then the period and the project's iterations whose days overlap it, and the time of the warehouse's last facts load. Where the period runs past the day of that load, the first line says `counted to`, then that day. A table follows with one row for each metric and group, with the figure and the rule it was counted by. Lines after it name the releases and the site systems a data check found. The last line reads `File:`, then the path of the CSV file the kit wrote.

### Iteration

Print the metrics of an iteration, where the figures go with the team's iterations. In place of `<iteration-path>`, type the iteration's path as the period's first line names it, in single quotes.

PowerShell:

```powershell
cm status release-quality --iteration '<iteration-path>'
```

Bash:

```bash
cm status release-quality --iteration '<iteration-path>'
```

### Data Checks

Take the lines the data checks print to their owners.

- A line `Blocking findings:` names a release whose scans have findings that stop it. Give it to the chief engineer and the information system security officer, and record the scan results and any decision. See Scans And Promotion on [Releases](Releases.md). An exception the customer recorded lets the release ship, which `cm release status` shows, and leaves the findings counted here, since they are in the release. The line and the exit 1 recur for each period whose days include the release's tag day.
- A line `Not scanned:` names a release with no scan result. Have the scans run, and load their results.
- A line `Database findings:` names a release whose design changed in a way no script asked for. Give it to the database administrator group. See Design Audit on [Database Designs](Database-Designs.md).
- A line `Design not read:` names a release whose database design was not read. Where the team keeps a design database, read it. See Design Comparison on [Database Designs](Database-Designs.md).
- A line `Not at the expected release:` names a site system that runs another release, or none. Give it to the field service lead, who reads the site comparison for the updates as well.

After a correction, run the loads again, then the metrics. See Work Metrics.

The folder `output/reports` in the workspace folder has a file whose name starts with `status-release-quality-`, then the time of the run. Open it in a spreadsheet or a reporting tool. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when no release within the days has a blocking finding. It exits 1 when one has, so a scheduled job can report it. It exits 2 when it cannot count, with the message in the Troubleshooting table.

A release figure reads `none` where the days have no release of the type that was scanned or read. The sites read `none` where the warehouse has no expected site system. A team that keeps no design database reads 0.000 for the design coverage, with a `Design not read:` line for each release, and acts on neither.

## Increment Reports

Print the Features a program increment committed to, with the story points planned, now, and done, from the warehouse, and get them as files. The configuration management lead or an analyst does this at the end of each increment, and during it when the product owner asks how the increment stands. The lead gives the files to the team lead, the product owner, and the customer. [Work Metrics](../Reference/Work-Metrics.md) says what the commitment counts and how to read it, under Increment Commitment, and [Reports](../Reference/Reports.md) explains the lines and columns under Increment Commitment Report.

This section needs the following.

- The increment's iteration on the server, with its first and last days set. A project administrator sets the days in the project's settings, under Boards, then Project configuration, then Iterations.
- The Feature field that names the increment a Feature is planned for, such as Planned Program Increment, and the Feature field with the change request's type, such as CR Type. `cm record fields Feature` lists the Feature's fields with their reference names. See Change Request Export on [Change Requests](Change-Requests.md). Where the list lacks either field, ask a project administrator to add it to the Feature type of the project's process, and to the Feature's form. The collection's settings have the process under Process. The report counts no Feature as committed until the Feature type has both fields.
- The settings file's `intake` section with its `category_field` line, the `intake.fields` section that maps that export field to the Feature's field, and the `intake.categories` section that maps each change request type to `ER` or `DR`. [Settings File](../Reference/Settings-File.md) gives them. Give each change request type a Feature can have a line, since a Feature whose type has none is left out of the totals as `No category`. `cm record fields Feature` lists the field's types in its `Allowed values` column.

### Increment In The Settings File

Name the increment in your settings file. Open the file in a text editor, and add the `work_tracking.increments` section below the `work_tracking` section's lines, with a line for the increment and its iteration path. Write each backslash of the path twice. The kit reads a Feature's increment from the field `Custom.PlannedProgramIncrement`. Where your Feature's field has another reference name, add the `planned_increment_field` line to the `work_tracking` section with that name too. Save the file.

```toml
[work_tracking.increments]
"<increment>" = "<increment-iteration-path>"
```

The iteration path is the one a work item in the increment's iteration shows in its Iteration field: the project's name, then each level after a backslash, such as `<project>\PI 63`, which the settings line writes as `<project>\\PI 63`. The project's settings page under Boards, then Project configuration, then Iterations, shows an extra `Iteration` level after the project's name, which the line leaves out.

Add a line to the `work_tracking.increments` section for each later increment, once its iteration is on the server.

### Warehouse Update

Check that the warehouse has the columns the commitment reads. A warehouse built before the kit kept a work item's increment lacks them.

PowerShell:

```powershell
cm warehouse tables check
```

Bash:

```bash
cm warehouse tables check
```

Where it lists lines that start `lacks:` or `describes otherwise:`, build them, with `cm warehouse tables apply`, and run the check again. See [CM Database](../Configuration/CM-Database.md). It then reads `ready`. A `describes otherwise:` line is a description of a table or a column, which the apply sets.

Load the work items, export the records, and load the facts into the warehouse. See Work Metrics. A load reads only the work items that changed since the last load, so the first time you produce the commitment, give `--reload` to `cm record load work-items`, in its dry run and in its load. See Work Item Load on [Records](Records.md). The reload adds the new revisions and fills the increment and the change request type of the revisions the store has. Later loads need no `--reload`.

### Commitment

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

### Team Commitment

Print the commitment of one team. In place of `<area-path>`, type the team's area path in single quotes. The report then lists only the Features whose area path is that path or one under it.

PowerShell:

```powershell
cm status commitment --pi <increment> --area '<area-path>'
```

Bash:

```bash
cm status commitment --pi <increment> --area '<area-path>'
```

### Feature Corrections

Read the Features the data checks name, and correct them on the server where the team agrees. A line `States no increment, out of the totals` names a Feature in the increment's iteration whose increment field is empty. Open the Feature on the server, type the increment the planning agreed in its increment field, such as Planned Program Increment, and select Save. A line `No category, out of the totals` names a Feature whose change request type the `intake.categories` section does not map. Set its type in the Feature's change request type field, such as CR Type, and save it, or add the type to the section. After a correction, run the loads again, with no `--reload`, then the report. See Work Metrics. A line `Taken on after planning` names the Features in the iteration that name another increment, and a line `Increment changed after the first day` names committed Features whose field was changed after planning. Neither needs a correction, and the team lead reads both beside the figures. A committed Feature with no children counts 0 points planned, now, and done, so a row of zeros is a Feature whose work the team has not broken down yet.

The folder `output/reports` in the workspace folder has a file for each table of the run. Their names start with `status-commitment-figures-` and `status-commitment-`, then the time of the run. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when every Feature in the increment's iteration names an increment and has a category. It exits 1 when one names no increment, or has no category, so a scheduled job can report it. A Feature moved out, a Feature taken on after planning, and a changed increment field leave the exit as it is. It exits 2 when it cannot count, with the message in the Troubleshooting table.

Run the command again on the same warehouse and the figures are the same. The warehouse keeps each revision of a work item, so an increment that ended reads the same after later changes to its Features.

Load the release train's PI objectives into the store, and read each team's predictability, the business value it achieved over the value it planned, from the warehouse. The configuration management lead loads the sheet after each increment's planning, with the planned values, and again at the increment's end, with the values the business owners gave each objective. The release train engineer and each team lead read the predictability at the end, and the lead gives the file to the product owner and the customer. [Work Metrics](../Reference/Work-Metrics.md) gives the rule under PI Predictability, and [Reports](../Reference/Reports.md) explains the lines and columns under PI Predictability Report.

This section needs the following.

- The release train's objectives sheet for the increment, a CSV file whose layout [Status Files](../Reference/Status-Files.md) gives under Objectives Sheet. `<sheet>` on this page is its path.
- The warehouse's tables built, and the terminal set up for the warehouse. See Work Metrics.
- The increment in the settings file's `work_tracking.increments` section with its iteration path, and its iteration's days set on the server. The predictability names the objectives with no achieved value once that iteration's last day passed.

### Objectives Sheet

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

### Warehouse Update With Objectives

Check the warehouse's tables. A warehouse built before the kit kept the objectives lacks their table. See Warehouse Tables on [CM Database](../Configuration/CM-Database.md).

Export the records with the `pi_objective` type among the types Warehouse on [Reports](Reports.md) names, and load the facts. See Warehouse on [Reports](Reports.md).

### Predictability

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

### Team Predictability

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

The folder `output/reports` in the workspace folder has a file whose name starts with `status-predictability-`, then the time of the run. Its last column, `As of`, gives the time of the warehouse's facts load.

`cm record load objectives` exits 0 when it reads every row, and 1 when it skips a row, which leaves the store unchanged. `cm status predictability` exits 0, or 1 when the increment's last day passed and an objective has no achieved value. Load the sheet again with the values, then export and load the facts again. Either command exits 2 when it cannot run, with the message in the Troubleshooting table.

## Problem Reports

Produce the problem status and the Pareto of causes from the warehouse, and get them as files. A problem is a Bug, or another work item of a type the settings file's `defect_types` line names, or a Feature of category DR. The configuration management lead or an analyst does this each month for the metrics report, and once a program increment for the Pareto. The lead gives the files to Software Quality Assurance, the team lead, and the customer.

[Work Metrics](../Reference/Work-Metrics.md) says what each report counts and how to read it, under Problem Status and Pareto Of Causes. [Reports](../Reference/Reports.md) explains the lines and columns under Problem Status Report and Pareto Of Causes Report.

This section needs the following.

- The Bug's and the Feature's fields for a problem's Cause, Board Priority, and Found In Release. The kit reads them from `Custom.Cause`, `Custom.BoardPriority`, and `Custom.FoundInRelease`. Where your process names them another way, add the `cause_field`, `board_priority_field`, and `found_in_release_field` lines to the settings file's `work_tracking` section with their reference names. See [Settings File](../Reference/Settings-File.md). `cm record fields Bug` lists the Bug's fields with their reference names.
- For a Feature of category DR, the settings file's `intake.categories` section. See Increment Reports.

### Warehouse Update

Check that the warehouse has the columns and the table the problem reports read, as the commands that check the warehouse's columns on Increment Reports give. A warehouse built before the kit kept a problem's values lacks them.

Load the work items, the code, and the tags, in that order. See Work Item Load on [Records](Records.md) and Release Audit on [Releases](Releases.md). The problem reports need no files load, which that page runs between the code and the tags.

The tag load works out each problem's fixed in release from the tags and the pull requests the code load read, so it comes last. Its report gives no count of those releases. `cm record status` gives it, on its `work_item_release` row.

The first time you produce the problem reports, give `--reload` to `cm record load work-items`, in its dry run and in its load, so the load reads the problem fields of each work item. See Work Item Load on [Records](Records.md). Later loads need no `--reload`. Where you cannot tell whether the folder's load has read them, give `--reload`. It reads each work item's revisions, so it takes longer, and fills only the values that differ.

Export the records with the types Warehouse on [Reports](Reports.md) names, and load the facts, first as a dry run and then for real. See Warehouse on [Reports](Reports.md).

### Problem Status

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

### Pareto Of Causes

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

### Team Report

Print either report for one team. In place of `<area-path>`, type the team's area path in single quotes, after `cm status problems` or after the Pareto's command.

PowerShell:

```powershell
cm status problems --area '<area-path>'
```

Bash:

```bash
cm status problems --area '<area-path>'
```

### Problem Corrections

Read the problems the data checks name, and correct them on the server where the team agrees.

| Line | Problem | Correction |
| --- | --- | --- |
| `No Board Priority` | Its Board Priority field is empty | The board sets the priority |
| `No found in release` | Its Found In Release field is empty | Set the release it was found in |
| `No Cause, counted apart` | Its Cause field is empty | The Cause comes from the team's analysis of the problem's root cause |
| `Duplicates, left out` | It is marked a Duplicate of another work item, whose id the line gives | None where the mark is right |

Open the problem on the server, set the field as the form names it, and select Save. After a correction, run the loads again, with no `--reload`, then the reports.

The folder `output/reports` in the workspace folder has a file for each table of the runs. Their names start with `status-problems-figures-`, `status-problems-`, and `status-pareto-`, then the time of the run. Each file's last column, `As of`, gives the time of the warehouse's facts load the figures read.

`cm status problems` exits 0 when each problem has a Board Priority and a found in release, and 1 when one lacks either. `cm status pareto` exits 0 when each problem it counts has a Cause, and 1 when one has none. Either exits 2 when it cannot read the warehouse, with the message in the Troubleshooting table.

A problem's `Fixed in` column names the earliest release whose tag reaches a commit that a completed pull request linked to the problem, or to one of its children, brought. A problem no release delivers yet has it empty. An open problem with a `Fixed in` release has a fix in that release and is not closed on the server. Have the team verify the fix in that release, and close the problem where the fix works, or reopen the work where it does not.

Screen the open problems the way the project plan requires, from the warehouse, and get the screenings as files. One screening names each non-conformance: a problem of Board Priority 1 in a release a site system runs. The other names each problem whose Cause recurs often enough to need a corrective action. Software Quality Assurance or the configuration management lead does this each month, and takes the problems that screen `yes` to the board. [Work Metrics](../Reference/Work-Metrics.md) gives the rules under Problem Screening, and [Reports](../Reference/Reports.md) explains the lines and columns under Problem Screening Report.

This section needs the following.

- The problem reports' loads, so the warehouse has the problems with their Board Priority, found in release, fixed in release, and Cause.
- The releases in the CM database, each Version with what it is a version of and its version number, and the site systems, which the dimension load brings to the warehouse. Warehouse on [Reports](Reports.md) gives the dimension load. The person who keeps the CMDB keeps the Versions in CMDB-kit and can list their names. A problem's Found In Release field names a Version by its name, and each release tag is named as its Version is, such as `<release>`, so the screening can place a problem's found in and fixed in releases.
- The installs at the site systems in the store, so the warehouse knows which release each site system runs. See Site Comparison on [Sites](Sites.md).

### Warehouse Update With Installs

Load the work items, the code, and the tags. Then export the records, as the command that writes them on Warehouse on [Reports](Reports.md) gives. The export writes the installs too.

Load the dimensions, then the facts. See Warehouse on [Reports](Reports.md). The dimension load brings the CM database's releases and site systems to the warehouse as they stand, and the facts load then matches each install to its release and its site system.

### Screening Of Open Problems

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

### One Team

Screen one team's open problems. In place of `<area-path>`, type the team's area path in single quotes.

PowerShell:

```powershell
cm status screening --since <day> --area '<area-path>'
```

Bash:

```bash
cm status screening --since <day> --area '<area-path>'
```

The report is the one Screening Of Open Problems prints, with `area` and the area path in place of `all areas`, and its own two CSV files.

### Screenings

Read the screenings. A non-conformance reads `yes` where the problem has Board Priority 1 and a site system runs a release of the problem's product line from its found in release up to, and not including, its fixed in release. The reason names the release and the site system. A corrective action reads `yes` where at least two other problems found since the day share the problem's Cause, and the reason gives the count. Take each `yes` to the board.

### Missing Inputs

Supply the inputs an `undetermined` screening names, and screen again. A reason names every input the screening lacks, divided by semicolons, so one round of corrections settles it. `No Board Priority`, `No found in release`, and `No Cause` name a field to set on the problem. See Problem Reports. `Its found in release, <release>, names no Version` means the CM database has no Version of that name. Correct the problem's Found In Release field to the Version's name, or have the Version added to the CMDB. `Its fixed in release, <tag>, names no Version` means the release tag that delivers the fix is not a Version's name. Have the Version added under the tag's name, since the screening cannot tell whether the fix shipped. `No install in the warehouse` means the store has no install record, so load the install reports. After a correction, run the loads again, then the screening.

The folder `output/reports` in the workspace folder has a file for each table of the run. Their names start with `status-screening-figures-` and `status-screening-`, then the time of the run. Each file's last column, `As of`, gives the time of the warehouse's facts load the screenings read.

The command exits 0 when every screening reads `no`, and 1 when one reads `yes` or `undetermined`, so a scheduled job can report it. It exits 2 when it cannot read the warehouse or `--since` is not a day, with the message in the Troubleshooting table.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server` | The settings file has no `warehouse` section | Add it. See [CM Database](../Configuration/CM-Database.md). |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts. See Work Metrics. |
| `Give --iteration or --period, one of them` | Neither option was given, or both | Give one |
| `Iteration <iteration-path> is not in the warehouse's dim_iteration` | The path is misspelled, or the export the facts load read had no `iteration` file | Copy the path from a work item's Iteration field on the server. Where it is right, export with the `iteration` type, and load the facts again |
| `Iteration <iteration-path> has no start or finish day; set its days on the server, then load the work items, export them, and load the warehouse again` | The iteration has no days on the server | Have a project administrator set its days, then run Warehouse Update again |
| `--period has to be two days, YYYY-MM-DD:YYYY-MM-DD`, or `--period has to start on or before the day it ends` | The period is written another way, or its days are the wrong way round | Write the first day, a colon, and the last day |
| `No iteration with days overlaps <from> to <to>` | No iteration in the warehouse has days that fall in the period | Check the days, or set the iterations' days on the server and run Warehouse Update again |
| `The warehouse's last facts load, <time>, is before <from>`, where `<from>` is the first day of the iteration or the period | The iteration, or a period that overlaps an iteration with days, starts after the last facts load | Load the facts again on or after the first day |
| `Members: 0` on the second line | No work item is in the iteration and the area at the end of its last day | Check the area path's spelling against a work item's Area field |
| `No iteration with days overlaps <from> to <to>` | No iteration in the warehouse has days that fall in the period | Check the days, or set the iterations' days on the server and run the loads again |
| `The warehouse's last facts load, <time>, is before <from>`, where `<from>` is the first day of the iteration or the period | The iteration or the period starts after the last facts load | Load the facts again on or after the first day |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check`, from the facts load | The warehouse lacks the tables the metrics read | Check and build the tables. See Engineering Metrics. |
| `Iteration <iteration-path> has no start or finish day; set its days on the server, then load the work items, export them, and load the warehouse again` | The iteration has no days on the server | Have a project administrator set them, then run the loads again |
| `Repository <repository> is not in the settings file's code section` | The name is misspelled, or the repository is not one the settings file names | Type a repository the `code` section names |
| Every peer review row reads `none` though pull requests were completed | The export had no `pull_request` file, so the warehouse's table was left as it was | Export with the types Warehouse Update names, and load the facts again |
| Every build health row reads `none` though ATC ran | The runs were not collected, or the export had no `atc_run` file | Collect, export with the types Warehouse Update names, and load the facts again |
| `Settings file names no release.types; add them as the manual gives` | The settings file has no `release.types` section | Add it. See Release Tag on [Releases](Releases.md). |
| `No iteration with days overlaps <from> to <to>` | No iteration in the warehouse has days that fall in the period | Set the iterations' days on the server, then run the loads again |
| Every release row reads `none` though releases were tagged | The export had no `tag` file, or no tag matches a form in `release.types` | Export with the types Warehouse Update names, and load the facts again. Check the forms against the tags `cm release list` lists |
| Every deliverable row reads `none` though deliverables were due | The export had no `submission` file | Export with the types Warehouse Update names, and load the facts again |
| `No iteration with days overlaps <from> to <to>` | No iteration of the project has days that fall in the period | Have the project administrator set the iterations' days on the server, then run the loads again |
| Every scan coverage row reads `0.000` though the releases were scanned | The export had no `release_scan` file, so the warehouse's table was left as it was | Export with the types Warehouse Update names, and load the facts again |
| Every sites row reads `none` though the expected sheet is loaded | The export had no `site_expected` file | Export with the types Warehouse Update names, and load the facts again |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check`, from the facts load | The warehouse lacks the columns the commitment reads | Check and build the tables. See Engineering Metrics. |
| `Iteration <increment-iteration-path> of increment <increment> is not in the warehouse's dim_iteration` | The path in the `work_tracking.increments` section is misspelled, has the extra `Iteration` level the project's settings page shows, or the export the facts load read had no `iteration` file | Copy the path from a work item's Iteration field on the server. Where it is right, export with the `iteration` type, and load the facts again |
| `Iteration <increment-iteration-path> of increment <increment> has no start or finish day` | The increment's iteration has no days on the server | Have a project administrator set its days, then run Warehouse Update again |
| `The warehouse's last facts load, <time>, is before`, then the increment's first day | The increment starts after the last facts load | Load the facts again on or after the increment's first day |
| The first line reads `no iteration` | The `work_tracking.increments` section has no line for the increment, or names it with another spelling | Add the line. See Increment Reports. |
| Every Feature reads `states no increment` | The load has not read the increment field, or the field's reference name is misspelled | Check the name with `cm record fields Feature`, then load with `--reload`. See Work Metrics. |
| `<sheet> has no <column> column` | The sheet's first row lacks a column the load needs | Add the column. See [Status Files](../Reference/Status-Files.md). |
| `No file: <sheet>` | The path is misspelled | Give the sheet's path |
| `Give the objectives sheet: cm record load objectives <sheet>` | No sheet was given | Give the sheet's path after `objectives` |
| `The warehouse has no objectives of <increment>; load the sheet with cm record load objectives, export the records, and load the facts` | The objectives are not in the warehouse, or the name differs from the sheet's | Load and export as the steps give, and type the increment as the sheet gives it |
| `fact_pi_objective: left as it was, since the export has no pi_objective records`, from the facts load | The export left out the `pi_objective` type | Export again with it, then load the facts |
| No line names an objective with no achieved value though the increment ended | The settings file names no iteration for the increment, or its iteration has no last day | Add the increment's line to the `work_tracking.increments` section, or set the iteration's days on the server, then load the work items and the warehouse again |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts. See Problem Reports. |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check`, from the facts load | The warehouse lacks the columns or the table the problem reports read | Check and build the tables. See Engineering Metrics. |
| `fact_work_item_release: left as it was, since the export has no work_item_release records`, from the facts load | The export left out the `work_item_release` type | Export again with the types Warehouse on [Reports](Reports.md) names, then load the facts |
| Every problem has an empty `Fixed in` column | The tag load has not run since the code load, or the export left out `work_item_release` | Run the tag load after the code load, then export and load the facts again |
| Every problem reads `No Board Priority` | The load has not read the field, or the field's reference name differs | Check the name with `cm record fields Bug`, then load with `--reload`. See Problem Reports. |
| `Duplicates of work items absent from the store`, from the work item load | A problem is marked a Duplicate of a work item outside the project, or one the load did not read | Check the link on the server. The problem is still left out of the reports |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts. See Problem Reports. |
| `--since has to be a day, YYYY-MM-DD` | The day is written another way | Write the year, the month, and the day, divided by hyphens |
| The figure `Site systems with an install` reads 0, and each screening at Board Priority 1 names `No install in the warehouse` | The store has no install record, or the export left out the `install` type | Load the install reports, then export with the types Warehouse on [Reports](Reports.md) names, and load the facts |
| A problem reads `In no release a site system runs` though a site system runs its release | The install report names the release another way than the Version, or the problem's fixed in release names a Version at or before the one installed | Check the release's name in the install record against the Version's name, and the problem's fixed in release |
