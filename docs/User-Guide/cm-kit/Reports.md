# Reports

Status produces the status reports from the store, and the work metrics from the warehouse. The configuration management lead or an analyst runs it, on your reporting schedule or when a reader asks for a report. It reads what Record loaded, and the warehouse what the facts load wrote, from the store and the warehouse alone. Record Store on [Concepts](Concepts.md) explains the store.

## Before You Begin

- A terminal in the workspace folder, where the kits' commands run. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Status Reports

### Behavior

A report describes the store as of its last load. Its first line gives that time, and the kit counts days up to that time. Run the same report twice on the same store and the rows are the same. A report is also written as a CSV file under `output/reports`, so you can hand it on or open it in a reporting tool.

The trace commands put what ATC found in a build beside the kit's record of a release. Each trace in these reports is one ATC wrote. ATC Runs on [Change Control](Change-Control.md) says more.

- The changes command shows the change status report, which has one row for a change, which is a Feature, or a Bug whose Parent field is blank. The row names the change request the change came from. It gives the change's state, with the time the change entered that state and the days since. It gives the approver and the time of the approval for an approved change. It counts the completed pull requests and the commits on the integration branch that are tied to the change.
- The approved command shows the approved changes report, which lists the changes in the approved state, oldest approval first. The product owner reads it to see the approved work that waits.
- The reviews command shows the peer review report, which has one row for a completed pull request into the integration branch. It counts the approving votes from people other than the person who opened the pull request, and the votes that read waiting for the author or rejected. Its last column is the review result. The command exits 1 when a pull request was completed with zero approving votes from people other than its author.
- The metrics command counts an iteration's work from the warehouse, for one team by its area path or for the whole program. The work metrics give the velocity, the burndown and burnup by day, the cycle time and lead time, the cumulative flow, the work by type, and the defect rate by severity. Each figure comes with the rule it was counted by.
- The engineering command counts, for each repository and the program, the share of pull requests another person reviewed and their review time, the share of integration builds that passed and the time to restore a failed one, and the requirements test coverage beside the statement coverage.
- The delivery command counts the releases of each type and the share a defect was found in, the days from a release's tag to each install, and the share of deliverables submitted on time and accepted.
- The release-quality command counts the releases' blocking security findings beside the share scanned, their database design findings beside the share read, and the share of site systems at the expected release. [Work Metrics](../../Reference/Work-Metrics.md) gives the measurement specification of each metric these commands count.
- The commitment command lists the Features a program increment committed to, with the story points of their children planned, now, and done, and the Features its iteration has that it did not commit.
- The predictability command shows a row for each team and one for the program from the increment's PI objectives. A row gives the business value planned for the committed objectives and the value achieved, and their share, which is the predictability.
- The problems command lists the problems with their releases and age.
- The Pareto command counts the problems by Cause, largest first.
- The screening command screens the open problems for non-conformance and corrective action.
- The evidence command gathers the facts behind one deliverable from Document's records. It shows whether the deliverable was submitted and whether the revision it delivers is registered. It also checks that revision's library copy and its reviews. It exits 1 when one of them has a gap.
- The unimplemented command lists the requirements of a release that zero source files trace to.
- The test-trace command gives each requirement's tests and their results.
- The requirements-trace command follows each change of a release to its requirements, their design elements, and the pull requests that delivered it.
- The matrix command puts that whole chain in one row for a change.
- The parents command gives each requirement's parent paragraph in a specification.

### Commands

| Command | Result |
| --- | --- |
| `cm status changes` | Shows the change status report |
| `cm status approved` | Shows the approved changes report |
| `cm status planned --iteration <iteration-path>` | Shows the changes planned for an iteration, and exits 1 when the iteration has zero planned changes |
| `cm status design-documents` | Shows the Features whose design document field is blank, and exits 1 when it lists one |
| `cm status lines --release <tag>` | Counts the lines of code a release changed, and exits 1 when a commit's lines are not counted. `--period <from>:<to>` in place of `--release` counts a period |
| `cm status metrics --iteration <iteration-path> [--area <area-path>]` | Shows the work metrics of an iteration from the warehouse, and exits 1 when a finished work item lacks a value the metrics count. `--period <from>:<to>` in place of `--iteration` counts a period |
| `cm status engineering --iteration <iteration-path> [--repository <repository>]` | Shows the engineering metrics from the warehouse, and exits 1 for a pull request completed with zero reviews from people other than its author, or a failed build whose branch has had zero passed builds since. It takes `--period` too |
| `cm status delivery --period <from>:<to>` | Shows the release and delivery metrics from the warehouse, and exits 1 for a late, overdue, or unaccepted deliverable. It takes `--iteration` too |
| `cm status release-quality --period <from>:<to>` | Shows the release quality metrics from the warehouse, and exits 1 when a release has a blocking finding. It takes `--iteration` too |
| `cm status problems [--area <area-path>]` | Shows the problems with their state, priority, and releases from the warehouse, and exits 1 when a problem lacks a Board Priority or a found in release |
| `cm status pareto [--release <release>] [--area <area-path>]` | Shows the problems counted by Cause from the warehouse, and exits 1 when a problem's Cause field is blank |
| `cm status predictability --pi <increment> [--area <area-path>]` | Shows each team's PI predictability from the objectives in the warehouse, and exits 1 when an objective's achieved value is blank after the increment's end |
| `cm status screening [--since <day>] [--area <area-path>]` | Screens the open problems for non-conformance and corrective action from the warehouse, and exits 1 when one screens `yes` or `undetermined` |
| `cm status commitment --pi <increment> [--area <area-path>]` | Shows the commitment of a program increment from the warehouse, and exits 1 when a Feature in its iteration has a blank increment field or a blank category |
| `cm status evidence <deliverable>` | Shows the evidence behind a deliverable, and exits 1 on a gap |
| `cm status reviews` | Shows the peer review report, and exits 1 for a pull request completed with zero approving votes from people other than its author |
| `cm status file-status [--release <tag>]` | Shows Get File Status: each file of the integration branch or of a release with its last change, its approvers, and its audit finding, and exits 1 on a finding |
| `cm status unimplemented <tag>` | Lists the requirements of a release that zero source files trace to, and exits 1 when it lists one |
| `cm status test-trace <tag>` | Lists each requirement of a release with its tests and results, and exits 1 for one that is failing or unverified |
| `cm status requirements-trace <tag>` | Follows each change of a release to its requirements and design elements |
| `cm status matrix <tag>` | Shows the traceability matrix of a release |
| `cm status requirement-changes <tag>` | Lists the requirement files a release changed with their change requests, and exits 1 when a file reads `no change request`, because the commit that changed it ties to zero changes, or to a change that came from zero change requests |
| `cm status parents <tag>` | Lists each requirement's parent paragraph in a specification, as the release's build has it. With the tag left out, it reads the branch's build of the highest number |

