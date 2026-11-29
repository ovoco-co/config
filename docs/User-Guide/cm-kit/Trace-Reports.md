# Trace Reports

Produce the trace reports of a release from what ATC found in the release's build. The configuration management lead does this after the release is tagged and its build stored an ATC run. The integration test leader reads the test trace, and the requirements developer reads the parents report. ATC Runs on [Change Control](Change-Control.md) explains where the traces come from, and [Reports](../../Reference/Reports.md) explains the columns. ATC Runs on [Change Control](Change-Control.md) covers the evidence store, which this page builds on.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).
- A personal access token with the scopes Work Items (Read) and Code (Read), kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives, for the loads and for the list of fields under Requirement Field. Work Item Load on [Records](Records.md) shows how to set the variable. The collect and the report commands read their records from the workspace's store. In the app's workspace, they need a token with Code (Read), to read the repositories' settings. With a single settings file, they read the store alone, and the token serves the loads only.
- The release's tag on the server. See Release Tag on [Releases](Releases.md).
- A build of the integration branch, on the commit the tag marks, that ran ATC and stored its run. The build of a pull request does not count, since it examined the merge and not the branch.
- The work item field your team names a work item's requirements in, by its reference name on the server.
- The folders your build agents check the repository out to. The pipeline engineer knows them.
- The specifications your requirements trace to, and the text a parent starts with in ATC's requirement files for each, from the requirements developer, who keeps the requirement files. Ask too whether a parent that is itself a requirement, such as a system requirement written `spec110-3-2-1`, is a paragraph of the specification. Specifications says what hangs on the answer.

## Report Settings

### Requirement Field

Find the reference name of the requirement field. `<requirement-field>` is the reference name of the field your team names a work item's requirements in, such as `Custom.Requirements`. To find it, list the fields of a work item type. `<work-item-type>` is the type's name as the server shows it, and a name with a space goes in quotation marks, as in `"User Story"`.

Look at the change's type first. That is `Feature`, or `Bug` where your changes include a Bug whose Parent field is blank. Then look at the types of the work items under a change that your pull requests link, such as `User Story`, `Task`, and `Bug`. The kit reads the field on the change and on each work item under it that a pull request of the release links, so the field can be on any of those types.

PowerShell:

```powershell
cm record fields <work-item-type>
```

Git Bash:

```bash
cm record fields <work-item-type>
```

The kit shows a row for each field of the type, with the field's name as a person sees it under `Field` and its reference name under `Reference name`. A type has many fields, so show only the rows that have a word of your field's name. `<text>` is that word, such as `Requirement`.

PowerShell:

```powershell
cm record fields <work-item-type> | Select-String <text>
```

Git Bash:

```bash
cm record fields <work-item-type> | grep -i <text>
```

The kit shows the rows that have the word, whatever its capitals. The field is there when a row has your field's name in the first column. The text beside it in the second column is the value for the `requirement_field` line. A type that shows such a row has the field. Ask the project administrator which field your team uses when the rows of each type leave out your field's name.

On a work item, the field's value is the requirements as ATC spells them, divided by commas or semicolons. The kit matches the name in any mix of capitals.

### Sources Folders

Find the folders the build agents check the repository out to. `<sources-folder>` is such a folder. ATC writes a source file's path as it was on the agent, and the kit keeps the part below this folder. Give one folder for each agent that runs ATC, each in quotation marks, with commas between them.

Write the folder of a Windows agent with forward slashes, as in `"C:/agent/_work/1/s"`, or with its backslashes in single quotation marks, as in `'C:\agent\_work\1\s'`. The kit reads a backslash and a forward slash as the same divider, in the folder and in the path ATC wrote, so either way fits a path ATC wrote with backslashes. Capitals count. Write the drive letter and each folder name with the capitals ATC wrote.

To see the paths as ATC wrote them, list them from the runs in the evidence store. `<evidence-store>` is the folder the `evidence_store` line names, which is `atc-evidence` for a store in the workspace folder.

PowerShell:

```powershell
Get-ChildItem -Recurse <evidence-store> -Filter *implementation*.export.json | Select-String '"source_path": ".+"' | ForEach-Object { $_.Line.Trim() } | Sort-Object -Unique
```

Git Bash:

```bash
grep -rhE --include='*implementation*.export.json' '"source_path": ".+"' <evidence-store> | sort -u
```

The command shows a line for each source file's path in the stored runs, such as `"source_path": "/project/source_code/View.cs",`. A line ends with a comma, as it does in ATC's file, and Bash shows it with the spaces ATC's file has in front of it. The folder to give is the front part of a path, down to the top folder of the repository. A Windows path has each backslash twice in these lines, and you write it once in the settings file. Match each path to its folder by eye, from the front part of the path. The collect's `Source paths not made relative` line counts the paths the kit keeps as ATC wrote them, since each starts with another folder than the line names.

The command shows the paths of the agents that have a stored run. An agent appears in the list once its first build is stored. Ask the pipeline engineer for the folder that agent checks the repository out to, and add it to the `sources_folders` line with the others. After that agent's first run is collected, read the `Source paths not made relative` line of the run's block. A count of 0 means the folder fits. Where the count is above 0, list the paths again, correct the line, and read the stored runs again.

### Specifications

Decide the specifications and their prefixes with the requirements developer.

`<specification>` is the name of a specification, as you want it in the reports. `<prefix>` is the text a parent in that specification starts with in ATC's requirement files. A parent written `spec110-3-2-1` has the prefix `spec110` and the paragraph `3-2-1`. Give a line for each specification, and both prefixes where a specification is written two ways. A parent that fits a prefix goes on that specification's table, also where the parent is itself a requirement of the run. A parent outside every prefix goes on the table `Parents That Name No Listed Specification`, with `yes` under `Parent is a requirement` where it is one. So for a system requirement written `spec110-3-2-1`, the requirements developer decides whether it is a paragraph of the specification, and you give its prefix only where it is.

The `Category` column of the matrix reads one more line, the `category_field` line of the `intake` section. It is for a workspace that converts change request exports, and Change Request Export on [Change Requests](Change-Requests.md) shows the line where it adds the `intake` sections. The block of this page leaves it out.

### Settings File Lines

Open `settings.toml` in a text editor and add the lines.

PowerShell:

```powershell
notepad settings.toml
```

Git Bash:

```bash
nano settings.toml
```

The editor opens the file. Any text editor does, and these two are on most computers.

The file has the `[atc]` line already, with the `evidence_store` line under it, from ATC Runs on [Change Control](Change-Control.md). Leave both as they are. A section's name is in the file once, and the kit refuses a file that has `[atc]` twice. Put the `requirement_field` line and the `sources_folders` line of this block under the `evidence_store` line, and leave out a line the section has already, since the kit refuses a file that gives a line twice. Put the `[atc.specifications]` line and its lines after the last line of the `atc` section, then save the file. [Settings File](../../Reference/Settings-File.md) shows the whole section under ATC Section.

```toml
requirement_field = "<requirement-field>"
sources_folders = ["<sources-folder>"]

[atc.specifications]
"<specification>" = ["<prefix>"]
```

With the values in hand, you can add the lines with a command in place of the editor. The command puts the lines at the end of the file. That fits a file whose last section is `[atc]`, as it is where the `atc` section was the last thing added to the file. Print the file to see.

PowerShell:

```powershell
Get-Content settings.toml
```

Git Bash:

```bash
cat settings.toml
```

The command shows the file. Where a line in square brackets comes after the `[atc]` line, use the editor, since lines added at the end would join that later section. Otherwise add the lines, with your own values in place of the ones in angle brackets.

PowerShell:

```powershell
@'

requirement_field = "<requirement-field>"
sources_folders = ["<sources-folder>"]

[atc.specifications]
"<specification>" = ["<prefix>"]
'@ | Add-Content -Encoding UTF8 settings.toml
```

Git Bash:

```bash
cat >> settings.toml <<'EOF'

requirement_field = "<requirement-field>"
sources_folders = ["<sources-folder>"]

[atc.specifications]
"<specification>" = ["<prefix>"]
EOF
```

