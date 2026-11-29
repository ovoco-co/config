# Change Control

Change ties a commit on the integration branch to the change it was made for, and says whether that change is approved. The configuration management lead or an analyst runs it before integration testing, and the integration test leader reads the result. [Traceability](../../Introduction/Traceability.md) follows a change from the customer's request to a build.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).
- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. Work Item Load on [Records](Records.md) shows how to set the variable.

## Rule

### Behavior

Change reads what Record loaded and applies one rule. The rule starts at a commit and finds the completed pull request that brought it to the integration branch. See Commit. From the work items that pull request links it finds the change, and reads whether that change is approved. See Unit Of Change. See Change Approval.

The rule reads links and states, which the server records. It leaves out commit messages, pull request titles, and branch names, since a person types those freely.

- The list command shows one row for a commit. The row shows the pull request, the change, the change's state, the approver, the time of the approval, and a status. [Reports](../../Reference/Reports.md) explains the statuses under Branch List, and says which of them pass. The command exits 1 when a row has a status that does not pass, so a script can stop on it.
- The show command shows one change with the pull requests tied to it, their votes, and their commits.

### Unit Of Change

A change is the unit of work the product owner approves and a commit is made for. On the server a change is a Feature, or a Bug whose Parent field is blank. A User Story, a Task, or a Bug under a Feature is work on that Feature, and the Feature is the change.

The kit finds the change of a work item by reading its parent, then that parent's parent, until it reaches a Feature or a Bug whose Parent field is blank. A project whose changes are another type of work item, such as Change Request, names it in the settings file's `change_types` line, and the kit stops at that type as it stops at a Feature.

A customer change request becomes a change when Intake creates its Feature. A problem the team finds itself is filed as a Bug. Filed on its own, outside a Feature, that Bug is the change.

### Change Approval

The product owner approves a change by moving its Feature or Bug into the approved state on the server. The settings file names that state on its `approved_state` line, and its default is `Approved`. The server records who moved the work item and when, and Record's work item load writes the move as a work item state row. Intake's list shows it beside the change request, and the rule and the gate read it.

This approval is the team's decision that the change is ready to work, usually once the team refined it in its backlog. It is not the customer's approval. The customer's board approves a change request before the customer's tracker exports it, so a change request that reaches Intake is approved already, and the product owner's approval comes after it. For a change the team makes itself, such as a Bug or a database change, the product owner's approval is the only one.

A change is approved from the time the product owner moves it into the approved state. The approval stands, with the name and the time of the approval, while the change moves on to the states that follow, such as one that says work started or one that says it is closed. It ends when the change is sent back to the state it started in, or moved to a state the `withdrawn_states` line of the settings file names. A change approved again after that takes the second approval.

The kit reports the person who made the move. To have it check the person too, list the people who may approve on the `approvers` line of the settings file. A move by another person then does not count, and the change's commits read `unapproved`.

### Pull Request Votes

A reviewer approves a pull request by voting on it. Record's code load writes a pull request vote row for a reviewer, with the vote and whether the reviewer was required. `cm change show` shows the votes of the pull requests tied to a change, so a person can read who reviewed the work.

The team lead group and the project lead group are required reviewers on a pull request into the integration branch, and their approval is the unit test audit. With the reviewer policy that [Server Requirements](../../Reference/Server-Requirements.md) gives, a push to the pull request's source branch, a merge from the integration branch included, resets their votes, and they approve again. With the policy left out, the votes stay in place.

The server's branch policies decide whether a pull request has the approvals it needs to complete. The kit leaves that decision to the server and reads its outcome. A person with the permission can complete a pull request with the policies bypassed. Its commits read `authorized` when an approved change is behind such a pull request, and `bypassed` otherwise, and the branch check, the gate, and the release audit stop on them. The change's approval comes from the product owner alone, so a bypass of the branch policies leaves the change unapproved.

### Commit

A commit belongs to a change through its pull request. A developer opens a pull request and links it to the work item the work was done under. The developer who created the pull request completes it into the integration branch as a squash, which puts one squash commit on the branch. The kit asks the server which commits the completion put on the branch, and ties each of them to that pull request.

The link is the one thing a developer has to get right. The pull request build adds it for a pull request whose source branch is named by the change's id. Branch And Pull Request on [Development](Development.md) gives the developer's steps.

A commit pushed straight to the integration branch skips the pull request, so it reaches the branch outside each change. The branch check and the gate report it as `unauthorized`.

### Control Point

A branch comes under the rule at a control point the chief engineer decides, and commits made before it pass. Governance records the control point, and the record names the part of the program's configuration management plan that sets the milestone. Control Change on [Governance](Governance.md) gives the steps.

#### Control Day

The control day is the day the first pull request's commits reached the branch. Commits made before that day, such as the one that started the repository, come before the rule. Once the day is recorded, the kit reports those commits as `before control` and lets them pass, and judges the first pull request's commits and each commit after them by the rule.

#### Audited Release

A branch that had a release audited before the kit was in use comes under the rule from that release's tag. The commits the tag reaches read `before control` and pass.

#### Converted Commit

A branch whose history was converted from Subversion comes under the rule from its last converted commit, which the conversion showed when it pushed the branch. The commits it reaches read `converted` and pass, and each commit made after it is judged by the rule.

### Accepted Commit

A flagged commit stays in the branch's history, and keeps its status through each pull request after it. The chief engineer can accept such a commit as it is. The configuration management lead records the acceptance with the engineer's name and reason, and the kit then reports the commit as `accepted` and lets it pass. Acceptance on [Governance](Governance.md) gives the steps.

### Recorded Decisions

An approval is a decision with a named person behind it. Besides the approval of a change, the kit keeps the decisions in this table, which other modules record. A person records each with the name of the person who decided, and the kit keeps the name and the time, so a person can read in the record who allowed a thing.

| Decision | Made by | Recorded with |
| --- | --- | --- |
| Approval of a transfer | The data transfer agent | `cm transfer approve` |
| Approval of a document revision | The document's owner | The `Approved By` column of the revisions sheet |
| Approval of a service change | A member of the change board | The approved state of the work item, on the server |
| Acceptance of a finding | The chief engineer | `cm governance accept` |
| Acceptance of a commit on the branch | The chief engineer | `cm governance settle` |
| Exception to a scan finding | The security manager | `cm release exception` |
| Confirmation of a release's baseline | The configuration management lead | `cm release confirm` |
| Promotion of a release | The customer | `cm release promote` |
| Control day | The chief engineer | `cm governance control` |
| Safety and security relevance | The responsible engineers | The safety and security lines of the requirement file ATC keeps |

`cm governance approvals` lists the approvals of changes, service changes, transfers, and document revisions, the acceptances of findings and of commits on the branch, and the baselines confirmed, newest first, with who made the latest move of each approved change into the approved state. `cm release status` shows a release's scan exception, its baseline confirmation, and its promotion decision.

### Commands

| Command | Result |
| --- | --- |
| `cm change list` | Shows the integration branch's commits with the status of each. With `--repository <repository>`, shows the named repository's integration branch |
| `cm change show <change-id>` | Shows one change with its pull requests, votes, and commits |

The steps are under Branch List.

### Records

Change reads Record's work items, states, commits, and pull requests, and shows its result. A Change command reads the store and leaves it as it was. [Exchanges](../../Reference/Exchanges.md) says who takes the branch check.

## Build Steps

Pipeline is the part of the kit that a build runs. The pipeline engineer puts its steps in the pipeline definition once, and from then on a build runs them. ATC Runs says what the test tool's own steps do.

### Behavior

A build runs the link step and the gate, and the other commands run from your terminal.

- The link step runs in the build of a pull request. It reads the name of the pull request's source branch. The step links the pull request on the server to the Feature or parentless Bug whose id names the branch. A developer who works on the feature branch gets the link from the step, and Change's rule reads it later. The step finds a link a developer made to work under a change, and passes. The step exits 1 and the build fails when the pull request has neither such a link nor such a branch name, and the developer adds the link by hand.
- The gate runs in a build of the integration branch, and in a build of a release branch or a protected branch where the settings file's branching scheme names one. It runs Record's work item load and code load, applies Change's rule to the commit being built and to each commit of the branch beneath it, and shows the built commit's row and the rows it flags. It exits 0 when each of those commits has a status that passes, 1 when one has another status, and 2 when it could not judge. [Reports](../../Reference/Reports.md) lists the statuses under Branch List. A pipeline that runs the gate before its deploy step stops on a build with a commit whose status does not pass. The gate writes an evidence file and a gate run record. See Evidence.
- The audit command lists each completed pull request with its approvals. It flags a pull request that was bypassed, lacks a link to a change, or lacks an approval from another person. Whether a change is tested is ATC's to say. With the `evidence_store` line in the settings file, the audit has an `ATC` column, which shows the result of each pull request's latest ATC run once the runs are collected.
- The template command shows a pipeline definition for a Windows agent. The definition has the link step, the gate, and a step that keeps the evidence with the build.
- The collect command reads the run records ATC's store step leaves in the evidence store, and with each run the evidence ATC wrote for it. That evidence is what ATC found in the run, such as the trace from a requirement to its code and to its test.
- The runs command lists the runs and checks their files against the recorded checksums.

#### Repositories Read

