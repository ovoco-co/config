# Check A Branch Before Integration Testing

List the commits on the integration branch with the change behind each one and whether that change is approved. The configuration management lead or an analyst does this before an integration test build. The lead gives the result to the integration test leader, and an analyst who ran it gives the result to the lead. See Analyst on [Role Guide](../Overviews/Role-Guide.md). [Change](../Overviews/Change.md) explains how a commit is tied to a change.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Workspaces](../Administration/Workspaces.md) says what a terminal you open later needs. The settings file has the `code` section. [Workspace Start](../Administration/Workspace-Start.md) covers them.
- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable.

## Steps

### Load The Work Items

Load the work items, so the store has the changes and their approvals as they stand. [Load The Work Items](Load-The-Work-Items.md) gives this same load, and where it ran before this check in the same session, this step is done.

PowerShell:

```powershell
cm record load work-items
```

Bash:

```bash
cm record load work-items
```

The kit prints the load report. A second run on an unchanged server prints `New: work_item 0, work_item_state 0`.

### Load The Code

Load the commits on the integration branch and the pull requests into it. One run serves the audit and the status reports you run in the same session as well.

PowerShell:

```powershell
cm record load code
```

Bash:

```bash
cm record load code
```

The kit prints the load report. Its `Read` line counts the commits and the pull requests the server returned, and its `New` line counts the rows written. Where the settings file names another repository under `code.repositories`, the `Read` line counts each repository apart. [Reports](../Reference/Reports.md) explains each figure of the line under Load Report, among them the `converted_commit` figure of a branch with a recorded control commit.

Then load the files each commit altered, which `cm change show` lists under `Files:`.

PowerShell:

```powershell
cm record load files
```

Bash:

```bash
cm record load files
```

The kit prints the load report. Where the `code` section has a `clone` line, the report has a `Counted` line too, which [Produce A Status Report](Produce-A-Status-Report.md) uses to count lines of code.

### List The Branch

List the branch.

PowerShell:

```powershell
cm change list
```

Bash:

```bash
cm change list
```

The kit prints a table with one row for a commit, newest first. The row gives the pull request that brought the commit, then the change that pull request is tied to. It gives the change's state, the approver, and the time of the approval. The last column is the status.

A row can read `authorized` while its `State` column reads a later state than the approved one, such as `Active` or `Closed`. An approval stands from the move into the approved state and through the states that follow. See Change Approval on [Change](../Overviews/Change.md).

A commit merged before its change was approved reads `authorized` once the change is approved, and the `Approved at` column gives the time of the approval. [Limits](../Overviews/Limits.md) says under Rule that an approval counts whenever it is given.

### List Each Repository's Branch

`cm change list` lists the default repository's integration branch. List each other repository's branch too. `<repository>` is the repository's name, as the settings file spells it or with other capital letters.

PowerShell:

```powershell
cm change list --repository <repository>
```

Bash:

```bash
cm change list --repository <repository>
```

The kit shows the same table for that repository's integration branch, and exits 1 where a row is flagged. Fix a flagged row. See the table in the Check section. Without that repository's decisions, its rows are judged by the rule alone. See Decisions For Each Repository on [Settings File](../Reference/Settings-File.md).

### Read The Change

For a row whose status the table in the Check section lists, read its change. `<change-id>` is the number in the row's `Change` column. The column is empty on a row that reads `unlinked` or `unauthorized`, since no change is behind it, and on a `bypassed` row whose pull request links no work item. For those rows, go to the table in the Check section.

PowerShell:

```powershell
cm change show <change-id>
```

Bash:

```bash
cm change show <change-id>
```

The kit prints the change's id, type, state, and title. Under that it prints the pull requests tied to the change, and under a pull request its votes and its commits. The lines under `Files:` give each file the change's commits on the integration branch altered, with the kind of change, the path, and the commit. A line `Files not read for commit` names a commit the files load has not read. Run the files load, then show the change again.

## Check

The integration test leader confirms a branch ready for integration testing from two commands. `cm change list` shows each commit came from an approved change. `cm pipeline audit`, run, shows each merge into the branch was approved by the team lead and a project lead after its last push, with its definition of done and unit test evidence complete. See [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md). The configuration management lead gives the integration test leader both results, with the files under `output/reports`. An analyst who ran them gives them to the lead.

A branch that is ready for integration testing has a status that passes in the `Status` column of each row, and `cm change list` exits 0. [Reports](../Reference/Reports.md) lists the statuses under Branch List, and says which of them pass. The command exits 1 when a row has one of the statuses in this table, which do not pass.