The steps are under Status Reports, Work Metrics on [Metrics](Metrics.md), Engineering Metrics on [Metrics](Metrics.md), Release Metrics on [Metrics](Metrics.md), Release Quality Metrics on [Metrics](Metrics.md), Increment Reports on [Metrics](Metrics.md), Problem Reports on [Metrics](Metrics.md), Deliverables on [Documents](Documents.md), and [Trace Reports](Trace-Reports.md). [Reports](../../Reference/Reports.md) explains the columns.

### Records

Status owns the report files under `output/reports` whose names start with `status-`, and the evidence files under `output/evidence` whose names start with `deliverable-`. It reads the store and leaves it as it was. It reads Record's work items, states, commits, pull requests, votes, and load runs, and Intake's change requests. For a deliverable's evidence it reads Document's revisions, reviews, and submissions. For the trace reports it reads Pipeline's ATC runs and their evidence, and Record's tags. For the work metrics it reads the warehouse's `fact_work_item_revision`, `dim_iteration`, and `load_control`. [Exchanges](../../Reference/Exchanges.md) says who takes the reports.

### Reporting Schedule

Print a status report from the store and get it as a file. The configuration management lead or an analyst does this on the reporting schedule, which is the set of days the lead sets for the reports, or when a reader asks for one. An analyst who ran a report gives the lead the file. The lead gives it to its reader, whom [Exchanges](../../Reference/Exchanges.md) names on its Status reports row. Status Reports describes the reports, and [Reports](../../Reference/Reports.md) explains their columns.

For the monthly status report, which the project manager reads, take the change status report from this page. Where you deliver documents under a contract, also take the list of deliverables from Deliverables on [Documents](Documents.md), which `cm document deliveries` shows.

A program's CM plan lists the status reports it owes, with their readers and how often. The table names the command or the records behind each report such a plan lists. A report the kit has no command for is drawn from the CMDB module's records, in a workbook of the types named, which Team Workbook on the CMDB module's Workbooks page writes.

| Report | Command or records |
| --- | --- |
| Problem report status, for the monthly status report | `cm status problems` |
| Change request status, for the change board's agenda | `cm status changes`, and `cm status approved` for the approved changes that wait |
| The current build list, the changes a release installs | `cm release contents <tag>` |
| The change board's minutes | No command. The board's decisions are Board Decision records, and a baseline's approval names one |
| Peer review status | `cm status reviews` |
| Unit test status | `cm pipeline audit`. See Unit Test Audit on [Change Control](Change-Control.md) |
| Files changed for each change request, for the baseline audit | `cm release contents <tag> --files`, with `cm release audit <tag>` |
| Get File Status, for readiness for integration testing | `cm status file-status --release <tag>` |
| Other configuration item status, such as a release's scans and media | `cm release status <tag>` |
| The monthly configuration status report | `cm status changes` for the changes, and the System, Version, and Baseline records for the configuration items and their approved baselines |
| The site configuration report | The Fielded Capability and Capability Configuration records: the system at each site, and the version it should run |
| The system configuration report | The System, Software, Resource Role, and Baseline records: each product, its components, and its baselines |
| The product configuration report | The Version, Information, and Library Item records: each release, its documents, and its controlled copies |

This section needs the following.

- A personal access token with the scopes Work Items (Read) and Code (Read), kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives, for the work item load and the code load. See Loads. Work Item Load on [Records](Records.md) shows how to set the variable. The report commands themselves read the store. In the app's workspace, they need a token with Code (Read), to read the repositories' settings. With a single settings file, they read the store alone, so they run whether the token variable is set or unset.

### Loads

Load the work items, then the commits and the pull requests, so the reports describe the server as it stands. Work Item Load on [Records](Records.md) gives the first load, and Branch List on [Change Control](Change-Control.md) gives the second. Where both ran in this session already, the step is done.

### Change Status Report

Print the change status report.

PowerShell:

```powershell
cm status changes
```

Git Bash:

```bash
cm status changes
```

The first line reads `As of`, then the time of the work item load. Under it is a table with one row for a change. The last line reads `File:`, then the path of the CSV file the kit wrote.

To list one kind of change, add `--type` with `Feature` or `Bug`. To list the changes in one state, add `--state` with the state's name.

PowerShell:

```powershell
cm status changes --type Bug
```

Git Bash:

```bash
cm status changes --type Bug
```

### Approved Changes Report

Print the approved changes report.

PowerShell:

```powershell
cm status approved
```

Git Bash:

```bash
cm status approved
```

The table lists the changes that are in the approved state as of the work item load, oldest approval first, with the days since each approval. A change that was approved and has since moved on to another state, such as `Active`, is off this table. The change status report still shows who approved it and when.

To list the approved changes of one increment, add `--iteration` with the increment's iteration path, `<iteration-path>`. See [Placeholders](../../Reference/Placeholders.md). The table then has the approved changes whose iteration path is the one given or one below it.

PowerShell:

```powershell
cm status approved --iteration '<iteration-path>'
```

Git Bash:

```bash
cm status approved --iteration '<iteration-path>'
```

### Peer Review Report

Print the peer review report.

PowerShell:

```powershell
cm status reviews
```

Git Bash:

```bash
cm status reviews
```

The first line gives the time of the code load. The table has one row for a completed pull request, and its `Review` column reads `reviewed`, `self-approved`, or `no approval`. `reviewed` says only that a person other than the one who opened the pull request approved it. The unit test audit says whether that vote counted for the team lead group or the project lead group, and whether the pull request links a change, so give the team lead the audit beside this report. See Unit Test Audit on [Change Control](Change-Control.md).

The report reads the default repository. For another, add `--repository` with its name, and run the report once for each repository.

### File Status Report

Print Get File Status, the report of each file the integration branch's commits changed. The integration test leader reads it to confirm that a release is ready for integration testing. The software development lead reads it to see who last changed each file, under which change, and who approved the merge. Give the change board a copy before a baseline audit.

Load the tags and the files first, so the report has the release and each commit's files. Record Update on [Concepts](Concepts.md) gives both commands.

PowerShell:

```powershell
cm status file-status --release <tag>
```

Git Bash:

```bash
cm status file-status --release <tag>
```

`<tag>` is the release's tag. The report covers the commits that release adds since the release before it. Add `--since` with an earlier tag to count from that release instead. With `--release` left out, the report covers each commit the store has on the integration branch.

The first line gives the time of the loads. The second counts the files, the commits, and the findings. A run on a release of the example repository printed these lines, shown here with the author's name changed.

```text
Route-Planner, Release-Route-Planner-0.9-ER-B1: 2 files in 29 commits. 0 commits not authorized, 0 commits outside the build list, 13 pull requests with a finding, and 26 commits with files not read.

Files
File               Change  Work items  Pull request  Changed by  Changed     Changes  Build list  Approvers                                                  Audit
cm-decisions.json  2950    2950        1319          Dana Ortiz  2026-11-11  1        on          cm-chief; cm-projlead (project lead); lead-rp (team lead)  complete
settings.toml      2953    2953        1326          Dana Ortiz  2026-11-11  2        on          cm-projlead (project lead); lead-rp (team lead)            complete
```

The report writes each of these tables as a CSV file.

| Table | Rows |
| --- | --- |
| Files | One row for each file, of its last change among the commits covered |
| Build List | The changes the release may deliver |
| Change Arrivals | One row for each commit, as `cm change list` shows it |
| Outside The Build List | Each commit whose change the build list lacks, and each that names no change |
| Pull Requests With A Finding | Each pull request behind a commit that the unit test audit gives a finding |
| Files Not Read | Each commit whose files the files load has not read |

Read a file's row this way.

| Column | Value |
| --- | --- |
| `Change` | The Feature or Bug the file's last commit is tied to, through its pull request |
| `Work items` | The work items that pull request links |
| `Changed by`, `Changed` | The commit's author and its day. The day is the UTC day, so a commit made late in the day west of Greenwich reads the next day. For a squash merge, the author is the account that opened the pull request, as the server's History page shows it |
| `Changes` | How many pull requests among the commits covered changed the file. The commits one pull request left on the branch count once. A commit that zero pull requests brought counts as one |
| `Build list` | `on`, `off`, or `no change` for a commit tied to zero changes |
| `Approvers` | Each person who approved the pull request, with the role the vote counted for |
| `Audit` | `complete`, or the unit test audit's finding. Unit Test Audit on [Change Control](Change-Control.md) explains each finding |

The build list is the approved changes that the commits covered are tied to. A commit tied to a change that is not approved reads `off`. To hold the release to one increment, add `--iteration` with the increment's iteration path. The build list is then the changes planned for it, as `cm status planned` lists them. A planned change that has zero commits yet is still listed, and a file whose change is under another iteration reads `off`.

A file that the covered commits left unchanged has no row. The report shows a file's last change alone. For the changes before it, open the file on the server and choose History, or Blame for the commit behind each line.

The report reads the default repository. For another, add `--repository` with its name.

The command exits 1 when a commit's arrival does not pass, a commit is outside the build list, a pull request has a finding, or a commit's files are not read. Where the Files Not Read table has rows, run the files load and print the report again.

DB Menu's Get File Status took a sign-off for each file from the developer and then the auditor. Here the approval of the pull request into the integration branch is that sign-off, and the report shows it beside each file the pull request changed.

### Features With No Design Document

Show the Features whose design document field is blank, for a project whose Features name their design documents. The settings file's `design_document_field` line names the field, and the work item load reads it. See Work Tracking Section on [Settings File](../../Reference/Settings-File.md).

PowerShell:

```powershell
cm status design-documents
```

Git Bash:

```bash
cm status design-documents
```

The table has one row for each Feature outside the withdrawn states whose design document field is blank, with its title and state. Follow up each one with the Feature's owner. Where each Feature names one, the table reads `(no rows)`.

### Lines Of Code

To count the lines of code a release changed, name a clone of the repository and the product's source files in the settings file. Add the `clone` line to the repository's table under `code.repositories`. With the split layout, list the clone under `clones` in `cm-local.toml` instead. Add the `tracked_files` section. This one counts the C# under `src`, and leaves out each file with more than one dot in its name, such as `Form1.Designer.cs`, as generated.

```toml
[tracked_files]
folders = ["src"]
generated = ["*.*.cs"]

[tracked_files.languages]
"C#" = [".cs"]
```

See Code Repositories Section and Tracked Files Section on [Settings File](../../Reference/Settings-File.md). A clone made with `--depth 1` serves, and the load fetches what it needs. Then load each commit's files and line counts. The first run with the clone reads the counts of each commit a files load read before.

PowerShell:

```powershell
cm record load files
```

Git Bash:

```bash
cm record load files
```