The next prompt appears when the command ends, and the file ends with the lines of the block. The block's blank first line puts the added lines on a line of their own, for a file whose last line lacks a line end. In PowerShell the line `'@` has to start at the left edge, in the line's first column.

In Windows PowerShell use `Add-Content -Encoding UTF8` and not `>>` or `Out-File -Append`. Those two add the lines in another encoding, and the kit then refuses the file as not valid TOML.

## Reports

### Loads

Load the work items, the commits and pull requests, and the tags.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

PowerShell:

```powershell
cm record load code
```

Git Bash:

```bash
cm record load code
```

PowerShell:

```powershell
cm record load tags
```

Git Bash:

```bash
cm record load tags
```

The kit shows a load report after each. The work item load reads the requirement field with the work items. Its `Read` line then ends with `work_item_field` and the count of field values the server returned, and its `New` line ends with the count of those values the store lacked. A `work_item_field` count of 0 on the `Read` line means the field is blank on each work item the load read, or the `requirement_field` line names another field. Record Store on [Concepts](Concepts.md) gives these loads and the collect as one sequence under Record Update.

### ATC Runs

Collect ATC's runs and their evidence.

PowerShell:

```powershell
cm pipeline collect
```

Git Bash:

```bash
cm pipeline collect
```

For each run it loads, the kit shows a block that starts `Evidence of`, then the run's folder. The `Written` line counts the rows of each kind. Look at these lines of the block for the release's build.

| Line | Reading |
| --- | --- |
| `Parents that name no listed specification` | The count of parents outside every prefix you gave. A parent that is another requirement is counted there too, so the count is seldom 0 |
| `Requirements that name no parent` | The count of requirements whose file leaves out the `Trace Parent` line |
| `Source paths not made relative` | 0 when your `sources_folders` line fits the agent that ran the build |

`Read: 0` on the first lines means the kit found zero run records in the folder the `evidence_store` line names, so check that line.

### Stored Runs Read Again

Where the store had runs before you set `sources_folders` or the specifications, or you changed those lines since, read the stored runs again. A collect reads a run's evidence once, so a run the store has keeps the rows of its first collect until you read it again.

PowerShell:

```powershell
cm pipeline collect --reload
```

Git Bash:

```bash
cm pipeline collect --reload
```

The report has the line `Read again`, with the count of stored runs whose evidence the kit read again, and an `Evidence of` block for each. The kit replaces the evidence rows of a run with the rows it read, and the run records, the work items, and the other loads stay as they are. Add `--dry-run` to see the counts with the store unchanged. The work item load reads the `requirement_field` line, so after a change to that line run `cm record load work-items` again.

### Requirements With No Code

List the requirements ATC traced to zero source files in the release's build. `<tag>` is the release's tag.

PowerShell:

```powershell
cm status unimplemented <tag>
```

Git Bash:

```bash
cm status unimplemented <tag>
```

The first line reads `As of`, then a time. The second names the builds the report read and counts the requirements. Under it is the table, then a line that reads `File:` with the path of the CSV file.

A requirement whose trace comment gives a justification in place of a function is not listed. ATC writes such a trace with the source file it is in, so the kit counts the requirement as having code. The `Reason` column is blank for the runs of ATC 6.13.0. ATC's files give a reason through a trace comment, so a requirement that zero trace comments of the release name has a blank `Reason` too.

### Test Trace

PowerShell:

```powershell
cm status test-trace <tag>
```

Git Bash:

```bash
cm status test-trace <tag>
```

The kit shows its tables, each with its file. The first gives each requirement its state, `verified`, `failing`, or `unverified`, with a row for each of its tests. It lists each requirement the release's build has, whether or not a change of the release names it. [Reports](../../Reference/Reports.md) explains the columns under Test Trace, with the values ATC writes in them, such as `HLR` and `RBUT`.

A build whose run reads `passed` in the run list can have requirements that read `failing` or `unverified` here. ATC Runs on [Change Control](Change-Control.md) explains why under Run Result.

### Requirements Trace

PowerShell:

```powershell
cm status requirements-trace <tag>
```

Git Bash:

```bash
cm status requirements-trace <tag>
```

The second line starts with the tag, then `since` and the release before it. The kit lists the changes the release adds to that release. It reads `since the start` for the first tagged release in its history, which is compared with the start of the repository. Release Kinds on [Concepts](Concepts.md) explains how the kit finds the release before it.

The table has a row for each change the release installs and each requirement the change names. A requirement reads as ATC spells it. One that reads as the work item spells it is a requirement the work item names and the collected runs lack. The second line names each part of the trace that has zero rows for the release.

### Traceability Matrix

PowerShell:

```powershell
cm status matrix <tag>
```

Git Bash:

```bash
cm status matrix <tag>
```

The matrix has one row for a change. Under it are its lists, each with its file. `Requirements With No Test Case` lists only the requirements a change of the release names. The test trace lists each requirement of the build, so it can show more requirements reading `unverified` than this list has rows. The `Change request` cell has a number where the change came from a converted export. See Change Request Export on [Change Requests](Change-Requests.md). The `Category` cell has a value where the `intake` section of the settings file has the `category_field` line, which [Settings File](../../Reference/Settings-File.md) explains.

The command exits 1 while one of its lists has a row. Matrix Lists says who gets a row of each list and what that person does.

### Parent Paragraphs

Print each requirement's parent paragraph, as the release's build has it.

PowerShell:

```powershell
cm status parents <tag>
```

Git Bash:

```bash
cm status parents <tag>
```

The second line starts with the tag and names the run the report read, which is the run of the release's build. The kit shows a table for each specification, then the table `Requirements Lacking A Parent Paragraph`, then the table `Parents That Name No Listed Specification`. Each table has its file, and the file's name has the tag in it.

The last table has a row for each parent outside every prefix in the settings file, with its requirement. The `Parent is a requirement` column reads `yes` where the parent is another requirement of the same build. Such a requirement traces up to a requirement, so it stays on this last table. A blank there means the parent is written with a prefix the settings file lacks, or names a requirement the build does not have.

`cm status parents` with the tag left out reads the run of the highest build number among the builds of a branch of your repository. Use it to see where the branch stands between releases.

The command exits 1 while the table `Requirements Lacking A Parent Paragraph` has a row. Send that table's file to the requirements developer, who keeps the requirement files. Requirements Lacking A Parent says what the requirements developer does about each row, and which rows stay.

### Requirement Changes

Load the files each commit changed, then check the release's requirement changes against its change requests. The customer's requirements process has a change request written for each requirement change, one to one. A change request is a requirement of its own in the repository, which its conversion writes and names by the change request's number. The check finds each requirement file the release changed under a change made outside a change request, and each change request the release installs whose requirement the release's run lacks.

PowerShell:

```powershell
cm record load files
```

Git Bash:

```bash
cm record load files
```

PowerShell:

```powershell
cm status requirement-changes <tag>
```

Git Bash:

```bash
cm status requirement-changes <tag>
```

The load shows its report, with `commit_scan` and `commit_file` on its `New` line. The second line of the check starts with the tag and counts the requirement files the release changed, the files that read `no change request`, the change requests the release installs, and those that read `not in the run`. The kit shows the table `Requirement Files Changed`, then the table `Change Requests Of The Release`, each with its file. [Reports](../../Reference/Reports.md) explains the columns under Requirement Changes.

The command exits 1 while a file reads `no change request` or a change request reads `not in the run`. Requirement Change Rows says who gets each row.

## Report Findings

### Empty Specification Table

A specification's table in the parents report reads `(no rows)` when each parent in the run falls outside the prefixes you gave for that specification. The report's last table, `Parents That Name No Listed Specification`, shows which of these causes it is.

| Last table | Cause | Fix |
| --- | --- | --- |
| It has a row with a blank under `Parent is a requirement`, and the parent is a paragraph of this specification | The paragraph is written with a prefix the settings file lacks | Add the prefix to the specification's line. In a parent written `spec110-3-2-1`, the prefix is the text in front of the paragraph, `spec110` |
| Each row reads `yes` under `Parent is a requirement` | Each parent is another requirement, and each falls outside the prefixes you gave | Ask the requirements developer whether such a parent, as `spec110-3-2-1` at level `SYSTEM`, is a paragraph of the specification. Where it is, add its prefix to the specification's line, and the parent moves to the specification's table. Otherwise leave the prefixes as they are |
| `(no rows)` | Each parent the build names fits a prefix of another specification, or each requirement leaves out the `Trace Parent` line | Leave the prefixes as they are, and ask the requirements developer the same question |

After a change to the `atc.specifications` section, read the stored runs again with `cm pipeline collect --reload`, as the steps show, then show the parents report again.

The count of rows in the last table is the figure on the line `Parents that name no listed specification` in the collect's block for the same run.

A requirement names its parent on the `Trace Parent` line under `Relations` in its requirement file, which the requirements developer keeps in the repository. [ATC Artifacts](../../Reference/ATC-Artifacts.md) shows a requirement file under Requirements.

### Requirements Lacking A Parent

The table `Requirements Lacking A Parent Paragraph` of the parents report lists each requirement below the system level that leaves out its `Trace Parent` line, or gives a specification's prefix there and stops before the paragraph. A row is a question for the requirements developer, who keeps the requirement files in the repository. The settings file stays as it is.

| Reason in the row | What the requirements developer does |
| --- | --- |
| `names <specification> and no paragraph` | Writes the paragraph after the prefix on the requirement's `Trace Parent` line |
| `states no parent` | Decides whether the requirement has a parent. Where it has one, the requirements developer adds the `Trace Parent` line. A requirement the requirements developer decides stands alone is a derived requirement, and the requirements developer records that in the requirement file, with `Derived` in the heading and the reason on the `Derived Rationale` line |

A corrected requirement leaves the table once a build that has the corrected file stored its run and you collected it. The report of a release reads the build of the commit the tag marks, so a correction made after the tag shows in `cm status parents` run with the tag left out, and in the report of the next release.

A derived requirement stays in the table with `states no parent`, since the kit lists each requirement that leaves out its `Trace Parent` line. The command exits 1 on each run for it. Ask the requirements developer to confirm that each row that stays in the table is a requirement recorded as derived. [ATC Artifacts](../../Reference/ATC-Artifacts.md) shows a derived requirement under Requirements.

### Matrix Lists

The traceability matrix exits 1 while a list under it has a row. A row of `Requirements With No Test Case` or of `Changes That Name No Requirement` goes to the developer who did the change in the row's `Change` column. That developer wrote the change's requirements and tests in the repository. See ATC Files on [Development](Development.md). Send the list's file, and show the matrix again after the work is done.

| List | Cause of a row | What the developer does | The row leaves when |
| --- | --- | --- | --- |
| `Requirements With No Test Case` | The collected run stored last among the runs that have the requirement has zero test cases that name it | Writes a test case that names the requirement, with its test procedure, and brings both in by a pull request | A build that has the test case stored its run, and you collected it |
| `Requirements With No Test Case`, for a requirement the test trace leaves out | The work item's field names a requirement the release's build does not have. The name is mistyped in the field, or the requirement's file has not reached a build | Corrects the name in the field on the server, or brings the requirement file in by a pull request | You have run `cm record load work-items` after a corrected field, or collected the run of a build that has the file |
| `Changes That Name No Requirement` | The requirement field is blank on the change and on each work item under it that a pull request of the release links | Fills in the field on the server with the requirements the change implements, as ATC spells them, divided by commas or semicolons | You have run `cm record load work-items` |

The list `Changes With No Completed Pull Request` reads `(no rows)` for a release. The kit finds a release's changes through their completed pull requests, so each change in the matrix has one.

Some rows stay, and the command exits 1 on each run for them.

| Row that stays | Reason |
| --- | --- |
| A requirement tested only through the requirements beneath it | The list counts the test cases that name the requirement itself. A high level requirement whose tests name its low level requirements has a row |
| A requirement verified by hand alone | The list counts test cases. A demonstration, an inspection, or an analysis a person recorded counts apart from the test cases. The `Verification method` cell of the matrix gives the method |
| A change that implements zero requirements | The list has each change whose work items leave the requirement field blank |

Tell the reviewer of the release which rows stay, with the reason for each. The matrix reads the collected run stored last among the runs that have a requirement, from any build. So a test case added after the tag takes its requirement off the list once that build's run is collected.

Where each change is listed under `Changes That Name No Requirement`, the settings file lacks the `requirement_field` line, or the work items were loaded before the line was there. Add the line, then run `cm record load work-items`.

### Requirement Change Rows

The requirement changes check exits 1 while a file reads `no change request` or a change request reads `not in the run`. Each such row is a question about the release's change control, which you take to the person the table names.

| Row | Cause | Who acts, and what they do |
| --- | --- | --- |
| A file reads `no change request` | A commit that changed the file was pushed straight to the branch, outside a pull request, or its change is a Bug or a Feature made by hand on the server, outside the change request conversion | You ask the product owner whether the change came under a change request. Where it did, the change request is converted and tied to the Feature. See Change Request Export on [Change Requests](Change-Requests.md). Where it did not, the commit is a finding of the release, which Acceptance on [Governance](Governance.md) settles |
| A change request reads `not in the run` | The release's build lacks the requirement named by the change request's number | The requirements developer brings the change request's requirement file in. See Requirement Files on [Change Requests](Change-Requests.md). |

Two change requests that changed one file both pass, since the check counts change requests.

The table `Change Requests Of The Release` also gives each change request's `Requirement Reference` as the customer's export wrote it, and the parents its requirement names in the run. The conversion writes a parent on the requirement's `Trace Parent` line where the reference names a requirement identifier. A reference such as `New Requirement` gives a name in place of an identifier, so the conversion leaves the `Trace Parent` line out. The status comes from the files and the run, whatever the parents are.

### Result

The folder `output/reports` in the workspace folder has a CSV file for each table. A file's name starts with `status-` and the report's name, and ends with the time of the run. Each file's last column, `As of`, gives the time the report describes.

| Command | Exits 0 when | Exits 1 when |
| --- | --- | --- |
| `cm status unimplemented <tag>` | Each requirement has code | A requirement is listed, or the kit prints `No build of <tag> has been loaded` |
| `cm status test-trace <tag>` | Each requirement reads `verified` | A requirement reads `failing` or `unverified`, or the kit prints `No build of <tag> has been loaded` |
| `cm status requirements-trace <tag>` | The release installs a change | The second line reads `<tag> installs no change, so no change can be traced.` |
| `cm status matrix <tag>` | Each of its lists reads `(no rows)` | A list has a row |
| `cm status parents <tag>` | The table `Requirements Lacking A Parent Paragraph` reads `(no rows)` | That table has a row, the kit prints `No build of <tag> has been loaded`, or the second line ends `has no requirements, so the report lists nothing.` |
| `cm status requirement-changes <tag>` | Each file changed under a change request, and each change request reads `in the run` | A file reads `no change request`, a change request reads `not in the run`, a commit of the release reads `not scanned`, or the kit prints `No build of <tag> has been loaded` |

To check a report against ATC, open the same run's folder in the evidence store. ATC's own reports are in the `reports` folder under it. The requirements under Unimplemented Requirements in ATC's implementation report are the rows of the unimplemented report. The test cases its verification report gives for a requirement are that requirement's rows in the test trace.

Each command exits 2, with a message, when it cannot report. The Troubleshooting table has the messages.

A test whose result ATC left unset reads `UNSPECIFIED` or blank in the `Result` column, as ATC wrote it, and makes its requirement `failing`. That is a build that ran ATC and gave it zero test results. ATC Runs on [Change Control](Change-Control.md) says under Run Result who corrects that build and how.

## Examples

On the development computer, ATC 6.13.0 ran by hand in the clone of the repository `Proto`, in PowerShell, on a branch that stayed on the computer. Its implementation export gave each requirement a status. A requirement with a trace comment read `POPULATED` with its file, and the high level requirements and the specification paragraphs read `UNPOPULATED` with the file left blank.

A trace for the paragraph `pss-3-2-1` was then added above the first function of `RangeRingView.cs`, with a justification line. The plugin's settings in `atc_config.yaml` gained the line that reads it.

```text
missing_function_justification_regex: ".*/// @MissingFunctionJustification (.*).*"
```

```text
    /// @RequirementSourceStart pss-3-2-1
    /// @MissingFunctionJustification The constant table meets it, and no function computes it.
    /// @RequirementSourceEnd pss-3-2-1