The link step and the gate read one repository. In a build it is the repository the build checked out, so each repository the settings file names has a pull request build of its own. See Each Repository on [Pipelines](../../Configuration/Pipelines.md). Outside a build it is the `code` section's, or the one `--repository` names. The gate's code load reads that repository's commits and pull requests alone, and with `--no-load` it reads that repository's rows in the store. The audit reads the default repository, or the one `--repository` names. [Settings File](../../Reference/Settings-File.md) lists the repositories each command reads.

### Build Store

In a build, the workspace folder is the checkout of the settings repository, `cm-settings` in the agent's build folder, where the pipeline file extends the compliance stage. With one settings file, it is the folder the agent checks the repository out to. The pipeline definition that `cm pipeline template` shows has a checkout line that tells the agent to clean that folder, so each build starts from a cleaned folder. The gate loads the project's work items and the whole branch into a fresh store and judges the commit. The store is gone at the next build.

#### Decisions File

A build knows a decision you recorded in your own store, such as the control day, only from the file `cm-decisions.json` at the top of the repository's integration branch on the server. Decisions File on [Governance](Governance.md) shows how the file gets there.

#### Loads In A Build

In a build, the gate's code load reads the details of the completed pull requests alone, such as their work items, their votes, and their commits, since the gate judges a commit by the completed pull request that brought it to the branch. It writes an active or abandoned pull request from the server's list of pull requests, with that list's fields alone. The gate run from your terminal, and `cm record load code` in your workspace, read the details of every pull request, which the warehouse and the release audit read. The work item load, in a build and in your workspace, leaves out a work item the server lists and then deleted, such as one deleted while the load ran, and its report names it on the `Absent from the server` line.

### Evidence

Evidence is a record that a check ran and what it found, kept so a person can read it later.

#### Gate Evidence

A gate run writes one file under `output/evidence` in the workspace folder. The file's name is `gate-<commit>-<time>-<run>.json`. `<commit>` is the first eight characters of the commit's id, `<time>` is when the gate ran, and `<run>` is the run's number in the store.

| In the file | Meaning |
| --- | --- |
| `workspace` | The workspace's name, from the settings file |
| `network` | The network's name, from the settings file |
| `project` | The project's name, from the settings file |
| `commit` | The id of the commit the gate judged |
| `decisions` | What the gate read from `cm-decisions.json` in the folder. It names the file and the control day with the person who set it. It counts the accepted commits. It is blank where the folder lacks the file |
| `ran_at` | The time the gate ran |
| `mode` | `report` where an approved report period kept the gate from stopping the build, and `stop` otherwise |
| `report_period` | The approved report period the gate read, by its `acceptance` and its end day `until`. It is blank until a report period is approved |
| `closed_fault` | Why the gate stopped on the newest closed release, where its commit left the branch or its tag moved. It is blank otherwise |
| `row` | The commit's row as `cm change list` shows it, ending with the status, then its `Own status`, judged by the rule alone before acceptances and closes, and its `Acceptance` |
| `flagged` | The rows of the flagged commits beneath the commit, in the same layout. It is blank when each of them passes |
| `loads` | The reports of the work item load and the code load the gate ran before it judged |
| `exit` | The exit code the gate returned to the build |

The gate also writes a gate run record in the store of the workspace folder it ran in. Run from your own terminal, that is your store. In a build it is the build's own store. See Build Store.

#### Build Artifact

A step after the gate publishes `output/evidence` as a build artifact named `cm-evidence`, and the server keeps that file with the build, where you open it from the build's page. Since the build's store is gone at the next build, the evidence file kept with the build is the lasting record of a gate run in a build.

#### Release Audit Evidence

A release audit writes a file under `output/evidence` named `release-audit-`, then the tag, the time, and the run's number. It names the workspace, the network, and the project. It names the release's tag and the tag of the release before it. It has the rows the audit showed and the result. Release also writes a release audit record in the store with the path of the file.

#### Deliverable Evidence

`cm status evidence` writes a file under `output/evidence` named `deliverable-`, then the deliverable's identifier and the time. It has the state of the deliverable's submission, revision, library copy, and reviews, and the checksum of the revision's file.

#### ATC Evidence

ATC's store step keeps each run's reports and exports in the evidence store, with a run record. Those files are ATC's evidence, and the kit does not copy them.

#### Load Reports

A load that wrote to the store keeps a copy of its report under `output/reports`. A report says what a load read and wrote. [Reports](../../Reference/Reports.md) explains its lines and names the one load that skips the copy.

### Commands

| Command | Result |
| --- | --- |
| `cm pipeline link --pull-request <id>` | Links the pull request to the change its branch names |
| `cm pipeline gate --commit <sha>` | Judges the commit and the commits beneath it, writes the evidence, and exits 1 to stop a build |
| `cm pipeline audit` | Lists each completed pull request with its review and its ATC result |
| `cm pipeline template` | Shows the pipeline definition |
| `cm pipeline collect` | Reads ATC's run records and each run's evidence from the evidence store. With `--reload` it reads the evidence of each stored run again |
| `cm pipeline runs` | Lists the ATC runs and checks their evidence |

The steps are under [Pipelines](../../Configuration/Pipelines.md), Gate, and Unit Test Audit.

### Records

Pipeline owns the gate run record, the ATC run record, and the record types of a run's evidence, whose names start with `atc_`. It also owns the evidence files whose names start with `gate-`, and the report files under `output/reports` whose names start with `pipeline-audit-`. It reads Record's records through Change's rule. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who takes the gate's verdict.

## Branch List

List the commits on the integration branch with the change behind each one and whether that change is approved. The configuration management lead or an analyst does this before an integration test build. The lead gives the result to the integration test leader, and an analyst who ran it gives the result to the lead. See Analyst on [Roles](../../Introduction/Roles.md). Rule explains how a commit is tied to a change.

### Loads

Load the work items, so the store has the changes and their approvals as they stand. Work Item Load on [Records](Records.md) gives this same load, and where it ran before this check in the same session, this step is done.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

The kit shows the load report. A second run on an unchanged server shows `New: work_item 0, work_item_state 0`.

Load the commits on the integration branch and the pull requests into it. One run serves the audit and the status reports you run in the same session as well.

PowerShell:

```powershell
cm record load code
```

Git Bash:

```bash
cm record load code
```

The kit shows the load report. Its `Read` line counts the commits and the pull requests the server returned, and its `New` line counts the rows written. Where the settings file names another repository under `code.repositories`, the `Read` line counts each repository apart. [Reports](../../Reference/Reports.md) explains each figure of the line under Load Report, among them the `converted_commit` figure of a branch with a recorded control commit.

Then load the files each commit altered, which `cm change show` lists under `Files:`.

PowerShell:

```powershell
cm record load files
```

Git Bash:

```bash
cm record load files
```

The kit shows the load report. Where the repository's table under `code.repositories` has a `clone` line, the report has a `Counted` line too, which Status Reports on [Reports](Reports.md) uses to count lines of code.

### List

List the branch.

PowerShell:

```powershell
cm change list
```

Git Bash:

```bash
cm change list
```

The kit shows a table with one row for a commit, newest first. The row gives the pull request that brought the commit, then the change that pull request is tied to. It gives the change's state, the approver, and the time of the approval. The last column is the status.

A row can read `authorized` while its `State` column reads a state after the approved one, such as `Active` or `Closed`. An approval stands from the move into the approved state and through the states that follow. See Change Approval under Rule.

A commit merged before its change was approved reads `authorized` once the change is approved, and the `Approved at` column gives the time of the approval. [Limits](../../Introduction/Limits.md) says under Rule that an approval counts whenever it is given.

### One Repository's Branch

Where the settings file names several repositories, `cm change list` lists each one's integration branch, each under a line with the repository's name and its branch. It exits 1 where any repository has a flagged row. To list one repository alone, name it. `<repository>` is the repository's name, as the settings file spells it or with other capital letters.

PowerShell:

```powershell
cm change list --repository <repository>
```

Git Bash:

```bash
cm change list --repository <repository>
```

The kit shows the same table for that repository's integration branch alone, and exits 1 where a row is flagged. Fix a flagged row. See the table under Result. A repository whose decisions are still to be recorded has its rows judged by the rule alone. See Decisions For Each Repository on [Settings File](../../Reference/Settings-File.md).

### One Change

For a row whose status the table under Result lists, read its change. `<change-id>` is the number in the row's `Change` column. The column is blank on a row that reads `unlinked` or `unauthorized`, since the commit reached the branch outside a change, and on a `bypassed` row whose pull request lacks a link to a work item. For those rows, go to the table in the Check section.

PowerShell:

```powershell
cm change show <change-id>
```

Git Bash:

```bash
cm change show <change-id>
```

The kit shows the change's id, type, state, and title. Under that it shows the pull requests tied to the change, and under a pull request its votes and its commits. The lines under `Files:` give each file the change's commits on the integration branch altered, with the kind of change, the path, and the commit. A line `Files not read for commit` names a commit the files load has not read. Run the files load, then show the change again.

### Person Who Pushed

The `Author` column of the branch list has the commit's author, who can be another person than the one who pushed the commit to the branch. The server keeps the pushes. In the project on the server, open Repos, then Pushes, and choose the repository and the integration branch. Each push has the name of the person who pushed, the time, and its commits. Find the push that has the commit's id from the row's `Commit` column.