The load report's `Counted` line gives the commits whose counts it read, and `Not counted` the commits the clone could not give. Then count the release's lines. `<tag>` is the release's tag.

PowerShell:

```powershell
cm status lines --release <tag>
```

Git Bash:

```bash
cm status lines --release <tag>
```

The table has a row for each language of the product's source, with the files and the lines added and removed, then the total, then a row for each other class of file. The counts cover the merge commits of pull requests, so a commit made straight to the integration branch is not counted. The table counts only the commits the files load counted, and a line under it names each commit it did not. To count a period in place of a release, give `--period` with the first and the last day, as `--period 2026-10-01:2026-10-31`. The days are those of the server's times, in UTC, so a pull request completed late in the evening in a time zone behind UTC counts on the next day.

The files load and the count read the default repository. For another, add `--repository` with its name to both commands.

### Lines Of Code By Month

The monthly lines of code figure is counted at a commit the CM lead chooses, for each line, and kept in the warehouse. A line is a repository and a branch: the integration branch, and each permanent release branch apart, since a release branch can take its own fixes. The count reads the files at the commit with Git, so the same commit gives the same figure on any computer, whatever branch the clone is on.

Give the repository the release its work is toward, and the branch its release branches are cut from, in its table under `code.repositories`. See Code Repositories Section on [Settings File](../../Reference/Settings-File.md).

```toml
release = "2.4.0"
parent_branch = "master"
```

Each month, record each line's month at the commit chosen for it. `<commit>` is the commit's ID, or a branch or tag that names it.

PowerShell:

```powershell
cm status lines --month 2026-11 --commit <commit>
cm status lines --month 2026-11 --commit <commit> --branch release/2.4.0
```

Git Bash:

```bash
cm status lines --month 2026-11 --commit <commit>
cm status lines --month 2026-11 --commit <commit> --branch release/2.4.0
```

A month with no new commit on a line takes the line's last commit when `--commit` is left out, so the line has a row for every month with a change of 0. When a release is tagged, record the release:

```powershell
cm status lines --release-end <tag> --branch release/2.4.0
```

Then print the pages, and take the printed page or the CSV files to the meeting:

```powershell
cm status lines --report
```

The monthly page has a row for each month of each line. A row gives the lines added and removed, and the net change, the added less the removed. It gives the size, the source lines at the commit, and the generated lines apart. Its last column is the average of the last three months' net change. Under it, each line's last month is set against the one before. The release page has each release's size and its net change from where its branch left the parent branch.

#### Changes From DB Menu

DB Menu's line counts stay its own, as the historical record. They and the kit's counts are read side by side, not as one series, since they count differently.

| DB Menu | cm-kit | Why |
| --- | --- | --- |
| A count run on a report date, of what the view held | A count at a commit the CM lead chooses | A commit names the exact code, and a count of it again gives the same figure |
| Lines weighted by language, Crystal Reports multiplied by 0.01333 | Physical lines, with no weighting | Decided by the CM lead on Oct 21, 2026. DB Menu's multiplier stays DB Menu's, unreconciled |
| Adds, modifications, and deletes | Net lines added and removed. Modified lines with `--modified`, as an estimate | Git records no modified line |
| Grouped by CSC and CSCI from the CM library's paths | By language, for each line | The repository's folders set the layout now |
| Generated lines counted apart | The same | No change |
| Longer extensions for special-case names | The same, as the longest ending a language lists | No change |

### Governance Measures

For each release since the last report, show its governance measures, and the trend across the releases. `<tag>` is the release's tag.

PowerShell:

```powershell
cm governance measures <tag>
cm governance measures --trend
```

Git Bash:

```bash
cm governance measures <tag>
cm governance measures --trend
```

The first shows `Governance measures of`, the tag, and the release before it, then a row for each measure, by the question it answers. The second shows each release's flagged commits and findings, then their mean and standard deviation. [Reports](../../Reference/Reports.md) gives each row under Governance Measures.

The measures read the default repository. For another, add `--repository` with its name.

### Report Files

The folder `output/reports` in the workspace folder has a file for each status report you ran, named `status-`, then the report's name, then the time of the run. A report run twice in the same second gets `-2` at the end of the second file's name. Open one in a spreadsheet or a reporting tool. Its first row is the column names, and its last column, `As of`, gives the time of the load the report describes. `cm governance measures` shows its rows in the terminal alone.

### Exit Codes

`cm status reviews` exits 0 when the rows read `reviewed`. It exits 1 when a row reads `self-approved` or `no approval`, so a scheduled job can report it to the team lead. A pull request completed before the kit is closed to votes, so its row stays and the command exits 1 on each run. Your note of the review given after it is the record of it. See Unit Test Audit on [Change Control](Change-Control.md). `cm status design-documents` exits 0 when each Feature names a design document, and 1 when one Feature's design document field is blank. `cm status lines` exits 1 when a line names a commit whose counts the files load has yet to read.

## Warehouse

Warehouse builds the reporting warehouse in SQL Server and loads it. The warehouse is the set of database tables your dashboards read. The configuration management lead or the database designer runs it, on the reporting schedule, on each network where the dashboards are. Its tables are of two kinds. A dimension is a table of the configuration items of one type, such as the products or the site systems, as they were on each day. A fact is a table of events, such as a work item moving from one state to the next, or a release installed on a site system.

### Behavior

The warehouse is the schema `wh` in the CM database, the SQL Server database where the CMDB module keeps the configuration items, in its CM tables. The settings file's `warehouse` section names the server and the CM database. It can also name a database of its own for the warehouse, on the same server. [Settings File](../../Reference/Settings-File.md) lists its lines.