| Status | Cause | Fix |
| --- | --- | --- |
| `unauthorized` | The commit reached the branch without a completed pull request | See first whether the commit is older than the rule. See Commits Older Than The Rule. Otherwise find who pushed it, and take it to the chief engineer, who accepts it. See Person Who Pushed. See [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md). The row stays and the command exits 1 on each run until then. For a commit of another repository, [Settings File](../Reference/Settings-File.md) says under Code Repositories Section how the chief engineer accepts it |
| `unlinked` | The pull request links no work item that leads to a change: a work item of a type the `change_types` line names, which is a Feature where the file has no line, or a parentless Bug | Add a link to work under a change, then run both loads again. See [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md). Where the project keeps its changes as work items of another type, name the type in the `change_types` line, and run the branch check again. See Work Tracking Section on [Settings File](../Reference/Settings-File.md). |
| `unapproved` | The change has no approval that stands | Ask the product owner to approve it on the server, then run the work item load again. Where the owner will not approve it, take the commit to the chief engineer, as for `unauthorized`. Where the `State` column reads the approved state all the same, a person off the `approvers` line approved it |
| `bypassed` | The pull request was completed with the branch policies bypassed, and no approved change is behind it | Read who completed it with `cm change show`, or, where the `Change` column is empty, in the peer review report of `cm status reviews` or on the server. Have the product owner approve the change, or take the row to the chief engineer |

## Person Who Pushed

The `Author` column of the branch list has the commit's author, who can be another person than the one who pushed the commit to the branch. The server keeps the pushes. In the project on the server, open Repos, then Pushes, and choose the repository and the integration branch. Each push has the name of the person who pushed, the time, and its commits. Find the push that has the commit's id from the row's `Commit` column.

One push can bring several commits. So where the branch list flags more than one commit, open the pushes of the branch once and read each flagged commit off that list. Commits pushed together have one push and one person. The kit keeps no record of a push, so this lookup is on the server each time. [Limits](../Overviews/Limits.md) says so under Records.

The chief engineer reads the files a pushed commit changed before deciding whether its work is reverted. A pushed commit belongs to no change, so `cm change show` does not list its files, and the server's commit page does. In the project, open Repos, then Commits, choose the integration branch, and open the commit by the id in the row's `Commit` column. The page lists the files with each one's changes. Give the chief engineer that page, the row, and the name of the person the push names. For a commit whose change the product owner will not approve, `cm change show <change-id>` lists the files under `Files:` instead.

## Commits Older Than The Rule

A commit made before the branch came under control reads `unauthorized` when no completed pull request brought it, and it is no violation. The first commit of a repository is one, since it was pushed before a pull request could exist. The control day tells these commits from the others. It is the day from which the rule governs the branch, and the chief engineer decides it. See Chief Engineer on [Role Guide](../Overviews/Role-Guide.md). The usual choice is the `Date` of the first commit a pull request brought, which is the oldest row of the branch list with a `Pull request` value.

Print the control day the store has.

PowerShell:

```powershell
cm governance control
```

Bash:

```bash
cm governance control
```

The kit prints a row with the day and the person who decided it, or `No control change is recorded for`, then the branch's name. Where none is recorded, ask the chief engineer for the day and record it. See [Record The Control Change](Record-The-Control-Change.md). The branch list then reads `before control` for each commit authored before the day, and those rows pass.

With the day recorded, a row that reads `unauthorized` has a date on or after the day in its `Date` column. That commit reached the branch outside the rule. Take it to the chief engineer.

Each repository has a control change of its own, so a commit of a repository made before its rule reads `before control` once that repository's change is recorded. See Each Repository on [Record The Control Change](Record-The-Control-Change.md).

## Untested

- `cm change list --repository` in PowerShell on Windows. To prove it, run `cm change list --repository <repository>` in PowerShell on a workspace folder whose settings file lists two repositories.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The code load has not read the branch of the repository the list reads. Without `--repository`, the message names the default repository and its integration branch. With `--repository`, the message names that repository and its branch | Run the code load |
| `No work items in the store; run cm record load work-items` | The work item load has not run | Run it |
| `Settings file lists no repository; add a table for each under code.repositories` | The settings file lists no repository | Add a table for each repository. See Code Repositories Section on [Settings File](../Reference/Settings-File.md). |
| `Settings file names no repository <unnamed-repository>; list it under code.repositories` | The name given to `--repository` is in neither section | Give a repository the settings file names |
| `Settings file names the integration branch <integration-branch> twice; give each repository a branch of its own` | Two repositories have integration branches of the same name. The kit refuses the settings file. See [Settings File](../Reference/Settings-File.md). | Rename the branch of one repository on the server, and correct its line |
| `Settings file names the repository <repository> twice` | The settings file lists one repository twice, such as under a second name that differs only in capital letters | Take out the line under `code.repositories` that names the repository again |
| `<id> is a Bug; its change is <change-id>` | The id given to `cm change show` is work under a change | Give the change's id, which the message names. Where the message ends `its change is none`, the work item is under no change, and it has to be given a parent or linked work that has one |
| `Work item <id> is not in the store` | The id is wrong, or the work item load is out of date | Check the id, or run the work item load |
