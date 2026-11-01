# Produce The Trace Reports Of A Release

Produce the trace reports of a release from what ATC found in the release's build. The configuration management lead does this after the release is tagged and its build has stored an ATC run. The integration test leader reads the test trace, and the requirements developer reads the parents report. [ATC](../Concepts/ATC.md) explains where the traces come from, and [Reports](../Reference/Reports.md) explains the columns. [Use ATC With The Kit](Use-ATC-With-The-Kit.md) covers the evidence store, which this page builds on.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section, and the `atc` section with its `evidence_store` line. [Use ATC With The Kit](Use-ATC-With-The-Kit.md) covers that line.
- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names, for the loads and for the list of fields under Find The Requirement Field. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable. The collect and the report commands read no server and need no token.
- The release's tag on the server, as [Tag A Release](Tag-A-Release.md) shows.
- A build of the integration branch, on the commit the tag marks, that ran ATC and stored its run. The build of a pull request does not count, since it examined the merge and not the branch.
- The work item field your team names a work item's requirements in, by its reference name on the server.
- The folders your build agents check the repository out to. The pipeline engineer knows them.
- The specifications your requirements trace to, and the text a parent starts with in ATC's requirement files for each, from the requirements developer, who keeps the requirement files. Ask too whether a parent that is itself a requirement, such as a system requirement written `spec110-3-2-1`, is a paragraph of the specification; Decide The Specifications says what hangs on the answer.

The reports read these lines of the settings file. The first steps find each value and add the lines of the `atc` section. [Settings File](../Reference/Settings-File.md) has the form of each line.

| Line | What it feeds | Without the line |
| --- | --- | --- |
| `evidence_store`, in the `atc` section | The collect, which loads the runs each report reads | The collect stops with `Settings file names no atc.evidence_store`, and no report has a run to read |
| `requirement_field`, in the `atc` section | The `Requirement` column of the requirements trace. In the matrix, the `Requirement trace` column, and the cells the kit works out from a change's requirements, from `Specification trace` to `Verification method` | You can leave it out. The requirements trace then has blank `Requirement` cells, and its second line ends `The settings file names no atc.requirement_field`. The matrix lists each change under `Changes That Name No Requirement` and exits 1 |
| `sources_folders`, in the `atc` section | The path the store keeps for each source file ATC traced. No column of the reports on this page prints that path | You can leave it out. The store keeps each path as ATC wrote it, with the agent's folder in front, and the collect counts the paths on its `Source paths not made relative` line. The reports read the same |
| The `atc.specifications` section | The parents report, which has a table for each specification. In the matrix, the `Specification trace` column | You can leave it out. The parents report then has no table for a specification, and lists each parent under `Parents That Name No Listed Specification`. The `Specification trace` cells are blank |
| `category_field`, in the `intake` section | The `Category` column of the matrix. The line names an export field that the `intake.fields` section maps, and the conversion keeps the field's value | You can leave it out. The `Category` cells are then blank. They are blank too for a change that came from no converted export |
| `repository`, in the `code` section | `cm status parents` run without a tag, which reads the builds of that repository | That command stops with `Settings file names no code.repository`. The loads under Load The Records need the `code` section too |

## Steps

### Find The Requirement Field

Find the reference name of the requirement field. `<requirement-field>` is the reference name of the field your team names a work item's requirements in, such as `Custom.Requirements`. To find it, list the fields of a work item type. `<work-item-type>` is the type's name as the server shows it, and a name with a space goes in quotation marks, as in `"User Story"`.

Look at the change's type first. That is `Feature`, or `Bug` where your changes include a Bug with no parent. Then look at the types of the work items under a change that your pull requests link, such as `User Story`, `Task`, and `Bug`. The kit reads the field on the change and on each work item under it that a pull request of the release links, so the field can be on any of those types.

PowerShell:

```powershell
cm record fields <work-item-type>
```

Bash:

```bash
cm record fields <work-item-type>
```

The kit prints a row for each field of the type, with the field's name as a person sees it under `Field` and its reference name under `Reference name`. A type has many fields, so print only the rows that have a word of your field's name. `<text>` is that word, such as `Requirement`.

PowerShell:

```powershell
cm record fields <work-item-type> | Select-String <text>
```

Bash:

```bash
cm record fields <work-item-type> | grep -i <text>
```

The kit prints the rows that have the word, whatever its capitals. The field is there when a row has your field's name in the first column. The text beside it in the second column is the value for the `requirement_field` line. A type that prints no such row lacks the field. Where no type has it, ask the project administrator which field your team uses.

On a work item, the field's value is the requirements as ATC spells them, divided by commas or semicolons. Capitals make no difference.

### Find The Sources Folders

Find the folders the build agents check the repository out to. `<sources-folder>` is such a folder. ATC writes a source file's path as it was on the agent, and the kit keeps the part below this folder. Give one folder for each agent that runs ATC, each in quotation marks, with commas between them.

Write the folder of a Windows agent with forward slashes, as in `"C:/agent/_work/1/s"`, or with its backslashes in single quotation marks, as in `'C:\agent\_work\1\s'`. The kit reads a backslash and a forward slash as the same divider, in the folder and in the path ATC wrote, so either way fits a path ATC wrote with backslashes. Capitals count. Write the drive letter and each folder name with the capitals ATC wrote.

To see the paths as ATC wrote them, list them from the runs in the evidence store. `<evidence-store>` is the folder the `evidence_store` line names, which is `atc-evidence` for a store in the workspace folder.

PowerShell:

```powershell
Get-ChildItem -Recurse <evidence-store> -Filter *implementation*.export.json | Select-String '"source_path": ".+"' | ForEach-Object { $_.Line.Trim() } | Sort-Object -Unique
```

Bash:

```bash
grep -rhE --include='*implementation*.export.json' '"source_path": ".+"' <evidence-store> | sort -u
```

The command prints a line for each source file's path in the stored runs, such as `"source_path": "/project/source_code/View.cs",`. A line ends with a comma, as it does in ATC's file, and Bash prints it with the spaces ATC's file has in front of it. The folder to give is the front part of a path, down to the top folder of the repository. A Windows path has each backslash twice in these lines, and you write it once in the settings file. The kit prints no list of the folder each path fits. The collect's `Source paths not made relative` line counts the paths that fit no folder, as Collect The ATC Runs shows.

The command shows the paths of the agents that have a stored run. An agent whose first build is not stored prints no line here. Ask the pipeline engineer for the folder that agent checks the repository out to, and add it to the `sources_folders` line with the others. After that agent's first run is collected, read the `Source paths not made relative` line of the run's block. A count of 0 means the folder fits. Where the count is above 0, list the paths again, correct the line, and read the stored runs again, as Read The Stored Runs Again shows.

### Decide The Specifications

Decide the specifications and their prefixes with the requirements developer.

`<specification>` is the name of a specification, as you want it in the reports. `<prefix>` is the text a parent in that specification starts with in ATC's requirement files. A parent written `spec110-3-2-1` has the prefix `spec110` and the paragraph `3-2-1`. Give a line for each specification, and both prefixes where a specification is written two ways. A parent that fits a prefix goes on that specification's table, also where the parent is itself a requirement of the run. A parent that fits none goes on the table of parents that name no listed specification, with `yes` under `Parent is a requirement` where it is one. So for a system requirement written `spec110-3-2-1`, the requirements developer decides whether it is a paragraph of the specification, and you give its prefix only where it is.

The `Category` column of the matrix reads one more line, the `category_field` line of the `intake` section. It is for a workspace that converts change request exports, and [Convert A Change Request Export](Convert-A-Change-Request-Export.md) shows the line where it adds the `intake` sections. The block under Add The Lines To The Settings File leaves it out.

### Add The Lines To The Settings File

Open `settings.toml` in a text editor and add the lines.

PowerShell:

```powershell
notepad settings.toml
```

Bash:

```bash
nano settings.toml
```

The editor opens the file. Any text editor does, and these two are on most computers.