- The tables command reads the CM tables' columns from the CM database and plans the warehouse's tables from them. A dimension has a column for each reference, number, flag, date, and text column of its CM table, such as a site system's site or its serial number. A column of another type is left out. The command writes the plan as a script, compares the warehouse database with it, or creates what the warehouse database lacks.
- The dimensions command, the dimension load, reads the CM tables with `SELECT` statements alone, and changes rows only in the warehouse's tables. It brings each dimension to its CM table and keeps the rows it replaces. See Dimension History.
- The facts command, the fact load, reads the record export, the CSV files that `cm record export` writes with their manifest. It checks each file it loads against the manifest, and refuses the whole export when one differs. Record Export lists the record types it loads. It names the export's other files as not loaded. It makes the rows of each fact table that [Warehouse Tables](../../Reference/Warehouse-Tables.md) lists. An install names its site, its site system, and its release. The load finds each of them in its dimension, and a Name that matches zero rows of its dimension takes the unknown key. See Fact Join. See Unknown Key.

#### Load Transaction

Each load runs in one transaction. When the server refuses a statement part way through a load, the kit rolls the load back, and every table is as it was before the load. A second load of the same records leaves each dimension and fact row as it was, and records its run in `load_control`. A dry run shows what a load would change and leaves the tables as they were.

### Dimension History

A dimension keeps each version of an item, so a fact joins an item as the item was on the fact's day. A dimension row is one version of an item. Its columns give the dates the version was in effect.

| Column | Value |
| --- | --- |
| `effective_from` | When the row came into effect |
| `effective_to` | When the item's next row, or its retirement, took its place. `NULL` on the row in effect |
| `is_current` | 1 on the row in effect today, and 0 on the others |
| `row_status` | `retired` on the last row of an item that is absent from the CM tables. `unknown` on the unknown row. `current` on the other rows, including a closed one |

`is_current` and `effective_to` say which row of an item is in effect. `row_status` says only whether the item is gone.

#### Dimension Load

A dimension load reads the time from SQL Server once, and gives that time to each row it changes. It compares each record in the CM tables with the item's current row. The Name is what it compares by.

| The CM tables have | The dimension has | The load |
| --- | --- | --- |
| A record | Zero current rows with its Name | Opens a row |
| A record | A current row with the same values | Leaves the row as it is |
| A record | A current row with a value that differs | Closes the row at the load's time, then opens a row with the record's values |
| The item's record removed | A current row | Closes the row at the load's time and marks it `retired` |

A closed or retired row stays in the table, so a past fact still joins the item it named.

#### Fact Join

A fact names an item by its Name, as an install names its site system. The load matches the Name in any mix of capitals, with the spaces at either end trimmed. It joins the row that was in effect at the end of the fact's day.

| The fact's day | The row it joins |
| --- | --- |
| Inside a row's dates | That row |
| Before the item's first row | The first row |
| After the item's last row closed | The last row |
| A blank day | The item's current row, or its last row when it is retired |

### Unknown Key

Each dimension has a row with the key -1, named `Unknown`. The first load that is not a dry run adds it. A fact whose Name matches zero dimension rows takes -1, so the fact is kept and the dashboards still count it. The fact load shows each such Name. Have the item added in the CMDB module and the CM tables written again, then run the dimension load and the fact load again. The fact then takes the item's key, and the fact load counts it as changed.

### Commands

| Command | Result |
| --- | --- |
| `cm warehouse tables plan` | Shows the warehouse's tables, planned from the CM tables |
| `cm warehouse tables script` | Writes the script of what the warehouse database lacks, to run by hand |
| `cm warehouse tables check` | Reports the tables and columns the warehouse database lacks, and the columns whose description or data type differs from the plan |
| `cm warehouse tables apply` | Creates what the warehouse database lacks and sets the descriptions |
| `cm warehouse tables drop --confirm <warehouse-database>` | Drops the warehouse's tables, to build them again, where the settings file marks the warehouse rebuildable |
| `cm warehouse dimensions` | Brings the dimensions to the CM tables |
| `cm warehouse facts --from <records-folder>` | Loads the facts from the record export, and the iterations and area paths with them |
| `cm warehouse control` | Shows the load control table, with each loader's last run |
| `cm warehouse settings --server <sql-server> --cm-database <cm-database>` | Adds the `warehouse` section to the settings file |

The steps are on [Warehouse](../../Configuration/Warehouse.md). [Warehouse Tables](../../Reference/Warehouse-Tables.md) lists the columns, and [Reports](../../Reference/Reports.md) says what each command shows.

### Records

Warehouse reads the store and leaves it as it was. It owns the dimensions and the facts in the warehouse's schema, and the `load_control` table, where each load records its run. It reads the CM tables, which the CMDB module's `cm cmdb records load` writes, and the record export, which Record writes. [Exchanges](../../Reference/Exchanges.md) says who takes the warehouse.

### Export Files

Write the records the warehouse reads as CSV files a reviewer can read, and send them to the network the warehouse is on. The warehouse is the set of database tables your dashboards read. The kit loads it from these files, with Warehouse, on the network the warehouse is on. The configuration management lead does this on the reporting schedule, after the loads. [Record Export Files](../../Reference/Record-Export-Files.md) shows their layout.

This section needs the following.

- The loads run, so the store has the records to send. Work Item Load on [Records](Records.md) and Site Comparison on [Sites](Sites.md) cover the work items, their state changes, and the installs, which the warehouse reads.
- A reviewer and a data transfer agent, where the warehouse is on another network, and a workspace folder with its store on that network. See Transfer on [Transfers](Transfers.md).

### Record Export