One push can bring several commits. So where the branch list flags more than one commit, open the pushes of the branch once and read each flagged commit off that list. Commits pushed together have one push and one person. The server alone keeps the pushes, so this lookup is on the server each time. [Limits](../../Introduction/Limits.md) says so under Records.

The chief engineer reads the files a pushed commit changed before deciding whether its work is reverted. A pushed commit is outside each change, so the server's commit page lists its files, where `cm change show` leaves them out. In the project, open Repos, then Commits, choose the integration branch, and open the commit by the id in the row's `Commit` column. The page lists the files with each one's changes. Give the chief engineer that page, the row, and the name of the person the push names. For a commit whose change the product owner will not approve, `cm change show <change-id>` lists the files under `Files:` instead.

### Commits Before The Control Day

A commit made before the branch came under control reads `unauthorized` when it reached the branch outside a completed pull request, and it is a commit from before the rule, not a violation. The first commit of a repository is one, since it was pushed before a pull request could exist. The control day tells these commits from the others. It is the day from which the rule governs the branch, and the chief engineer decides it. See Chief Engineer on [Roles](../../Introduction/Roles.md). The usual choice is the `Date` of the first commit a pull request brought, which is the oldest row of the branch list with a `Pull request` value.

Print the control day the store has.

PowerShell:

```powershell
cm governance control
```

Git Bash:

```bash
cm governance control
```

The kit shows a row with the day and the person who decided it, or `No control change is recorded for`, then the branch's name. Ask the chief engineer for the day and record it when the command shows that line. See Control Change on [Governance](Governance.md). The branch list then reads `before control` for each commit authored before the day, and those rows pass.

With the day recorded, a row that reads `unauthorized` has a date on or after the day in its `Date` column. That commit reached the branch outside the rule. Take it to the chief engineer.

Each repository has a control change of its own, so a commit of a repository made before its rule reads `before control` once that repository's change is recorded. See Control Change on [Governance](Governance.md).

### Result

The integration test leader confirms a branch ready for integration testing from two commands. `cm change list` shows each commit came from an approved change. `cm pipeline audit` shows each merge into the branch was approved by the team lead and a project lead after its last push, with its definition of done and unit test evidence complete. See Unit Test Audit. The configuration management lead gives the integration test leader both results, with the files under `output/reports`. An analyst who ran them gives them to the lead.

A branch that is ready for integration testing has a status that passes in the `Status` column of each row, and `cm change list` exits 0. [Reports](../../Reference/Reports.md) lists the statuses under Branch List, and says which of them pass. The command exits 1 when a row has one of the statuses in this table, which do not pass.