The file has the `[atc]` line already, with the `evidence_store` line under it, from [Use ATC With The Kit](Use-ATC-With-The-Kit.md). Leave both as they are. A section's name is in the file once, and the kit refuses a file that has `[atc]` twice. Put the `requirement_field` line and the `sources_folders` line of this block under the `evidence_store` line, and leave out a line the section has already, since the kit refuses a file that gives a line twice. Put the `[atc.specifications]` line and its lines after the last line of the `atc` section, then save the file. [Settings File](../Reference/Settings-File.md) shows the whole section under ATC Section.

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

Bash:

```bash
cat settings.toml
```

The command prints the file. Where a line in square brackets comes after the `[atc]` line, use the editor, since lines added at the end would join that later section. Otherwise add the lines, with your own values in place of the ones in angle brackets.

PowerShell:

```powershell
@'

requirement_field = "<requirement-field>"
sources_folders = ["<sources-folder>"]

[atc.specifications]
"<specification>" = ["<prefix>"]
'@ | Add-Content -Encoding UTF8 settings.toml
```

Bash:

```bash
cat >> settings.toml <<'EOF'

requirement_field = "<requirement-field>"
sources_folders = ["<sources-folder>"]

[atc.specifications]
"<specification>" = ["<prefix>"]
EOF
```