Write the records the warehouse reads. The kit writes them into `output/records` under the workspace folder, and replaces the export that folder had. The warehouse loads the record types `work_item`, `work_item_state`, `install`, `iteration`, `work_item_release`, `pi_objective`, `pull_request`, `pull_request_vote`, `atc_run`, `atc_measure`, `tag`, `submission`, `release_scan`, `design_finding`, `design_object`, and `site_expected`. Name those alone, as this step does, so the files have what the warehouse needs. The warehouse keeps the project's iterations from `iteration`, each work item's earliest delivering release from `work_item_release`, which the tag load writes, the PI objectives from `pi_objective`, which the objectives load writes, the pull requests and their review results from `pull_request` and `pull_request_vote`, which the code load writes, the ATC runs and their measures from `atc_run` and `atc_measure`, which the collect writes, the tags from `tag`, which the tag load writes, the deliverables' submissions from `submission`, which the submissions load writes, the releases' scan results from `release_scan`, their database design findings and readings from `design_finding` and `design_object`, and the expected site systems from `site_expected`. An export that leaves out one of the types after `install` leaves the warehouse's rows of that type as they were. An export that has `pull_request` and leaves out `pull_request_vote` leaves the warehouse's pull requests as they were too, since the kit works out a pull request's review from its votes. The load's report has a line for each table it left. A type's name is in small letters. See [Records](../../Reference/Records.md).

PowerShell:

```powershell
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
```

Git Bash:

```bash
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
```

The kit shows a table with the columns `Record type`, `File`, and `Rows`, one row for a file in the order [Records](../../Reference/Records.md) lists the types. Then it shows `Wrote` and the path of `manifest.json`.

### Export Check

Count the records in the store, and compare each count with the `Rows` the export showed.

PowerShell:

```powershell
cm record status
```

Git Bash:

```bash
cm record status
```

The kit shows a table with the columns `Record type` and `Rows`, one row for each record type. The rows of the types you exported equal the `Rows` the export showed.

### Warehouse On This Network

Where the warehouse is on the same network, go to Warehouse Load. `<records-folder>` there is `output/records`.

### Review Of The Files

Where the warehouse is on another network, the reviewer reads each file and `manifest.json`, and finds them releasable. Give the reviewer the folder's path, or a copy, which keeps its hashes. Where the reviewer will not release a row, correct the record in the store and export again. Or export again with that record type's `--type` left out of the command. The load needs `work_item`, `work_item_state`, and `install`, so those stay. The files are plain text. Read them in a text editor, or open them read-only in a spreadsheet, and close them unsaved. A saved file has another hash, and the warehouse load refuses it. A spreadsheet can show a letter outside English wrongly, though the file is right.

### Transfer To The Other Network

Move the folder with Transfer on [Transfers](Transfers.md). Type `output/records` in place of its `<items-folder>`. The transfer lists the export's `manifest.json` as one of its files. The transfer writes a manifest of its own, `transfer-` with the transfer's reference, under `output/transfers`. Under Receiving Network Copy on that page, put that file in another place than the folder the export arrives in, and type its path in place of `<manifest-file>`, so the warehouse load finds the export's files alone. Keep the files as they are between the request and the copy to the media. An export writes its own `manifest.json`, and Files Check on that page reports it `altered`. Make another request for each export you send after it.

On the warehouse's network, the fact load shows for each fact table the count of rows it read, added, changed, and left unchanged, and refuses the export when a file it loads differs from its manifest entry.

### Warehouse Load

Load the dimensions from the CM tables, then load the facts from the record export, so the dashboards show the work as it stands. The configuration management lead does this on the reporting schedule, on each network where the dashboards are. Warehouse explains what a load changes.

Load the dimensions first. A fact finds its site, site system, and release in the dimensions, so a fact loaded before them takes the unknown key.

One warehouse can have the facts of both networks. Each row has the network of the export it came from, so a dashboard reads both networks together, and a count for one network filters on the `network` column. Where a network still has a second workspace folder, see Second Workspace Folder for how each folder loads.

This section needs the following.

- The warehouse's tables built, and the terminal set up for the warehouse, including the password, where the settings file's `authentication` is `sql`. See [CM Tables](../../Configuration/CM-Tables.md). The loads need the rights to read the CM tables, and to read, add, and change the rows of the warehouse's tables. Adding the unknown row also needs the right to alter the warehouse's tables. A warehouse built by a lower cm-kit version can lack tables or columns that [Warehouse Tables](../../Reference/Warehouse-Tables.md) lists, such as `fact_atc_measure`. Build them. See Tables Built under Warehouse Tables on [CM Tables](../../Configuration/CM-Tables.md). The build leaves each row the warehouse has as it was.
- The CMDB module's `cm cmdb records load` run since the configuration items last changed, so the CM tables have them. Once the CMDB module's cutover is recorded, which makes the CM database the master record, its `cm cmdb sets amend` writes the CM tables in place of the load. The CMDB module's pages covers both.
- The record export, in `<records-folder>`. `<records-folder>` is the folder the export is in. Where you exported, it is `output/records` under the workspace folder. Where the export came from the other network, it is the folder `cm transfer receive` checked. `cm record export` writes it. See Record Export. [Record Export Files](../../Reference/Record-Export-Files.md) shows its files.

### Dimensions

See what the dimension load would change. The dry run reads the CM tables and the dimensions, and leaves both as they were.

PowerShell:

```powershell
cm warehouse dimensions --dry-run
```

Git Bash:

```bash
cm warehouse dimensions --dry-run
```

The kit shows a line for each dimension, such as `dim_site: 2 opened, 1 closed, 0 retired, 40 unchanged`. Then it shows a line for each row it would change, such as `dim_site: open North Field`, `close`, or `retire` with the Name. Its last line is `Dry run: nothing written`.

Load the dimensions. The whole load is one transaction, with one time from SQL Server for each row it changes.

PowerShell:

```powershell
cm warehouse dimensions
```

Git Bash:

```bash
cm warehouse dimensions
```

The kit shows the line for each dimension, with the counts of the rows it opened, closed, retired, and left unchanged.

### Facts

See what the fact load would change. The kit first compares each file it loads with the export's manifest, and refuses the whole export when one differs.

PowerShell:

```powershell
cm warehouse facts --from <records-folder> --dry-run
```

Git Bash:

```bash
cm warehouse facts --from <records-folder> --dry-run
```

The kit shows these lines, then `Dry run: nothing written`.

