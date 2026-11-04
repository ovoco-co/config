# Produce The Engineering Metrics

Print an iteration's engineering metrics from the warehouse and get them as a file. The metrics come in pairs. Peer review is read beside review time, build health beside time to restore, and requirements test coverage beside statement coverage. Each has a row for each repository and a row for the program. The configuration management lead or an analyst does this at the end of each iteration. The lead gives the file to the chief engineer, the build engineer, the systems engineering lead, Software Quality Assurance, and the team lead. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts and how to read it under Engineering Metrics, and [Reports](../Reference/Reports.md) explains the lines and columns under Engineering Metrics Report.

## Prerequisites

- The warehouse's tables built, and the terminal set up as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives, including the password, where the settings file's `authentication` is `sql`. The command needs the right to read the warehouse's tables.
- The iteration's first and last days set on the server, as [Produce The Work Metrics](Produce-The-Work-Metrics.md) gives under Prerequisites.
- The kit set up to read ATC, as [Use ATC With The Kit](Use-ATC-With-The-Kit.md) gives. Without ATC runs in the store, the build health and the coverage read `none`.
- The rights and the token the loads need, which [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md), [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md), and [Load The Warehouse](Load-The-Warehouse.md) give.

## Steps

### Check The Warehouse Tables

Check the warehouse's tables, as [Produce The Increment Commitment](Produce-The-Increment-Commitment.md) gives under Check The Warehouse Tables. A warehouse built by an earlier kit lacks `fact_pull_request` and `fact_atc_run`, and the check lists them on lines that start `lacks:`.

### Update The Warehouse

Load the code, collect the ATC runs, load the work items, export the records, and load the facts into the warehouse, so the metrics read the pull requests and the runs as they stand.

- The code load reads the pull requests and their votes. [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) gives it under Load The Code. The files load that Load The Code also runs is not needed for these metrics.
- The collect reads the ATC runs and their measures. [Use ATC With The Kit](Use-ATC-With-The-Kit.md) gives it under Collect The Runs.
- The work items load reads the iterations' days. [Load The Work Items](Load-The-Work-Items.md) gives it.
- The export writes the records, with the `iteration`, `pull_request`, `pull_request_vote`, `atc_run`, and `atc_measure` types that [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) names.
- The facts load reads the export. [Load The Warehouse](Load-The-Warehouse.md) gives it under Try The Fact Load and Load The Facts.

Run them each time, since a pull request or a build can change at any time.

### Print The Iteration Metrics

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

### Print The Repository Metrics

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

### Print The Period Metrics

Print the metrics of a period, where the figures span iterations, such as a program increment. In place of `<from>` and `<to>`, type the first and last day of the period, each as `YYYY-MM-DD`.

PowerShell:

```powershell
cm status engineering --period <from>:<to>
```

Bash:

```bash
cm status engineering --period <from>:<to>
```

The first line names the period and the iterations whose days overlap it. The days counted end on the day of the last facts load, as under Print The Iteration Metrics.

### Take The Data Checks To Their Owners

Take the lines the data checks print to their owners.

- A line `Completed without another person's review` names each pull request completed with no approval from anyone but its author. Give it to the chief engineer, who has it reviewed. Run `cm pipeline audit`, as [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) gives. Its row of the pull request names who completed it, and the page says under Completed Without Review what to do next.
- A line `Completed with its policy bypassed` names each pull request whose completion overrode the branch's policies. Give it to the chief engineer.
- A line `Failed and not restored` names each failed build of an integration branch with no later passed build. Give it to the build engineer, as [Act On A Stopped Build](Act-On-A-Stopped-Build.md) gives.
- A line `The latest run has no traceability summary` names a repository whose latest build stored no trace. Give it to the pipeline engineer. The coverage reads an earlier build until a later one has a trace.

A line `Failed:` gives a failed build and the hours until the branch passed again, and a line `Past the 85th percentile of review time` names the pull requests that took longest. They are for the owners to read, and call for no correction.

## Check

The folder `output/reports` in the workspace folder has a file whose name starts with `status-engineering-`, then the time of the run. Open it in a spreadsheet or a reporting tool. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when each pull request completed into an integration branch had another person's review and each failed build was restored. It exits 1 when a pull request was completed without another person's review, or a failed build has no later passed build, so a scheduled job can report it. It exits 2 when it cannot count, with the message in the Failures table.

A figure that reads `none` had no pull request or build to count within the days. For the peer review and the review time, no pull request was completed into the integration branch. For the build health, ATC stored no build of the integration branch. For the coverage, no build had the summary, or the build's summary counts no requirement of that level, or no statement. A coverage row that reads `none` with a build read that build's summary.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server` | The settings file has no `warehouse` section | Add it, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts, as Update The Warehouse gives |
| `Give --iteration or --period, one of them` | Neither option was given, or both | Give one |
| `Iteration <iteration-path> is not in the warehouse's dim_iteration` | The path is misspelled, or the export the facts load read had no `iteration` file | Copy the path from a work item's Iteration field on the server. Where it is right, export with the `iteration` type, and load the facts again |
| `--period has to be two days, YYYY-MM-DD:YYYY-MM-DD`, or `--period has to start on or before the day it ends` | The period is written another way, or its days are the wrong way round | Write the first day, a colon, and the last day |
| `No iteration with days overlaps <from> to <to>` | No iteration in the warehouse has days that fall in the period | Check the days, or set the iterations' days on the server and run the loads again |
| `The warehouse's last facts load, <time>, is before <from>`, where `<from>` is the first day of the iteration or the period | The iteration or the period starts after the last facts load | Load the facts again on or after the first day |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check`, from the facts load | The warehouse lacks the tables the metrics read | Check and build the tables, as Check The Warehouse Tables gives |
| `Iteration <iteration-path> has no start or finish day; set its days on the server, then load the work items, export them, and load the warehouse again` | The iteration has no days on the server | Have a project administrator set them, then run the loads again |
| `Repository <repository> is not in the settings file's code section` | The name is misspelled, or the repository is not one the settings file names | Type a repository the `code` section names |
| Every peer review row reads `none` though pull requests were completed | The export had no `pull_request` file, so the warehouse's table was left as it was | Export with the types Update The Warehouse names, and load the facts again |
| Every build health row reads `none` though ATC ran | The runs were not collected, or the export had no `atc_run` file | Collect, export with the types Update The Warehouse names, and load the facts again |