The command prints no line, and the file ends with the lines of the block. The empty first line of the block starts the added lines on a line of their own where the file's last line has no line end. In PowerShell the line `'@` has to start at the left edge, with no space before it.

In Windows PowerShell use `Add-Content -Encoding UTF8` and not `>>` or `Out-File -Append`. Those two add the lines in another encoding, and the kit then refuses the file as not valid TOML. [Set Up The Settings File](Set-Up-The-Settings-File.md) says the same of the command that writes the file.

### Load The Records

Load the work items, the commits and pull requests, and the tags.

PowerShell:

```powershell
cm record load work-items
```

Bash:

```bash
cm record load work-items
```

PowerShell:

```powershell
cm record load code
```

Bash:

```bash
cm record load code
```

PowerShell:

```powershell
cm record load tags
```

Bash:

```bash
cm record load tags
```

The kit prints a load report after each. The work item load reads the requirement field with the work items. Its `Read` line then ends with `work_item_field` and the count of field values the server returned, and its `New` line ends with the count of those values the store lacked. A `work_item_field` count of 0 on the `Read` line means no work item has the field filled in, or the `requirement_field` line names another field. [Record Store](../Concepts/Record-Store.md) gives these loads and the collect as one sequence under Record Update.

### Collect The ATC Runs

Collect ATC's runs and their evidence.

PowerShell:

```powershell
cm pipeline collect
```

Bash:

```bash
cm pipeline collect
```

For each run it loads, the kit prints a block that starts `Evidence of`, then the run's folder. The `Written` line counts the rows of each kind. Look at these lines of the block for the release's build.

| Line | Reading |
| --- | --- |
| `Parents that name no listed specification` | The count of parents that fit no prefix you gave. A parent that is another requirement is counted there too, so the count is seldom 0 |
| `Requirements that name no parent` | The count of requirements with no parent at all |
| `Source paths not made relative` | 0 when your `sources_folders` line fits the agent that ran the build |

Where the first lines read `Read: 0`, the evidence store has no run record, so check the `evidence_store` line.

### Read The Stored Runs Again

Where the store had runs before you set `sources_folders` or the specifications, or you changed those lines since, read the stored runs again. A collect reads a run's evidence once, so without a reread a run the store has keeps the rows of its first collect.

PowerShell:

```powershell
cm pipeline collect --reload
```

Bash:

```bash
cm pipeline collect --reload
```

The report has the line `Read again`, with the count of stored runs whose evidence the kit read again, and an `Evidence of` block for each. The kit replaces the evidence rows of a run with the rows it read, and the run records, the work items, and the other loads stay as they are. Add `--dry-run` to see the counts with the store unchanged. The work item load reads the `requirement_field` line, so after a change to that line run `cm record load work-items` again.

### List The Requirements With No Code

List the requirements the release leaves with no code. `<tag>` is the release's tag.

PowerShell:

```powershell
cm status unimplemented <tag>
```

Bash:

```bash
cm status unimplemented <tag>
```

The first line reads `As of`, then a time. The second names the builds the report read and counts the requirements. Under it is the table, then a line that reads `File:` with the path of the CSV file.

### Print The Test Trace

PowerShell:

```powershell
cm status test-trace <tag>
```

Bash:

```bash
cm status test-trace <tag>
```

The kit prints its tables, each with its file. The first gives each requirement its state, `verified`, `failing`, or `unverified`, with a row for each of its tests. It lists each requirement the release's build has, whether or not a change of the release names it. [Reports](../Reference/Reports.md) explains the columns under Test Trace, with the values ATC writes in them, such as `HLR` and `RBUT`.

A build whose run reads `passed` in the run list can have requirements that read `failing` or `unverified` here. [ATC](../Concepts/ATC.md) explains why under Run Result.

### Print The Requirements Trace

PowerShell:

```powershell
cm status requirements-trace <tag>
```

Bash:

```bash
cm status requirements-trace <tag>
```

The second line starts with the tag, then `since` and the release before it. The kit lists the changes the release adds to that earlier release. It reads `since the start` for a release with no earlier tag in its history, which is compared with the start of the repository. [Releases](../Concepts/Releases.md) explains how the kit finds the earlier release.

The table has a row for each change the release installs and each requirement the change names. A requirement reads as ATC spells it. One that reads as the work item spells it is a requirement no collected run has. The second line names any part of the trace that has no row for the release.

### Print The Traceability Matrix

PowerShell:

```powershell
cm status matrix <tag>
```

Bash:

```bash
cm status matrix <tag>
```

The matrix has one row for a change. Under it are its lists, each with its file. `Requirements With No Test Case` lists the requirements a change of the release names and no others. The test trace lists each requirement of the build, so it can show more requirements with no test than this list has rows. The `Change request` cell has a number where the change came from a converted export, as [Convert A Change Request Export](Convert-A-Change-Request-Export.md) shows. The `Category` cell has a value where the `intake` section of the settings file has the `category_field` line, which [Settings File](../Reference/Settings-File.md) explains.

The command exits 1 while one of its lists has a row. Matrix Lists says who gets a row of each list and what that person does.

### Print The Parent Paragraphs

Print each requirement's parent paragraph, as the release's build has it.

PowerShell:

```powershell
cm status parents <tag>
```

Bash:

```bash
cm status parents <tag>
```

The second line starts with the tag and names the run the report read, which is the run of the release's build. The kit prints a table for each specification, then the requirements that lack a parent paragraph, then the parents that name no listed specification. Each table has its file, and the file's name has the tag in it.

The last table has a row for each parent that fits no prefix in the settings file, with its requirement. The `Parent is a requirement` column reads `yes` where the parent is another requirement of the same build. Such a requirement traces up to a requirement, and it belongs on no specification's table. A blank there means the parent is written with a prefix the settings file lacks, or names a requirement the build does not have.

Without the tag, `cm status parents` reads the run of the highest build number among the builds of a branch of your repository. Use it to see where the branch stands between releases.

The command exits 1 while the table `Requirements Lacking A Parent Paragraph` has a row. Send that table's file to the requirements developer, who keeps the requirement files. Requirements Lacking A Parent says what the requirements developer does about each row, and which rows stay.

### Check The Requirement Changes

Load the files each commit changed, then check the release's requirement changes against its change requests. The customer's requirements process has a change request written for each requirement change, one to one. A change request is a requirement of its own in the repository, which its conversion writes and names by the change request's number. The check finds a requirement file the release changed with no change request, and a change request the release installs whose requirement is not in the release's run.

PowerShell:

```powershell
cm record load files
```

Bash:

```bash
cm record load files
```

PowerShell:

```powershell
cm status requirement-changes <tag>
```

Bash:

```bash
cm status requirement-changes <tag>
```

The load prints its report, with `commit_scan` and `commit_file` on its `New` line. The second line of the check starts with the tag and counts the requirement files the release changed, the files changed under no change request, the change requests the release installs, and those not in the run. The kit prints the table `Requirement Files Changed`, then the table `Change Requests Of The Release`, each with its file. [Reports](../Reference/Reports.md) explains the columns under Requirement Changes.

The command exits 1 while a file reads `no change request` or a change request reads `not in the run`. Requirement Changes says who gets each row.

## Check

The folder `output/reports` in the workspace folder has a CSV file for each table. A file's name starts with `status-` and the report's name, and ends with the time of the run. Each file's last column, `As of`, gives the time the report describes.

| Command | Exits 0 when | Exits 1 when |
| --- | --- | --- |
| `cm status unimplemented <tag>` | Each requirement has code | A requirement is listed, or no build of the release is loaded |
| `cm status test-trace <tag>` | Each requirement reads `verified` | A requirement reads `failing` or `unverified`, or no build of the release is loaded |
| `cm status requirements-trace <tag>` | The release installs a change | The release installs none |
| `cm status matrix <tag>` | Its lists are empty | A list has a row |
| `cm status parents <tag>` | No requirement is listed as lacking a parent paragraph | A requirement is listed there, no build of the release is loaded, or the run has no requirements |
| `cm status requirement-changes <tag>` | Each file changed under a change request, and each change request reads `in the run` | A file reads `no change request`, a change request reads `not in the run`, a commit of the release is not scanned, or no build of the release is loaded |

To check a report against ATC, open the same run's folder in the evidence store. ATC's own reports are in the `reports` folder under it. The requirements under Unimplemented Requirements in ATC's implementation report are the rows of the unimplemented report. The test cases its verification report gives for a requirement are that requirement's rows in the test trace.

Each command exits 2, with a message, when it cannot report. The Failures table has the messages.

A test with no result reads `UNSPECIFIED` or blank in the `Result` column, as ATC wrote it, and makes its requirement `failing`. That is a build that ran ATC and gave it no test results. [ATC](../Concepts/ATC.md) says under Run Result who corrects that build and how.

## Empty Specification Table

A specification's table in the parents report reads `(no rows)` when no parent in the run fits a prefix you gave for that specification. The report's last table, `Parents That Name No Listed Specification`, shows which of these causes it is.

| Last table | Cause | Fix |
| --- | --- | --- |
| It has a row with a blank under `Parent is a requirement`, and the parent is a paragraph of this specification | The paragraph is written with a prefix the settings file lacks | Add the prefix to the specification's line. In a parent written `spec110-3-2-1`, the prefix is the text in front of the paragraph, `spec110` |
| Each row reads `yes` under `Parent is a requirement` | Each parent is another requirement, and none fits a prefix you gave | Ask the requirements developer whether such a parent, as `spec110-3-2-1` at level `SYSTEM`, is a paragraph of the specification. Where it is, add its prefix to the specification's line, and the parent moves to the specification's table. Otherwise leave the prefixes as they are |
| `(no rows)` | Each parent the build names fits a prefix of another specification, or no requirement names a parent | Leave the prefixes as they are, and ask the requirements developer the same question |

After a change to the `atc.specifications` section, read the stored runs again with `cm pipeline collect --reload`, as the steps show, then print the parents report again.

The count of rows in the last table is the figure on the line `Parents that name no listed specification` in the collect's block for the same run.

A requirement names its parent on the `Trace Parent` line under `Relations` in its requirement file, which the requirements developer keeps in the repository. [ATC Artifacts](../Reference/ATC-Artifacts.md) shows a requirement file under Requirements.

## Requirements Lacking A Parent

The table `Requirements Lacking A Parent Paragraph` of the parents report lists a requirement below the system level that names no paragraph of a specification and no other parent. A row is a question for the requirements developer, who keeps the requirement files in the repository. The settings file stays as it is.

| Reason in the row | What the requirements developer does |
| --- | --- |
| `names <specification> and no paragraph` | Writes the paragraph after the prefix on the requirement's `Trace Parent` line |
| `states no parent` | Decides whether the requirement has a parent. Where it has one, the requirements developer adds the `Trace Parent` line. Where it has none by decision, it is a derived requirement, and the requirements developer records that in the requirement file, with `Derived` in the heading and the reason on the `Derived Rationale` line |

A corrected requirement leaves the table once a build that has the corrected file has stored its run and you have collected it. The report of a release reads the build of the commit the tag marks, so a correction made after the tag shows in `cm status parents` without the tag, and in the report of the next release.

A derived requirement stays in the table with `states no parent`, since the kit lists each requirement that names no parent. The command exits 1 on each run for it. Ask the requirements developer to confirm that each row that stays in the table is a requirement recorded as derived. [ATC Artifacts](../Reference/ATC-Artifacts.md) shows a derived requirement under Requirements.

## Matrix Lists

The traceability matrix exits 1 while a list under it has a row. A row of `Requirements With No Test Case` or of `Changes That Name No Requirement` goes to the developer who did the change in the row's `Change` column. That developer wrote the change's requirements and tests in the repository, as [Write The ATC Files For A Change](Write-The-ATC-Files-For-A-Change.md) shows. Send the list's file, and print the matrix again after the work is done.

| List | Cause of a row | What the developer does | The row leaves when |
| --- | --- | --- | --- |
| `Requirements With No Test Case` | No test case names the requirement, in the collected run stored last among the runs that have the requirement | Writes a test case that names the requirement, with its test procedure, and brings both in by a pull request | A build that has the test case has stored its run, and you have collected it |
| `Requirements With No Test Case`, for a requirement the test trace has no row for | The work item's field names a requirement the release's build does not have. The name is mistyped in the field, or the requirement's file has not reached a build | Corrects the name in the field on the server, or brings the requirement file in by a pull request | You have run `cm record load work-items` after a corrected field, or collected the run of a build that has the file |
| `Changes That Name No Requirement` | The requirement field is empty on the change and on each work item under it that a pull request of the release links | Fills in the field on the server with the requirements the change implements, as ATC spells them, divided by commas or semicolons | You have run `cm record load work-items` |

The list `Changes With No Completed Pull Request` reads `(no rows)` for a release. The kit finds a release's changes through their completed pull requests, so each change in the matrix has one.

Some rows stay, and the command exits 1 on each run for them.

| Row that stays | Reason |
| --- | --- |
| A requirement with no test case of its own that is tested through the requirements beneath it | The list counts the test cases that name the requirement itself. A high level requirement whose tests name its low level requirements has a row |
| A requirement verified by hand and by no test case | The list counts test cases. A demonstration, an inspection, or an analysis a person recorded is no test case. The `Verification method` cell of the matrix gives the method |
| A change that has no requirement | The list has each change whose work items name none |

Tell the reviewer of the release which rows stay, with the reason for each. The matrix reads the collected run stored last among the runs that have a requirement, from any build. So a test case added after the tag takes its requirement off the list once that build's run is collected.

Where each change is listed under `Changes That Name No Requirement`, the settings file lacks the `requirement_field` line, or the work items were loaded before the line was there. Add the line as Find The Requirement Field shows, then run `cm record load work-items`.

## Requirement Changes

The requirement changes check exits 1 while a file reads `no change request` or a change request reads `not in the run`. Each such row is a question about the release's change control, which you take to the person the table names.

| Row | Cause | Who acts, and what they do |
| --- | --- | --- |
| A file reads `no change request` | A commit that changed the file was pushed without a pull request, or its change is a Bug or a Feature with no change request | You ask the product owner whether the change came under a change request. Where it did, the change request is converted and tied to the Feature, as [Convert A Change Request Export](Convert-A-Change-Request-Export.md) shows. Where it did not, the commit is a finding of the release, which [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) settles |
| A change request reads `not in the run` | The release's build has no requirement of the change request's number | The requirements developer brings the change request's requirement file in, as [Write Requirement Files From A Change Request Export](Write-Requirement-Files-From-A-Change-Request-Export.md) shows |

Two change requests that changed one file both pass, since the check counts change requests.

The table `Change Requests Of The Release` also gives each change request's `Requirement Reference` as the customer's export wrote it, and the parents its requirement names in the run. The conversion writes a parent on the requirement's `Trace Parent` line where the reference names a requirement identifier. A reference such as `New Requirement` names none, and the requirement has no parent. The parents decide no status.

## Untested

- The `Reason` column of the unimplemented report was shown by the kit's tests. No stored run had a requirement with a stated reason.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No build of <tag> has been loaded, so the report lists nothing` | The store has no run of the commit the tag marks on a branch, or that run had no bundle file, or its evidence was refused | Have the build engineer run the pipeline on the integration branch for the tagged commit, then collect again. `cm pipeline runs` lists the runs the store has |
| `No collect load has run; run cm pipeline collect` | The collect has not run | Collect, as in the steps |
| `No tags load has run; run cm record load tags` | The tag load has not run | Run the load, as in the steps |
| `No work-items load has run; run cm record load work-items`, or the same for `code` | The requirements trace and the matrix need the work items and the pull requests | Run the load, as in the steps |
| `No build of a branch of <repository> has been loaded, so the report lists nothing.` | `cm status parents` ran with no tag, and the store has no run of a branch of the `code` section's repository, or each such run had no bundle file or had its evidence refused | Have the build engineer run the pipeline on the integration branch, then collect again. `cm pipeline runs` lists the runs the store has, each with its repository |
| The second line of `cm status parents` ends `has no requirements, so the report lists nothing.` | The run of the highest build number has no requirements export with a record | Ask the pipeline engineer whether ATC read the requirement files in that build. After a build that read them has stored its run, collect again |
| `Environment variable CM_TOKEN is not set`, or the same for the variable the `token_variable` line names | A load, or the list of fields, needs the token in that variable | Set the variable, as [Load The Work Items](Load-The-Work-Items.md) shows |
| The second line of `cm status requirement-changes` names commits `not scanned; run cm record load files` | The files load has not read those commits, so the check cannot tell which files they changed | Run `cm record load files`, then the check. A commit of a branch other than the integration branch, such as a maintenance release's, is not scanned by the load |
| `Tag <tag> is not in the store; run cm record load tags` | The tag was made after the last tags load, or its name is typed another way | Run the load, and check the name against `cm release list` |
| The `Requirement` cells are blank and the second line ends `The settings file names no atc.requirement_field` | The settings file lacks the line | Add the line, then load the work items again |
| The `Requirement` cells are blank for a change you know has requirements | The field is empty on the change's work items, or the work items were loaded before the line was added | Fill the field on the server, then load the work items again |
| `Refused:` names a run in the collect's report | The run's evidence could not be loaded, and the line gives the reason | Look the reason up under ATC Collection Report on [Reports](../Reference/Reports.md), and take it to the pipeline engineer |
| A specification's table reads `(no rows)` | No parent in the run starts with the specification's prefix. The prefix is written another way in the requirement files, or the build's requirements name no paragraph of that specification | Tell the two apart from the report's last table, as Empty Specification Table shows |
| The reports are as before after you changed `sources_folders` or the specifications | The store has the rows of each run's first collect | Run `cm pipeline collect --reload`, as the steps show |
| `is not valid TOML: Cannot declare`, then `atc` and `twice` | The file has the `[atc]` line twice | Open the file, move the lines under the second `[atc]` line up under the first, and delete the second `[atc]` line |
| The collect's `Source paths not made relative` line stays above 0 after a reload | A path ATC wrote fits no folder on the `sources_folders` line. A folder is written with other capitals than ATC wrote, or an agent's folder is missing from the list | List the paths as ATC wrote them, as Find The Sources Folders shows, and correct the line. Then reload |
| `Settings file atc.sources_folders has to be a list in square brackets`, or the same for a line of `atc.specifications` | The line has one value with no brackets | Write the value in square brackets |
| `Settings file has no line`, then another section's name and `requirement_field`, or `Settings file manual.sources_folders has to be text in quotation marks`, or the same for another section's name | The lines were added at the end of a file whose last section is not `[atc]`, so they joined that section, which prints one message or the other | Open the file in a text editor and move the `requirement_field` and `sources_folders` lines up under the `evidence_store` line |
| `is not valid TOML: Cannot overwrite a value`, then a line number | The `atc` section has the `requirement_field` line or the `sources_folders` line twice, since the block's line was added under a section that had it | Open the file in a text editor and delete the added copy of the line |
| `is not valid TOML: Invalid statement`, then a line number at the end of the file | The lines were added with `>>` or `Out-File -Append` in Windows PowerShell, which write them in another encoding | Open the file in a text editor, delete what was added at its end, and save the file as UTF-8. Then add the lines with the command under Add The Lines To The Settings File |