| Line | Example |
| --- | --- |
| A line for each fact | `fact_install: 120 read, 3 added, 0 changed, 117 unchanged` |
| The `has no`, `names no`, and `Not loaded:` lines, where there are any | A `has no` or `names no` line makes the kit exit 1 |
| A line for each of the two dimensions it reads from the export, `dim_iteration` and `dim_area_path` | `dim_iteration: 2 opened, 0 closed, 0 retired, 6 unchanged`, one line for each dimension, with its rows counted in it |
| A line for each fact row it would add or change, with the row's identity | `fact_install: add 121` |

Load the facts. The whole load is one transaction.

PowerShell:

```powershell
cm warehouse facts --from <records-folder>
```

Git Bash:

```bash
cm warehouse facts --from <records-folder>
```

The kit shows the line for each fact and for each of the two dimensions it reads from the export, and these lines where they apply.

| Line | Meaning |
| --- | --- |
| `dim_iteration: left as it was, since the export has no iteration records` | The export's folder lacks the `iteration` file, and the warehouse keeps the iterations it had. Export again with the types Record Export names |
| `fact_install: dim_site_system has no North Planner` | A Name that matches zero rows of the dimension. The kit exits 1, and the fact is kept with the unknown key |
| `fact_install: install 3 names no system` | An install whose site, system, or release is blank. The kit exits 1, and the fact is kept with the unknown key |
| `Not loaded:` | The record types in the export that the load does not read |

### Missing Items

Have an item added for each Name the load showed. The person who keeps the CMDB adds the item in the CMDB module and writes the CM tables again, with `cm cmdb records load`, or with `cm cmdb sets amend` once the cutover is recorded. Then load the dimensions and the facts again. The fact takes the item's key, and the load counts it as changed. For an install whose site, system, or release is blank, correct the install report and load it again with Site Comparison on [Sites](Sites.md). Then export, and load the facts again.

### Second Workspace Folder

The system has one workspace on each network. Where a network still has a second workspace folder, made before the system's settings listed its project, load the warehouse from each folder in turn, with the same commands, until the second folder is joined. See One Workspace For The System on [Concepts](Concepts.md). Put the `warehouse` section in the settings file of each folder you load from. The facts load adds the rows an export has, changes the rows that differ, and keeps each row the warehouse had, so the facts of each folder are in the warehouse together. Give each folder its own workspace name, since a fact's `observed_in_run` names the workspace of the export that wrote it. Other Project's Store on [Workspaces](../../Installation/Workspaces.md) joins the second folder's records into the system's store.

The kit knows a fact by its network, its workspace, and its number, so the facts of two folders on one network stay apart, though each store numbers its installs from 1. The iterations and the area paths start with their project's name, and a facts load changes those of the projects its export has, so each project's stay when another project's folder loads. The load control table keeps a `facts` row for each workspace, with the time of the export loaded last.

### Result

Load the dimensions and the facts a second time, with the same export. Each dimension's line shows `0 opened, 0 closed, 0 retired`, those of the facts load among them, and each fact's line `0 added, 0 changed`. The kit exits 0, or 1 while a Name it showed still matches zero dimension rows.

Read the load control table with `cm warehouse control`. See Load Control on [Warehouse Tables](../../Reference/Warehouse-Tables.md). It has a row for `dimensions` in the settings file's workspace and network and a row for `facts` in the export's, each with the time the load last ran to its end. The `facts` row's watermark is the time of the export it loaded. Where the warehouse also has the other network's facts, that network has its own `facts` row.

## Examples

On the development computer, the lead's workspace `C:\cm\projects\cm-workspace`, with the network name `north`, was the sending network. The folder `C:\cm\transfer\bravo` played the media and the receiving network. The warehouse was the test database `CM_TEST`, which the `warehouse` section of the workspace `C:\cm\projects\proto-workspace` names. Each step ran in PowerShell with the installed kit.

The record export in the lead's workspace wrote the files with their rows.

```text
Record type        File                   Rows
work_item          work_item.csv          492
work_item_state    work_item_state.csv    317
pull_request       pull_request.csv       91
pull_request_vote  pull_request_vote.csv  107
tag                tag.csv                59
release_scan       release_scan.csv       3
atc_run            atc_run.csv            55
iteration          iteration.csv          41
work_item_release  work_item_release.csv  54
pi_objective       pi_objective.csv       4
atc_measure        atc_measure.csv        10514
Wrote C:\cm\projects\cm-workspace\output\records\manifest.json
```

The table above leaves out the types with 0 rows. The folder `output\records` moved by transfer `north-3`, into the arrival folder `C:\cm\transfer\bravo\north-3`, and the receive read `Result: intact`. In the warehouse's workspace, the dimension load read the CM tables, and the dry run of the fact load read the arrived folder. The warehouse had the facts of an export of the same workspace before this one, so most rows read `unchanged`.

```text
PS C:\cm\projects\proto-workspace> cm warehouse facts --from C:\cm\transfer\bravo\north-3 --dry-run
fact_work_item_transition: 317 read, 3 added, 0 changed, 314 unchanged
fact_work_item_revision: 492 read, 9 added, 0 changed, 483 unchanged
fact_work_item_release: 54 read, 0 added, 8 changed, 46 unchanged
fact_pi_objective: 4 read, 4 added, 0 changed, 0 unchanged
fact_atc_measure: 10514 read, 10514 added, 0 changed, 0 unchanged
fact_pull_request: 91 read, 3 added, 0 changed, 88 unchanged
fact_atc_run: 55 read, 55 added, 0 changed, 0 unchanged
fact_release: 59 read, 0 added, 1 changed, 58 unchanged
fact_release_scan: 3 read, 0 added, 3 changed, 0 unchanged
dim_iteration: 5 opened, 0 closed, 0 retired, 36 unchanged
dim_area_path: 0 opened, 0 closed, 0 retired, 4 unchanged
Dry run: nothing written
```