| Status | Cause | Fix |
| --- | --- | --- |
| `unauthorized` | The commit reached the branch outside a completed pull request | See first whether the commit is from before the control day. See Commits Before The Control Day. Otherwise find who pushed it, and take it to the chief engineer, who accepts it. See Person Who Pushed. See Acceptance on [Governance](Governance.md). The row stays and the command exits 1 on each run until then. For a commit of another repository, [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section how the chief engineer accepts it |
| `unlinked` | The pull request lacks a link to a work item that leads to a change. A change is a work item of a type the `change_types` line names, a Feature where the file leaves the line out, or a parentless Bug | Add a link to work under a change, then run both loads again. See Branch And Pull Request on [Development](Development.md). Where the project keeps its changes as work items of another type, name the type in the `change_types` line, and run the branch check again. See Work Tracking Section on [Settings File](../../Reference/Settings-File.md). |
| `unapproved` | The change's approval was withdrawn, or is still to be given | Ask the product owner to approve it on the server, then run the work item load again. Where the owner will not approve it, take the commit to the chief engineer, as for `unauthorized`. Where the `State` column reads the approved state all the same, a person off the `approvers` line approved it |
| `bypassed` | The pull request was completed with the branch policies bypassed, and it lacks an approved change | Read who completed it with `cm change show`, or, where the `Change` column is blank, in the peer review report of `cm status reviews` or on the server. Have the product owner approve the change, or take the row to the chief engineer |

## Unit Test Audit

The unit test audit checks the approval of each pull request into the integration branch by the team lead and a project lead, whom the server adds as required reviewers. List each completed pull request into the integration branch with its review, so a person can see whether the team lead and a project lead approved it after its last push, whether its definition of done is complete with its unit test evidence, and whether it is linked to one change. Where you run ATC, the list also shows the result of each pull request's latest ATC run. ATC is the traceability tool your builds run. The configuration management lead or an analyst does this before integration testing. Rule describes the module.

The audit reads the pull requests and ATC's run records. It leaves the tests and the test files to ATC, whatever its name suggests. It tells you these things about a completed pull request.

- The person who completed it, the count of other people who approved it, and each approver with the role their vote counted for.
- A team lead's or a project lead's approval given before the last push.
- The definition of done in its description: an item still open, and the checked item that gives the unit test evidence.
- The change its linked work items lead to, and each change where they lead to more than one.
- The result of the build job that ran ATC on it, where you run ATC.

It leaves these questions to other places.

| Question | Where the answer is |
| --- | --- |
| Which tests verify each requirement, and what was each test's latest result? | The test trace, which [Trace Reports](Trace-Reports.md) shows for a release |
| Does a build that passed ATC have a passing test for each requirement? | ATC Runs says under Run Result why `passed` does not mean that |
| Is there a unit test for each changed file? | A person answers it, outside the kit. [Questions](../../Reference/Questions.md) lists it under Questions With No Command. The audit reads the unit test evidence the team lead and a project lead approve, in the pull request's definition of done |

This section needs the following.

- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names, for the loads under Unit Test Audit. Work Item Load on [Records](Records.md) shows how to set the variable.
- For the `ATC` column, the `atc` section in the settings file and ATC's runs collected into the store. ATC Runs gives the steps.
- The team lead group and the project lead group as required reviewers on the integration branch, and the repository's pull request templates with their definition of done. See [Pipelines](../../Configuration/Pipelines.md). Where the groups have other names than `Team Leads` and `Project Leads`, the settings file's `code` section names them. See [Settings File](../../Reference/Settings-File.md).

### Loads

Load the work items, then the commits and the pull requests. Work Item Load on [Records](Records.md) gives the first load, and Branch List gives the second, where it loads the commits on the integration branch. Where both ran in this session already, go on to run the audit. The `Read` line of the code load reads like `Read: commit 13, pull_request 4`, and the `pull_request` figure counts the pull requests into the integration branch, active, completed, and abandoned together. Record Store on [Records](Records.md) gives the loads in one sequence under Record Update.

### Audit

Run the audit.

PowerShell:

```powershell
cm pipeline audit
```

Git Bash:

```bash
cm pipeline audit
```

The first line reads `As of`, then the time of the code load. The table has one row for a completed pull request into the integration branch, newest first. The last line gives the path of the CSV file the kit wrote.

The table can have fewer rows than the `pull_request` figure of the code load, since the table lists the completed pull requests alone. The difference is the count of those pull requests. To see them, open the repository's Pull requests page on the server and choose `Active`, then `Abandoned`. Where such a pull request links work under a change, `cm change show <change-id>` lists it under that change with its status. `<change-id>` is the change's work item id.

### Votes That Count

A vote counts for a group only where the server recorded the group on the vote, which it does when the group is a reviewer on the pull request, as the required reviewers policy makes it. So a member's approval counts for the group only on a pull request completed after the policy existed, with the group as its reviewer, and with the group's name in the settings file the same as the server's. Another row reads `team lead approval missing` or `project lead approval missing` although a member approved, and it stays in each audit after it like a `no approval` row. Every row reads both findings when the server's groups go by other names than the settings file gives, and `approval before the last push` is absent then.

### Completed Without Review

A row that reads `self-approved` or `no approval` is a pull request that is completed, and its work can be in a release. The server takes votes only before a pull request completes. So the row stays in each audit after it, and `cm pipeline audit` exits 1 on each run. The row is the record that the pull request was completed that way.

A review made after a pull request is completed goes in your note, and the row stays in the audit. The acceptances the kit records are for the commits the branch check and the release audit flag. Rule lists them under Recorded Decisions, and [Limits](../../Introduction/Limits.md) names this limit under Records.

Ask the person in the `Completed by` column why the pull request was completed before its review. Have another person read the merged work. Then write a note of the review yourself, since the note is the one record of it. Every row reads `self-approved` or `no approval` when one person opens and completes every pull request, and the audit exits 1 on each run until another person reviews the pull requests. The notes record the readings after completion, and the rows stay.

| In the note | Contents |
| --- | --- |
| The pull request | Its id, and the finding in its row |
| The reason | The person in the `Completed by` column, and why that person completed it before its review |
| The review after completion | The person who read the merged work, the day, and what that person found. For a reading still to come, as for a pull request completed before the kit was in use, write `Reading pending` and the person you asked, and write the reading in its place when it comes |

Keep the note where you keep your controlled files, beside `settings.toml` and your sheets, in a file such as `review-notes.md`, one entry a pull request in this form. The second entry shows the form while the reading is pending.

```text
Pull request 324, self-approved. Completed by Pat Lee, since no second reviewer was on the team that week. Read by Kim Osei on 2026-10-25: the change does what Feature 662 asks, and the tests cover it.
Pull request 104, no approval. Completed by Pat Lee before the team used the kit, with one account on the team. Reading pending, asked of Kim Osei.
```

A pull request that brought zero commits, such as one completed from a branch whose commits the integration branch had already, reads `no commit brought` in each audit after it, as its one finding, since the server completed it and left the integration branch as it was. The finding stays through each load. Write its entry in the same form, with the finding, who completed it, and why. In place of the review after completion, write which pull request after it brought the work.

When the audit exits 1 again, compare its rows that read `self-approved` or `no approval` with your notes. A row with a note is one you have dealt with, and a row that lacks one is the work to do. An entry that reads `Reading pending` is work to do too, until the reading is written.

### Result

A pull request that was reviewed and linked has a blank `Finding` column. `cm pipeline audit` exits 0 when each `Finding` cell is blank, and 1 otherwise.

| Finding | Meaning | Next action |
| --- | --- | --- |
| `policies bypassed` | The pull request was completed with the branch policies bypassed | Ask the person in the `Completed by` column why. The audit names any bypass, also where the change is approved and the branch list reads `authorized` |
| `no change linked` | The pull request lacks a link to a work item that leads to a change. A change is a work item of a type the `change_types` line names, a Feature where the file leaves the line out, or a parentless Bug | Link it to work under a change. See Branch And Pull Request on [Development](Development.md). Where the project keeps its changes as work items of another type, the configuration management lead names the type in the `change_types` line. See Work Tracking Section on [Settings File](../../Reference/Settings-File.md). |
| `self-approved` | The one approval is from the person who opened the pull request | Have another person review the merged work. See Completed Without Review. |
| `more than one change:`, then ids | Its linked work items lead to more than one change | Remove the links to work under the wrong change, then run both loads again. A pull request is for one change |
| `no approval` | The pull request was completed before an approving vote | Have another person review the merged work. See Completed Without Review. |
| `team lead approval missing` | The pull request was completed before a reviewer other than its author approved it with a vote that counted for the team lead group | Have the team lead read the merged work. See Completed Without Review. Where a member of the group did approve, Votes That Count says why the vote did not count |
| `project lead approval missing` | The same, for the project lead group | Have a project lead read the merged work. See Completed Without Review. |
| `approval before the last push` | A lead approved, then a developer pushed to the pull request again, so the approval did not cover the last changes | Have that lead read the changes of the last push, and note it. See Completed Without Review. |
| `definition of done items open` | The description's definition of done has an item not checked | Ask the person in the `Completed by` column why, and note it |
| `unit test evidence missing` | The definition of done lacks a checked item that gives the unit test evidence. Where the evidence item is there and left open, such as one that reads `not run`, the row reads this finding beside `definition of done items open`, and the item's own words explain both. A description that lacks a definition of done reads this finding alone about the definition of done | Ask the developer for the unit test plan and its run, and note it |
| `ATC gates failed` | The pull request's latest ATC run failed, and the pull request was completed all the same. Shown where you run ATC | Ask the person in the `Completed by` column why |
| `no ATC run` | The store lacks an ATC run of the pull request | Collect the runs. See ATC Runs. A pull request that brought zero commits had zero builds, so the finding stays on it through each collect. Write its entry under Completed Without Review. The `atc` section of the settings file is for the whole workspace, so each pull request of a repository outside ATC shows this finding too. Write one note that names the repository |

The `ATC` column has the result of the pull request's latest ATC run, which reads `passed`, `passed with issues`, or `failed`. It reads `none` where the store lacks a run of that pull request. The table has the column where the settings file has the `evidence_store` line of the `atc` section.

In that column, `passed` means the build job succeeded and the quality gates in the repository's ATC configuration passed. A build can pass its gates while a requirement's tests fail or are missing. See Run Result under ATC Runs.

Under the table the audit shows `Not completed:` with the count of pull requests into the integration branch that are still active and the count that were abandoned, where there is one. Neither is in the table, since neither changed the branch.

A row lists every finding it has, in the order of the table above, joined by `; `. A pull request that lacks a link to a change and was completed before an approving vote reads `no change linked; no approval`. Run the code load before the audit, so each row has the findings from `more than one change` to `unit test evidence missing`. [Reports](../../Reference/Reports.md) says under Unit Test Audit where the load reads them from.

The audit reads each checked and each open item in the description, under the `Definition of Done` heading or elsewhere in it.

The `Approvers` column names the author too, where the author approved, with the groups the server counted the vote for. The `Approvals` count and the findings leave the author's approval out. So a row can read `Approvals 0` and name its author under `Approvers`.

## Gate

Judge one commit, and the commits of its branch beneath it, the way a build does, from your own terminal. The commit is on the integration branch, or on a release branch or a protected branch of the repository's branching scheme. The configuration management lead does this to see what a build of that commit would do, before a release or when a build stopped. Build Steps describes the gate.

This section needs the following.

- A workspace folder that lacks `cm-decisions.json`. The gate copies that file's decisions into the folder's store in place of the ones there, and they stay after the file is gone. So a stale copy removes a control day or an acceptance you recorded after it was written. Record the day and the acceptances again after a run that read such a file. See Control Change on [Governance](Governance.md) and Acceptance on [Governance](Governance.md).

### Gate From A Terminal

List the branch, and take the id of the commit from the `Commit` column. The newest commit is the first row. The eight characters the list shows are enough.

PowerShell:

```powershell
cm change list
```

Git Bash:

```bash
cm change list
```

Run the gate on that commit. `<sha>` is the commit's id from the list.

PowerShell:

```powershell
cm pipeline gate --commit <sha>
```

Git Bash:

```bash
cm pipeline gate --commit <sha>
```

The gate loads the work items and the branch, then shows the commit's row. For a commit on a release branch or a protected branch, a line `Branch:` names the branch. See Release And Protected Branches. Where a commit of the branch beneath it is flagged, it shows `Flagged commits beneath it:` and those rows. Where the folder has a `cm-decisions.json`, it shows `Decisions:` with what it read from the file. The last line starts with `Evidence:` and gives the path of the file the gate wrote.

The command exits 0 when the commit and each commit beneath it read `authorized`, `before control`, `accepted`, or `converted`. A build of that commit would go on. It exits 1 when one of them has another status, and a build would stop. Branch List says what each status means and who acts on it.

In PowerShell, `$LASTEXITCODE` has the exit code after the command. In Bash, `echo $?` shows it.

### Release And Protected Branches

Where the settings file's branching scheme names release branches or protected branches, the gate covers a commit on one of them too. So a fix merged into a release branch is judged as a merge into the integration branch is. See Branching Scheme on [Repositories](../../Configuration/Repositories.md).

| Commit on such a branch | Status |
| --- | --- |
| Brought by a completed pull request that links work under an approved change | `authorized` |
| The merge commit of a promotion, which is a pull request from the integration branch or from another release branch | `promotion`, which passes |
| Pushed straight to the branch, outside a pull request | `unauthorized` |
| Brought by a pull request that lacks a link, or whose change is unapproved | `unlinked` or `unapproved`, as on the integration branch |

The gate reads the integration branch's control point and acceptances for such a commit, since the store keeps a repository's decisions under its integration branch. The commits beneath it are those of its own branch and those of the integration branch it reaches. The gate does not read a hotfix as `not merged back`. The release audit reports that. See Release Audit on [Releases](Releases.md).

The code load of `cm record load code` reads the integration branch and the release branches. The gate's own load also reads the protected branches outside the release branches, so run the gate with its loads for a commit on one of those. A repository whose settings leave out the branching lines is judged on its integration branch alone.

#### Settings File In The Repository

A build's gate reads the repository's `cm-repository.toml` from the integration branch, whichever branch it builds. So the `release_branches`, `protected_branches`, and `work_item_in_branch` lines in that file reach each release branch's build at once. Show the lines the gate reads.

PowerShell:

```powershell
cm settings show --repository <repository>
```

Git Bash:

```bash
cm settings show --repository <repository>
```

The rows `branching.release_branches` and `branching.protected_branches` read `cm-repository.toml`. Where one is missing, add it to the file on the integration branch by a pull request. See Repository File on [Repositories](../../Configuration/Repositories.md).

A repository not yet moved keeps a copy of the settings file at its top, and a build reads the copy as the branch being built has it. With the lines left out, the gate in a release branch's build exits 2 with `Commit <sha> is not on <integration-branch> in the store`. Move the repository, and the build reads its lines from the integration branch. See Compliance Stage on [Pipelines](../../Configuration/Pipelines.md).

## Stopped Builds

Learn why the gate stopped a build, send the problem to the person who can fix it, and run the build again. The build engineer does this when a build fails at the step named `Stop the build when the change is not approved`. Your work is on the server. Build Steps explains what the gate checks.

This section needs the following.

- The names of the pipelines that run the gate, from the pipeline engineer, who gives you each name when the pipeline gains the gate's step.
- `View builds` and `Queue builds` on the pipeline, which [Server Requirements](../../Reference/Server-Requirements.md) lists under Permissions.

### Build Log

Open the failed build on the server and select the step named `Stop the build when the change is not approved`.

The log ends with a table of one row, which is the commit the build was made from, and a line that starts with `Evidence:`. The row names the pull request that brought the commit, the change behind it, and the change's state. Its last column is the status. Where the log has the line `Flagged commits beneath it:`, the rows under it are earlier commits of the branch that stop the build.

### Flagged Rows

Read the status of each row that does not read `authorized`, `before control`, `accepted`, or `converted`, and send the row to the person the table under Result names for it.

The first build after the kit comes to a branch flags each commit made before the kit's rule applied to the branch, and most of those rows read `unauthorized`. The configuration management lead clears them together by recording the control day, which is the day from which the rule governs the branch. Send the `unauthorized` rows of such a build to the lead together, as one request for the control day, and the `unlinked` and `bypassed` rows one by one.

### Pipeline Queued Again

When that person acted, queue the pipeline again on the integration branch. See Build Of One Commit. A commit stays on the branch whatever is done later, so the builds of the branch stay stopped until its cause is fixed or the commit is accepted. For `unauthorized`, and for a commit whose change is not going to be approved, that means the chief engineer accepts the commit and the configuration management lead brings the decisions file to the branch.

The gate reads the server afresh in each build, so it sees the fix by itself.

### Build Of One Commit

The configuration management lead asks you for a build of the integration branch at a commit, such as the commit a release's tag marks, so the store gets a run of that commit. Open Pipelines, select the pipeline, then Run pipeline. Under Branch/tag, select the integration branch. Open Advanced options in the same panel, paste the commit's id in the Commit box, and select Run. The build is made from that commit, on the integration branch. Tell the lead when the build ended, so the lead can collect its runs.

Queue the build on the branch with the commit's id also where the commit has a tag. A build queued on the tag itself records its run under `refs/tags/<tag>`, and `cm release status <tag>` reads the runs of the commit on the integration branch alone, so its `ATC` row goes on reading `not run` after such a build.

Queue one the same way at the merge commit where the pipeline's trigger missed a completed pull request, and tell the pipeline engineer.

### Result

For `unapproved`, `bypassed`, and `unlinked`, the step passes in the queued build once the cause is fixed, and the row in its log reads `authorized`. A queued build is made from the newest commit on the branch, which is the same commit unless another pull request completed in between.

| Status | Meaning | Person who acts | Action |
| --- | --- | --- | --- |
| `unapproved` | The commit's change has its approval withdrawn, or still to be given | The product owner | Approves the change on the server. Where the owner will not approve it, the commit goes to the chief engineer, who has the work reverted by a pull request of its own and accepts the commit. See Acceptance on [Governance](Governance.md). |
| `bypassed` | The commit's pull request was completed with the branch policies bypassed, and it lacks an approved change | The product owner, once the row names a change | Approves the change on the server. Where the row's `Change` column is blank, the developer who opened the pull request adds the link first, as in the row below. Where the owner will not approve the change, the commit goes to the chief engineer as in the row above |
| `unlinked` | The commit's pull request lacks a link to work under a change | The developer who opened the pull request | Adds the link. See Branch And Pull Request on [Development](Development.md). Where the pull request's work items are still to get a Feature above them, the change is still to be made. Send the row to the configuration management lead, who has the requirements developer make a Feature. See Work Items on [Server Requirements](../../Reference/Server-Requirements.md). |
| `unauthorized` | The commit was pushed straight to the integration branch, outside a pull request | The configuration management lead | Finds who pushed it and takes it to the chief engineer. The lead records the engineer's acceptance. See Acceptance on [Governance](Governance.md). For a commit older than the rule, the lead records the control day in its place, and brings the decisions file to the branch. See Control Change on [Governance](Governance.md). |

The gate judges the commit a build is made from and each commit of its branch beneath it. After a direct push, the pushed commit stays on the branch, so each build after it stops on it, and the branch check and the release audit flag it, until it is accepted.

The gate reads the decisions file in the repository in each build. Under the table its log has the line `Decisions:` with the file, then a line for each part of the branch's policy in effect. See Control Day on [Reports](../../Reference/Reports.md). The evidence file kept with the build records the decisions too. Where the configuration management lead's branch check flags a commit the gate passed, compare those lines with `cm governance control` in the lead's workspace: the file in the repository and the lead's store disagree. The last row of the Troubleshooting table says what to do.

Inside an approved report period, a gate that meets a flagged commit shows `Reported, not stopped:` with the period's acceptance and end day, and the build goes on. See Report Period on [Governance](Governance.md). The row still names the commit's status, so act on it as the table above gives. After the end day, the gate shows that the period ended and stops the build.

Where the log has a line that starts `Closed release`, the gate stopped because the closed release's commit left the branch or its tag moved. Send it to the configuration management lead. See Baseline Audit on [Releases](Releases.md).

The build has an artifact named `cm-evidence`, with a file that records the commit, the status, and the time. It is kept for a stopped build too.

## ATC Runs

ATC is the traceability tool your builds run. The kit reads what ATC leaves and puts it beside its own record.

### Division Of Work

| Question | Answered by | From |
| --- | --- | --- |
| Is each requirement traced to code and to a test, and do the measures meet the quality gates? | ATC | The requirement files and the test results, with the trace comments that tie the code to both |
| Did each commit come from a change the product owner approved? | The kit | The work items, pull requests, and commits on the server |
| Did the build of this pull request or this release pass ATC's gates, and is its evidence still as stored? | The kit, from ATC's run records | The evidence store |
| For a release, which requirements have code, which are tested and with what result, and which change delivered each? | The kit, from ATC's exports and its own record of changes | The evidence store, with the work items, pull requests, commits, and tags |

ATC reads the repository. It does not read the server's work items, and it does not know whether a change was approved. The kit reads the server. It does not read the code, and it does not know whether a requirement is tested. A build that has both checks answers both questions. The last question needs both records side by side, so the kit reads what ATC found into its own store and reports from there. Each trace the kit reports is one ATC wrote.

### Requirement Files

ATC converts the customer's change request export into requirement files, one for a change request, named by the change request's number and ending in `.req.md`. ATC then traces those files, so they are ATC's to write. The files are in the repository, in the folder its `atc_config.yaml` names for requirements.

The kit's Intake module reads the same export. Its work is the part ATC leaves, which is the Feature and the feature branch on the server for each change request. `cm intake convert` records the change requests in the store, and leaves the requirement files to ATC. With the `requirements` line of the `atc` section in the settings file, `cm intake list` says for each change request whether ATC's file is there.

The requirement file ATC keeps for a change request has the safety and security lines, which say whether the requirement bears on safety and on security. The responsible engineers decide both, and write the answer on the `Safety Relevant` and `Security Relevant` lines of the requirement, as `Yes` or `No`, with a line that gives the reason for a `Yes`. The product owner reads those lines before approving the change. Where the pull request's description says the answer is the requirements developer's own reading and not the engineers', the owner asks the engineers before approving. See Product Owner on [Roles](../../Introduction/Roles.md). ATC checks those lines, and they stay in the requirement file alone. [ATC Artifacts](../../Reference/ATC-Artifacts.md) shows the lines under Requirements.

### Pipeline

ATC's steps and the kit's steps go in one pipeline, in this order.

| Step | Tool | Result |
| --- | --- | --- |
| Link the pull request to its change | The kit | The pull request has its work item link |
| Validate, adapt the artifacts, build, adapt the test results, and run the quality gates | ATC | The build fails when a gate fails, and ATC posts its status to the pull request |
| Store the run | ATC's store step | The run's files and a run record are in the evidence store |
| Stop the build when the change is not approved | The kit's gate, in a build of the integration branch | The build fails when its commit, or a commit of the branch beneath it, has a status that does not pass |

This order ran in one pipeline on a Linux agent, with ATC's own pipeline definition and the kit's steps added to it. In the build of a pull request the kit linked the pull request, and ATC ran and stored its run. In the build of the integration branch ATC ran and stored its run, and the gate passed the commit. The kit then collected those runs from the evidence store and found each file intact. The unit test audit showed the pull request's ATC result, and the release status showed the ATC run of the release's commit. The same order also ran in a repository whose pull request build runs ATC on a Windows agent, with the same results.

ATC's own steps and settings are on these pages. The kit's steps alone, for a pipeline that runs the kit alone, are on [Pipelines](../../Configuration/Pipelines.md).

| Page | Subject | Reader |
| --- | --- | --- |
| ATC Wheel Folder on [Kits](../../Installation/Kits.md) | The wheel folder ATC installs from | Pipeline engineer |
| [ATC](../../Configuration/ATC.md) | The configuration file, a run of ATC by hand, and the pipeline with ATC's commands and the kit's steps | Pipeline engineer |
| [ATC Configuration](../../Reference/ATC-Configuration.md) | The lines of `atc_config.yaml` | Pipeline engineer |
| Developer Computers on [ATC](../../Configuration/ATC.md) | The install on a developer's computer, with the check before each commit | Developer |
| ATC Files For A Change on [ATC Files](ATC-Files.md) | The files ATC reads for one change | Developer |
| Refused Commit Or Failed Run on [ATC Files](ATC-Files.md) | ATC's messages, with the cause and the fix of each | Developer |
| [ATC Artifacts](../../Reference/ATC-Artifacts.md) | The form of each file a developer writes for ATC | Developer |
| [Trace Comments](../../Reference/Trace-Comments.md) | The comment that ties code to its requirement | Developer and reviewer |

### Evidence Store

The evidence store is a folder that keeps each build's ATC output after the build is gone. The server deletes a build's artifacts with the build, and you need the evidence for longer. ATC's store step copies a run into the store after the quality gates, also when a gate failed.

`cm pipeline collect` reads the run records into the kit's store. `cm pipeline runs` lists them, and with `--verify` it works out each file's checksum again and says whether the run's evidence is intact.

#### Stored Run

The store step makes one folder for a run, at this path. `<evidence-store>` is the store's folder, and `<repository>` and `<project>` are the names on the server. `<pipeline-id>` is the number the server gives the pipeline, and `<build-id>` is the number the server gives the build.

```text
<evidence-store>/<repository>/<project>/<pipeline-id>/<build-id>
```

A job that is tried again keeps its build's number. The store step then adds `-attempt-` and the attempt's number to the folder's name, and the attempt before it stays where it was.

| In the run's folder | Contents |
| --- | --- |
| `run.json` | The run record |
| `<atc-project>/<build-id>/artifacts` | What ATC read, as it wrote it |
| `<atc-project>/<build-id>/exports` | The trace measures and the authorship, as ATC wrote them |
| `<atc-project>/<build-id>/reports` | The reports |
| `<atc-project>/<build-id>/exports/<atc-team>-warehouse-export-bundle.export.json` | A list of the run's export files, which the store step writes |

`<atc-project>` and `<atc-team>` are the `project` and `team` lines of `atc_config.yaml`, the ATC configuration file. The stored run of a small repository took 126,846 bytes.

The run record has these fields.

| Field | Contents |
| --- | --- |
| `run.source_repository`, `run.team_project`, `run.definition_id`, `run.build_id` | The four parts of the folder's path |
| `run.definition_name`, `run.build_number`, `run.job_attempt` | The pipeline's name, the build's number as the server shows it, and the attempt |
| `run.branch`, `run.commit_hash` | The code the run read |
| `run.job_status` | `Succeeded`, `SucceededWithIssues`, or `Failed`. The kit reads the run's result from this field |
| `run.is_protected_branch`, `run.branch_protection` | Whether the branch has a blocking policy, and `measured` when the pipeline read the policies. A run stored by hand has `unmeasured` and a blank first field |
| `run.identity_provenance` | For each value of the run's identity, `supplied` when the pipeline gave the value and `defaulted` when ATC made it up |
| `run.atc_version` | The ATC version |
| `stored_at` | The time the run was stored |
| `evidence.files` | Each file with its path, its size, and its SHA-256 checksum |

A run that fails a quality gate has written its files by then, so the store keeps it, and `job_status` reads `Failed`.

#### Folder Choice

The store is as safe as the disk it is on. Choose a folder on storage that is backed up, that has a written procedure for restoring it, and that has a named owner. The store step shows the kind of storage on each run, so a store on an agent's own disk shows in each build's log.

```text
evidence storage: ext4 on /dev/sdd, local to this build agent, so it is backed up only if this agent disk is backed up
```

To keep the evidence in one place, the configuration management lead names one folder that the agents and the lead's computer both reach, such as `C:\cm\evidence` where the agent runs on the lead's computer, or a server share. Give it as a full path, from its drive, so the agent finds the folder. Where the pipeline extends the compliance stage, the lead writes the folder on the `evidence_store` line of the `atc` section of the app's settings file, and the stage takes it from there. With one settings file, the pipeline engineer sets the `evidenceRoot` variable of ATC's pipeline definition to that folder.

Make the folder before the first build. The store step writes into a folder that is there already, so a mistyped path fails the build, and each run goes to the folder people read.

Give the agent's account write access to the folder, and give other accounts read access. The file permissions are the store's protection. A folder keeps each file's latest content alone, so an account that can write there can change a file and its checksum together. `cm pipeline runs --verify` finds a file that was damaged or cut short. It does not show who changed a file.

#### Refused Store

The store step ends with one of these exit codes.

| Exit code | Case | Message |
| --- | --- | --- |
| 0 | The run and its record are stored | `run record written:` and the path, then `job status:`, `address:`, and `files stored:` |
| 0 | ATC wrote zero files, so the store step skips the store and leaves the build's own failure as the one reported | `no evidence to store:` and the output folder |
| 1 | The folder is missing | `The evidence root does not exist:` and the path |
| 1 | The agent's account cannot write to the folder | `The evidence root is not writable by this account:` and the path |
| 1 | The store has a run at this path already. The store step keeps each stored run as it is | `The run address is already occupied:` and the address |
| 2 | An argument is missing | The argument's name, then `is required and was empty` |
| 3 | The run has the build `build_123` or the pipeline `9999999`, which ATC makes up when the command line leaves the identifier out. Such a run came from outside a build | `The set states an identifier ATC invents when no pipeline supplies one` |

A person can store a run that exit code 3 refused, as a decision on record, by adding `--accept-default`, `--decided-by` with a name, and `--reason` with a reason to the command. The run record then says who decided, why, and which values ATC made up.

Where the output folder has more than one run in it, the store step stores them together, shows `The stored set holds 2 exports folders, so it mixes runs`, and leaves out the list of export files. A pipeline whose checkout step has `clean: true` starts each build with a cleaned output folder.

#### Retention

The store keeps each run until the owner of its storage removes it. Keep the evidence of a repository for as long as the repository is in use. The owner of the storage removes the evidence of a repository that is gone, after the record it supports is closed.

[ATC](../../Configuration/ATC.md) shows, under Store By Hand, how to store a run and check it before a pipeline exists.

### Run Evidence

ATC writes what it found in a run as export files, each a list of records of one kind. The store step writes a bundle file beside them, which names each export file of the run. `cm pipeline collect` reads the bundle file and the exports it names, and writes the run's evidence into the store, once for a run. `cm pipeline collect --reload` reads each stored run again and replaces its rows, which is how a change to the `sources_folders` line or to the specifications reaches the runs the store has.

| ATC's export | What the kit keeps from it |
| --- | --- |
| Verification | Each requirement with the test that verifies it and the test's result |
| Design trace | Each requirement with the design element it traces to |
| Test result summaries | The counts of tests that ran, passed, and failed, for each test type |
| Implementation | Each trace comment in the code, and whether each requirement has code behind it |
| Authorship | Who wrote each requirement, test, and traced source file |
| Requirements | Each requirement's parent, and the specification the parent belongs to |

A row names the run it came from. Through the run's commit it meets the commit, the pull request, and the release tag the kit has from the server. The numbers of ATC's summary exports, such as its coverage and its orphan count, are the run's measures, which the warehouse loads for the dashboards.

The collect refuses the evidence of a run whose exports disagree about the run they belong to, or whose files it cannot read. It names the run and the reason, skips that run's evidence, and loads the others. A run stored before the store step wrote bundle files lacks one, and the kit keeps its run record alone.

### Run Result

The run list, the unit test audit, and the release status give a run's result as `passed`, `passed with issues`, or `failed`. The kit reads it from the status of the build job that ran ATC, which the store step recorded in the run record. The test trace gives each requirement a state from its tests. The two are different readings of one build.

`passed` means the job succeeded. Its steps each succeeded, and each quality gate in the repository's `atc_config.yaml` passed. A quality gate is a threshold on one of ATC's measures. The configuration management lead decides which gates are in the file and the threshold of each, and [ATC Configuration](../../Reference/ATC-Configuration.md) lists the gates under Quality Gates. So `passed` says the build met the gates as they are configured, and says that alone.

The test trace reads the tests ATC tied to each requirement in the same run.

| State | Meaning |
| --- | --- |
| `verified` | The latest result of each test of the requirement is `PASS` |
| `failing` | A test of the requirement has a latest result other than `PASS`. A test that did not run is one of these, and its result reads `UNSPECIFIED` or blank |
| `unverified` | The requirement is named by zero test cases |

A build can read `passed` and have requirements that read `failing` or `unverified`, for one of these reasons.

| Reason | Sign |
| --- | --- |
| The configuration leaves the measure's gate out, or its list of gates is `[]` | The `quality_gates` section of `atc_config.yaml` |
| A gate's threshold passes while some requirements lack a passing test | The threshold of the gate in that section |
| The build gave ATC zero test results. ATC then counts zero failing tests and passes the gate on passing tests | The table `Test Results By Type` of the test trace reads 0 under `Tests`, and each test's result reads `UNSPECIFIED` |

The third reason goes to the pipeline engineer. The results folder had zero test results in it when ATC's `post_build` command ran. The pipeline engineer has the test run write its results before `post_build` in the row `A results folder with zero test results`. See Settings That Go Wrong on [ATC Configuration](../../Reference/ATC-Configuration.md). After a build with that correction stored its run, collect the runs and show the test trace again. The table `Test Results By Type` then reads above 0 under `Tests`.

The signs of the first two reasons are in `atc_config.yaml`, which is in the repository and not in the workspace folder. The file is at the top of the repository unless the pipeline names another, which the pipeline engineer knows. The kit reads the server's records and leaves the repository's files to you, so read this one in one of these ways.

| You have | Way to read the file |
| --- | --- |
| A browser and an account that can read the repository | In the project on the server, open Repos, then Files, choose the repository and the integration branch, and open `atc_config.yaml` in the list of files |
| A terminal and a clone of the repository | Print the file as the integration branch has it, with the Git command under this table |
| A terminal with the workspace folder alone | Ask the pipeline engineer, who keeps the file, to read you its `quality_gates` section. A developer who has the repository cloned can do the same |

In a clone, bring the server's branches up to date and show the file. Run both commands in the clone's folder. `<integration-branch>` is the name of the integration branch.

PowerShell:

```powershell
git fetch
git show origin/<integration-branch>:atc_config.yaml
```

Git Bash:

```bash
git fetch
git show origin/<integration-branch>:atc_config.yaml
```

The second command shows the file. The first shows the branches it brought up to date, or prints the next prompt at once when each is up to date.

In the file, find the line `quality_gates:`. Each gate under it starts with a `gate_type` line and has a `threshold` line.

| In the `quality_gates` section | Reading |
| --- | --- |
| The line reads `quality_gates: []`, or the section lacks a `gate_type` line | ATC checks zero gates, so each build passes them |
| The section lacks a `gate_type` line that reads `TESTS_PASSING_PERCENT` | The share of tests that pass goes unchecked, so a build with a failing test can read `passed` |
| The section lacks a `gate_type` line that reads `REQUIREMENTS_TEST_COVERAGE_PERCENT` | The share of requirements with a test goes unchecked, so a build with an `unverified` requirement can read `passed` |
| The `threshold` under one of those two gates is below 100 | The gate passes while some tests fail, or while some requirements lack a test |

Read the result as the answer to whether the build met its gates, and the test trace as the answer to whether each requirement has a passing test. [ATC Configuration](../../Reference/ATC-Configuration.md) lists, under Settings That Go Wrong, the settings that pass a gate on a run of zero artifacts.

### Trace Reports

The trace reports of a release read the runs of the commit the release's tag marks. A run of a pull request's build is left out, since it examined the merge and not the branch. `cm status parents` reads one run, which is the run of the release's build. Run with the tag left out, it reads the run of the highest build number among the builds of a branch of the default repository.

| Report | Question | Read by |
| --- | --- | --- |
| `cm status unimplemented <tag>` | Which requirements lack code in the release? | Configuration management lead |
| `cm status test-trace <tag>` | Which tests verify each requirement, and what was each test's latest result? | Integration test leader |
| `cm status requirements-trace <tag>` | For each change the release installs, which requirements and design elements did it touch, and which pull requests delivered it? | Configuration management lead |
| `cm status matrix <tag>` | What is the whole chain for each change, from the customer's change request to the tests? | A reviewer of the release |
| `cm status parents <tag>` | Which paragraph of which specification does each requirement trace up to, and which parents fall outside the specifications the settings file lists? | Requirements developer |

The changes, pull requests, and commits in these reports come from the kit's own record. A change's requirements come from a field on its work items, which the settings file names. The design elements, the tests, and the parents come from ATC. [Trace Reports](Trace-Reports.md) gives the steps.

### ATC Results In The Kit

| Command | What it shows of ATC |
| --- | --- |
| `cm pipeline collect` | For each run, the count of rows of its evidence it wrote. With `--reload` it reads the evidence of each stored run again, after a change to the `atc` section of the settings file |
| `cm pipeline runs` | Each run with its result, and whether its evidence is intact |
| `cm pipeline audit` | For each completed pull request, the result of its latest ATC run |
| `cm release status <tag>` | The result of the ATC run of the commit the release is built from |
| `cm intake list` | Whether each change request has its requirement file |

The trace reports above show the traces ATC found in the runs of a release.

The kit reads a run's result from the job status the store step recorded. It reads ATC's traces from the run's exports. It reads the numbers of ATC's summary exports as the run's measures. ATC's own reports stay in the evidence store for the people who review them.

### Runs Collected

Collect the runs ATC left in the evidence store, and check their evidence, so the kit's reports show each pull request's and each release's ATC result beside its approval. The configuration management lead collects the runs before each report. ATC Runs explains what each tool does. [Trace Reports](Trace-Reports.md) covers the reports of the traces ATC found.

This section needs the following.

- ATC running in your pipeline, with its store step writing to an evidence store. See [ATC](../../Configuration/ATC.md).
- The settings file's `atc` section, which names the evidence store. See Settings File on [ATC](../../Configuration/ATC.md).
- For the audit and the release status under Verification, the work item, code, and tag loads, which need a token. Unit Test Audit and Release Audit on [Releases](Releases.md) show them, and Record Store on [Records](Records.md) gives the loads in one sequence under Record Update.

### Dry Run

Collect ATC's run records as a dry run.

PowerShell:

```powershell
cm pipeline collect --dry-run
```

Git Bash:

```bash
cm pipeline collect --dry-run
```

The kit shows the collection report, with the store left as it was. The first line reads `Collect ATC runs`, then the time, and the second reads `Dry run: nothing written`.

| Line | On a dry run |
| --- | --- |
| `Read` | The count of run records under the evidence store |
| `New` | The count of runs a real collect would write |
| `Already loaded` | The count of runs the store has |
| `Another project's` | Present where the evidence store has runs of a project that neither the settings file's `project` line nor a listed repository's `project` line names. Their count. They are not written |
| `Another project's removed` | Present where the store has runs of such a project, from a past collect. Their count. The collect takes them out of the store |
| `Skipped` | `none`, or a file named `run.json` whose content is not a run record |
| `No bundle file` | Present for a run stored before the store step wrote bundle files. The kit keeps its run record alone |
| `Refused` | Present for a run whose evidence cannot be loaded, with the reason |

Under those lines the report has a block of lines for each run whose evidence a real collect would write. A block starts `Evidence of`, then the run's folder, and its lines give the counts of the rows. [Reports](../../Reference/Reports.md) explains each line under ATC Collection Report.

### Collect

Collect them.

PowerShell:

```powershell
cm pipeline collect
```

Git Bash:

```bash
cm pipeline collect
```

The kit shows the same report, with the `Dry run: nothing written` line left out. The `New` line counts the runs the store lacked, and the `Already loaded` line counts the ones it had. For a run with a bundle file, the collect also loads the run's evidence and shows the block that starts `Evidence of`, with the count of rows it wrote. Among them are the run's measures, the numbers its code coverage and traceability summaries give, which the warehouse loads for the dashboards. [Reports](../../Reference/Reports.md) explains them under ATC Collection Report. Run this again whenever you want the builds since the last time.

The collect keeps its report in the workspace folder, as the file `output/reports/collect-<time>.json`. `<time>` is when the collect ran, as the date and the time of day in UTC. The file has the report as JSON, with the figures of the lines the collect showed. A dry run leaves the folder as it was.

### Verification

List the runs and check their evidence.

PowerShell:

```powershell
cm pipeline runs --verify
```

Git Bash:

```bash
cm pipeline runs --verify
```

The kit shows one row for a run, newest first, with its result and `intact` in the `Evidence` column.

Run the unit test audit, and the release status where a release is tagged. `<tag>` is a release's tag, as `cm release list` lists the tags. Before the first release is tagged, the audit alone is the check.

PowerShell:

```powershell
cm pipeline audit
```

Git Bash:

```bash
cm pipeline audit
```

PowerShell:

```powershell
cm release status <tag>
```

Git Bash:

```bash
cm release status <tag>
```

The audit has an `ATC` column with `passed`, `passed with issues`, `failed`, or `none` for each completed pull request. The release status has an `ATC` row for the commit the release is built from.

| Where | Value | Meaning |
| --- | --- | --- |
| Run list, `Result` | `passed` | The job that ran ATC succeeded up to the store step, so each quality gate in the repository's ATC configuration passed |
| Run list, `Result` | `passed with issues` | The job succeeded with a warning |
| Run list, `Result` | `failed` | A quality gate or another step failed. The run's evidence is stored all the same |
| Run list, `Evidence` | `altered` or `missing` | A file of the run differs from its recorded checksum, or is gone |
| Audit, `Finding` | `ATC gates failed` | The pull request's latest ATC run failed, and it was completed all the same |
| Audit, `Finding` | `no ATC run` | The store lacks an ATC run of the pull request |
| Release status, `ATC` | `not run` | The store lacks an ATC run of the release's commit on the integration branch or built from the tag. A run of a pull request's build does not count. Have the build engineer queue the pipeline on the integration branch at the commit's id, then collect again. Gate. |

`cm pipeline audit` exits 1 when a row has a finding. `cm pipeline runs --verify` exits 1 when a run's evidence is not intact. `cm release status` exits 1 while the `ATC` row reads `failed`.

The run list's `Result` column and the release status's `ATC` row read the job's status when ATC's store step ran. With the kit's gate before the store step, a build the gate stopped reads `failed`. See [ATC](../../Configuration/ATC.md). Where the gate comes after the store step, such a build reads `passed` where ATC's gates passed, and the branch check and the release audit show the stop. See Branch List and Release Audit on [Releases](Releases.md).

A run that reads `passed` met the quality gates as they are configured. The test trace of the same build can still show a requirement as `failing` or `unverified`. See Run Result.

## Examples

On the development computer, the repository `Data-Viewer` of the project `CM-System` had its pipeline file's `trigger` name the integration branch `Data-Viewer-Dev` alone. The line `release_branches = ["test", "release/*"]` was then added to the table of `Data-Viewer` in the lead's settings file, in `C:\cm\projects\cm-workspace`.

`cm pipeline template --agent windows --repository Data-Viewer` showed the same file in PowerShell and in Bash, each with the installed kit. With the line left out, the `trigger` named `<integration-branch>` alone. With it, the `trigger` had a `branches` section. The `include` list under it named `<integration-branch>` first, then the items of the scheme, `test` and `release/*`. The file on `Data-Viewer-Dev` also names `main`, which a template run before this one wrote. The line was taken out of the settings file after the run.

The placeholders were replaced, and the file reached `Data-Viewer-Dev` by pull request 1453, linked to the approved Feature 3684. Build 1970 of `Data-Viewer-Dev` then started with the reason `individualCI` and passed. A branch `release/9.117` was made from `Data-Viewer-Dev`, and build 1971 started on it by the same trigger and passed.

A fix went into `release/9.117` by pull request 1454, linked to Feature 3685, which the product owner had not approved. The project lead approved the pull request, and it was completed. Build 1972 of `release/9.117` started by the trigger and failed at the gate's step with exit 2.

```text
Commit 8fcc6878a87eaac43e0b4c99a85db37cba77f912 is not on Data-Viewer-Dev in the store
```

The repository's copy of the settings file lacked the `release_branches` line. Pull request 1455 added the lines to the copy on `Data-Viewer-Dev`, and pull request 1456 promoted `Data-Viewer-Dev` into `release/9.117` as a basic merge. Build 1975 of `release/9.117` started by the trigger, and its gate stopped it on the fix.

```text
bf899ffb  cm-lead 2026-11-13T13:55:54Z                                                                      promotion
Branch: release/9.117, release branch
Flagged commits beneath it:
8fcc6878  cm-lead 2026-11-13T13:52:50Z  1454          3685    Feature  Data-Viewer 9.117: the hour c...  New                              unapproved
Decisions: cm-decisions.json
  Control: from 2026-03-22, decided by cm-chief; plan CM plan, branch control
```

![The log of the gate's step in build 1975 of release/9.117, with the promotion row, the line Branch: release/9.117, release branch, and the fix's row unapproved beneath it](../../../src/setup/examples/screenshots/gate-stopped-on-a-fix-in-a-release-branch.png)

The same gate run from a terminal in the lead's workspace showed the same `Branch:` line and the fix's row. It also flagged seven commits made before the fix `unauthorized`, since the workspace's store lacked the control day and the acceptances the repository's decisions file had. The last row of the Troubleshooting table covers that case.

The product owner approved Feature 3685. The build engineer queued the pipeline on `release/9.117` again, and build 1976 passed, with the promotion row alone.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The code load has not read the branch of the repository the list reads. With `--repository` left out, the message names the default repository and its integration branch. With `--repository`, the message names that repository and its branch | Run the code load |
| `No work items in the store; run cm record load work-items` | The work item load has not run | Run it |
| `Settings file lists no repository; add a table for each under code.repositories, or under repositories in the split layout's settings.toml` | The settings file is still to list a repository | Add a table for each repository. See Code Repositories Section on [Settings File](../../Reference/Settings-File.md). |
| `Settings file names no repository <unnamed-repository>; list it under code.repositories, or under repositories in the split layout's settings.toml` | The name given to `--repository` is in neither section | Give a repository the settings file names |
| `Settings file names the repository <repository> twice` | The settings file lists one repository twice, such as under a second name that differs only in capital letters | Take out the line under `code.repositories` that names the repository again |
| `<id> is a Bug; its change is <change-id>` | The id given to `cm change show` is work under a change | Give the change's id, which the message names. A message that ends `its change is none` means the work item stands outside each change. Give it a parent, or link it to work under a change |
| `Work item <id> is not in the store` | The id is wrong, or the work item load is out of date | Check the id, or run the work item load |
| `No code load has run; run cm record load code` | The code load has not run | Run the code load. See Branch List. |
| `Settings file has no section pipeline` | The settings file has a `pipeline` section, which is outside the kit's sections | Take the section out of `settings.toml`. See Troubleshooting on [Workspaces](../../Installation/Workspaces.md). |
| The table lacks the `ATC` column | The settings file lacks the `evidence_store` line of the `atc` section | Add the section. See ATC Runs. |
| `No commit: pass --commit or set BUILD_SOURCEVERSION` | The command lacks `--commit` | Add `--commit <sha>` |
| `Commit <sha> is not on <integration-branch> in the store` | The id is mistyped, or names a commit on another branch | Copy the id from `cm change list` |
| `Commit <sha> is not on <integration-branch>, or on a release branch or a protected branch of <repository>, in the store` | The id is mistyped, or the commit is on a branch the branching scheme names neither as a release branch nor as protected | Copy the id from the branch's history on the server. For a branch the gate is to cover, add it to the scheme. See Branching Scheme on [Repositories](../../Configuration/Repositories.md). |
| `Give eight characters or more of the commit` | The id given is shorter than eight characters | Copy the id from `cm change list` |
| `Commit <sha> matches <count> commits on <integration-branch>` | The eight or more characters given begin more than one commit's id | Give more of the id |
| `Environment variable CM_TOKEN is not set`, or the same for the variable the `token_variable` line names | That variable is unset in the terminal | Set the variable, as the prerequisites say |
| `refused the credential (401)` | The token expired or is mistyped | Make a new token on the server and set the variable again |
| `refused the credential (401)` | The pipeline's token expired | Ask the pipeline engineer to put a new token in the pipeline's `cm-token` variable |
| `Commit <sha> is not on <integration-branch> in the store`, or the same with `or on a release branch or a protected branch` | The build was made from a branch the gate does not cover | Run the pipeline on the integration branch, or on a release branch or a protected branch of the branching scheme |
| `Commit <sha> is not on <integration-branch> in the store`, with exit 2, in a build of a release branch the trigger started | The repository's branching lines leave out the release branches. With the split layout, they are in its `cm-repository.toml`, which the build reads from the integration branch. With one settings file, they are in the repository's copy of the settings file on the release branch | With the split layout, add the `branching` lines to `cm-repository.toml` and bring it to the integration branch by a pull request. With one settings file, add them to the copy on the integration branch, and promote it into the release branch. See Settings File In The Repository under Release And Protected Branches |
| `Could not reach`, then the address | The agent cannot reach the server | Ask the pipeline engineer to check the agent |
| `is not a decisions file for <integration-branch>` | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so cm-kit 0.1.0 wrote it` | The `cm-decisions.json` in the repository was written by cm-kit 0.1.0, which left out the workspace name | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as the folder of another project, or on another network | Ask the configuration management lead to write the file in the project's own folder and bring it to the branch |
| The step passes a commit that the lead's branch check flags | The repository's `cm-decisions.json` has a decision, such as a control day, that the lead's store lacks, and the gate reads the file in each build | Ask the configuration management lead to write the file again and bring it to the branch. See Acceptance on [Governance](Governance.md). |
| A run's `Written` line lacks `measures`, or the warehouse lacks measures of a run | The run was collected by a kit that did not keep the measures, and a collect reads a run's evidence once | Run `cm pipeline collect --reload`, then export and load the facts again |
| `Settings file names no atc.evidence_store` | The settings file lacks the `atc` section or its `evidence_store` line | Add the line |
| `is not valid TOML: Cannot declare`, then `atc` and `twice` | The file has the `[atc]` line twice | Open the file, move the lines under the second `[atc]` line up under the first, and delete the second `[atc]` line |
| `No folder: <evidence-store>` | The path is wrong, or the evidence store is on a drive this computer has not opened | Correct the path, or open the drive. Where this computer cannot open the folder at all, use a copy in the workspace folder. See Evidence Store on [ATC](../../Configuration/ATC.md). |
| `Skipped:` names a `run.json` | A file of that name under the evidence store has content that is not a run record | Look at the file. ATC's store step writes each run record whole |
| The audit's `ATC` column reads `none` for a pull request that had a build | The runs were collected before that build was stored | Collect again |
| `No code load has run; run cm record load code` | The audit needs the pull requests | Run `cm record load code`, with the token set |
| `Refused:` names a run | The run's evidence could not be loaded, and the line gives the reason | Look the reason up under ATC Collection Report on [Reports](../../Reference/Reports.md), and take it to the pipeline engineer. The run's record is collected all the same |
| A specification's table in the parents report has zero rows, or the collect's `Source paths not made relative` line stays above 0, after you added lines to the `atc` section | The runs were collected before the lines were there, and a collect reads a run's evidence once | Run `cm pipeline collect --reload` |
| `is not valid TOML: Unescaped`, then a backslash | A Windows path is written with backslashes inside double quotation marks | Write the path with forward slashes, or in single quotation marks |
| `is not valid TOML: Invalid statement`, then a line number at the end of the file | The lines were added with `>>` or `Out-File -Append` in Windows PowerShell, which write them in another encoding | Open the file in a text editor, delete what was added at its end, and save the file as UTF-8. Then add the lines again. See Settings File on [ATC](../../Configuration/ATC.md). |