```

ATC accepted the trace. `atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics` wrote the paragraph's record with the file and the justification, and a blank function.

```text
requirement_id status      source_function source_start_line
-------------- ------      --------------- -----------------
pss-3-2-1      POPULATED                                  14
pss-3-2-2      UNPOPULATED                                 0
```

The record's `implementation_file` reads `RangeRingView.cs`, and its `missing_function_justification` has the line's text. The record has a file, so the kit reads `pss-3-2-1` as implemented, and the unimplemented report leaves it out. The branch was then deleted.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No build of <tag> has been loaded, so the report lists nothing` | The store lacks a run of the commit the tag marks on a branch, the run's bundle file was missing, or its evidence was refused | Have the build engineer run the pipeline on the integration branch for the tagged commit, then collect again. `cm pipeline runs` lists the runs the store has |
| `No collect load has run; run cm pipeline collect` | The collect has not run | Collect, as in the steps |
| `No tags load has run; run cm record load tags` | The tag load has not run | Run the load, as in the steps |
| `No work-items load has run; run cm record load work-items`, or the same for `code` | The requirements trace and the matrix need the work items and the pull requests | Run the load, as in the steps |
| `No build of a branch of <repository> has been loaded, so the report lists nothing.` | `cm status parents` ran with the tag left out, and the store lacks a run of a branch of the default repository, or each such run's bundle file was missing or its evidence refused | Have the build engineer run the pipeline on the integration branch, then collect again. `cm pipeline runs` lists the runs the store has, each with its repository |
| The second line of `cm status parents` ends `has no requirements, so the report lists nothing.` | The run of the highest build number lacks a requirements export, or its export has zero records | Ask the pipeline engineer whether ATC read the requirement files in that build. After a build that read them stored its run, collect again |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN`, or the same for the variable the `token_variable` line names | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../../Installation/Tokens.md). |
| The second line of `cm status requirement-changes` names commits `not scanned; run cm record load files` | The files load has not read those commits, so the check cannot tell which files they changed | Run `cm record load files`, then the check. A commit of a branch other than the integration branch, such as a maintenance release's, is not scanned by the load |
| `Tag <tag> is not in the store; run cm record load tags` | The tag was made after the last tags load, or its name is typed another way | Run the load, and check the name against `cm release list` |
| The `Requirement` cells are blank and the second line ends `The settings file names no atc.requirement_field` | The settings file lacks the line | Add the line, then load the work items again |
| The `Requirement` cells are blank for a change you know has requirements | The field is blank on the change's work items, or the work items were loaded before the line was added | Fill the field on the server, then load the work items again |
| `Refused:` names a run in the collect's report | The run's evidence could not be loaded, and the line gives the reason | Look the reason up under ATC Collection Report on [Reports](../../Reference/Reports.md), and take it to the pipeline engineer |
| A specification's table reads `(no rows)` | Each parent in the run starts with another text than the specification's prefix. The prefix is written another way in the requirement files, or the build's requirements trace to the paragraphs of other specifications alone | Tell the two apart from the report's last table. See Empty Specification Table. |
| The reports read as they did before you changed `sources_folders` or the specifications | The store has the rows of each run's first collect | Run `cm pipeline collect --reload`, as the steps show |
| `is not valid TOML: Cannot declare`, then `atc` and `twice` | The file has the `[atc]` line twice | Open the file, move the lines under the second `[atc]` line up under the first, and delete the second `[atc]` line |
| The collect's `Source paths not made relative` line stays above 0 after a reload | A path ATC wrote falls outside each folder on the `sources_folders` line. A folder is written with other capitals than ATC wrote, or an agent's folder is missing from the list | List the paths as ATC wrote them, and correct the line. Then reload |
| `Settings file atc.sources_folders has to be a list in square brackets`, or the same for a line of `atc.specifications` | The line gives one value in quotation marks, outside square brackets | Write the value in square brackets |
| `Settings file has no line`, then another section's name and `requirement_field`, or `Settings file manual.sources_folders has to be text in quotation marks`, or the same for another section's name | The lines were added at the end of a file whose last section is not `[atc]`, so they joined that section, which shows one message or the other | Open the file in a text editor and move the `requirement_field` and `sources_folders` lines up under the `evidence_store` line |
| `is not valid TOML: Cannot overwrite a value`, then a line number | The `atc` section has the `requirement_field` line or the `sources_folders` line twice, since the block's line was added under a section that had it | Open the file in a text editor and delete the added copy of the line |
| `is not valid TOML: Invalid statement`, then a line number at the end of the file | The lines were added with `>>` or `Out-File -Append` in Windows PowerShell, which write them in another encoding | Open the file in a text editor, delete what was added at its end, and save the file as UTF-8. Then add the lines with the command of this page |