The lines with 0 read are left out here. After the counts, the dry run showed a line for each row it would add or change, such as `fact_pi_objective: add PI 26.4 CM-System\Route-Planner Give the turn points of a route 2026-11-11 22:45:04`. The load wrote the same counts, and a second load read `0 added, 0 changed` on each line. `cm warehouse control` then had the `dimensions` row under the network and workspace of `proto-workspace`, and the `facts` row under those of the export. The Message column is shortened here.

```text
Loader      Network  Workspace   Last run              Watermark             Message
dimensions  local    Proto       2026-11-14T16:08:15Z                        dim_system opened 0, closed 0, retired 0, unchanged 21; d...
facts       north    CM System   2026-11-14T16:08:37Z  2026-11-14T16:07:44Z  fact_work_item_transition read 317, added 0, changed 0, u...
```

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No work-items load has run; run cm record load work-items` | The store has zero work items, since the work items load has yet to run | Run the load, as in the steps |
| `No code load has run; run cm record load code` | The peer review report needs the pull requests | Run the load, as in the steps |
| `No work item is in the iteration <iteration-path>; give the path as the server shows it, the project's name then each level after a backslash` | The path after `--iteration` is misspelled, or it lacks the project's name | Copy the path from a work item's Iteration field on the server, and put it in single quotes |
| `Settings file names no work_tracking.design_document_field` | The design documents report needs the line that names the field | Add the line, then run the work item load. See Work Tracking Section on [Settings File](../../Reference/Settings-File.md). |
| `The latest work-items load did not read <field>; run cm record load work-items` | The line was added after the last work item load | Run the work item load, then the report again |
| The work item load stops with a message that names `TF51535` and the field | The collection lacks a field with the reference name the `design_document_field` line gives | Correct the line to the field's reference name, then run the load again. See Work Items on [Server Requirements](../../Reference/Server-Requirements.md). |
| `Settings file names no tracked_files section` | The lines of code report needs the section | Add it. See Tracked Files Section on [Settings File](../../Reference/Settings-File.md). |
| `Settings file code.clone <folder> is not a Git repository` | The repository's `clone` line names a folder that is not a clone | Clone the repository there, or correct the line |
| `No files load has run; run cm record load files` | The lines of code report reads the files load | Run it, as the step shows |
| `Give --release or --period, one of them` | Neither option was given, or both | Give one |
| `--period has to be two days, YYYY-MM-DD:YYYY-MM-DD`, or `--period has to start on or before the day it ends` | The period is written another way, or its days are the wrong way round | Write the first day, a colon, and the last day |
| `Lines not counted for commit`, then a commit, and `; run cm record load files with code.clone set` | The files load has not read that commit's counts, since the repository's table lacks a `clone` line, or the clone failed to fetch the commit | Add the `clone` line to the repository's table under `code.repositories`, or with the split layout its line under `clones` in `cm-local.toml`. Then run the files load and the report again |
| `(no rows)` in place of the table | The `--type` or `--state` you gave matches zero changes. For the approved changes report, zero changes are in the approved state as of the load. The design documents report reads it when each Feature names a design document. That is the result you want, so leave it as it is | Check the spelling against the `Type` and `State` columns of the full report. For the approved changes report, read the change status report |
| `Not a record type: <record-type>` | A `--type` is misspelled, or names a type the kit does not keep | Type the name. See [Records](../../Reference/Records.md). |
| `<path> has <entry>, which no export wrote; move it out of the folder` | `output/records` has a file or folder its `manifest.json` leaves out, or a `manifest.json` written by hand or by another program | Move the file or folder away |
| `No settings file: <path>` | The terminal is in another folder than the workspace folder | Change to the workspace folder |
| `No record store: <path>; run cm record create` | The workspace folder lacks `record.db`, the store | Run `cm record create`, then the loads |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check` | The warehouse's tables differ from the plan, or still have an index the plan replaces, such as the identity index of a warehouse built before the `network` column | Run the check, then build what it lists. See [Warehouse](../../Configuration/Warehouse.md). |
| A line naming a CM table, then `the plan is not ready, run cm warehouse tables plan` | The CM database lacks a CM table that a dimension reads | Have the CMDB module build its tables, then plan again |
| `No manifest: <records-folder>/manifest.json` | The folder is not a record export | Give the folder `cm record export` wrote, or the one `cm transfer receive` checked |
| `manifest.json: not JSON`, or `manifest.json: not the manifest of a record export` | The folder's `manifest.json` is another file | Give the folder `cm record export` wrote |
| `manifest.json lists no <record-type>; export it with cm record export --type <record-type>` | The export left out a record type the load reads | Export again. See Warehouse for the command. |
| `<file>: the manifest lists it and the folder lacks it` | A file was left behind when the folder was copied | Copy the whole folder |
| `<file>: its size differs from the manifest`, or `its hash differs from the manifest` | The file changed after the export, as when a spreadsheet saved it | Export again. Open the files read-only |
| `<file>: has` a count `rows and the manifest states` another | The file changed after the export | Export again |
| `<file>: lacks the field <field>` | The export came from a kit that writes other fields | Install the same version of the kit on both networks |
| `<file>: <field> <value> is not a whole number`, `is not a time`, or `is not a day` | A value in the export is not of its field's kind | Correct the record, export again, and load again |
| The first line of a statement, then the server's reason | The server refused a statement, and the load left each row as it was | Read the reason. For a missing right, grant it to the sign-in on the server |
| `Cannot reach <cm-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_PASSWORD is not set`, or the same with `<warehouse-database>` | The settings sign in with a SQL login, and this terminal's `CM_WAREHOUSE_PASSWORD` variable is unset | Set the password. See Warehouse Settings on [Warehouse](../../Configuration/Warehouse.md). |
| `Cannot reach <cm-database> on <sql-server>:<sql-port>:`, or the same with `<warehouse-database>`, then the server's reason, other than the line above | The server is down or blocked, the database is absent, or the server refused the sign-in | Check the server's name and port in the settings file, and the password variable |
