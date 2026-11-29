# Governance

Governance records what people decide about the findings of a release audit and about flagged commits on the integration branch, and reports the approvals the record has. The configuration management lead runs it, with the chief engineer's decisions. Release Kinds on [Concepts](Concepts.md) covers the audit itself, and Change Rule on [Concepts](Concepts.md) covers the gate a build runs.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Control Change

Record the point from which the kit's rule governs the integration branch. The configuration management lead does this once for each integration branch, in its workspace folder, when the branch comes under control, on the chief engineer's decision. Ask the chief engineer for the decision first, and come back to this page with it. The loads and the checks run before it too, and each commit reads by the rule until the control change is recorded. Change Rule on [Concepts](Concepts.md) explains the rule.

The control point takes one of three forms.

| Form | When | What the earlier commits read |
| --- | --- | --- |
| A day | The branch's history began in Git, and the rule governs from the day the first pull request's commits reached it | `before control` |
| An audited release | Control starts from a release that was audited before the kit was in use, by its tag | `before control` |
| A converted commit | The branch's history was converted from Subversion, and the rule governs from its last converted commit | `converted` |

Each form takes the part of the program's CM plan that names the milestone at which the branch comes under control, as its plan reference.

This section needs the following.

- The work items and the code loaded, and for an audited release the tags. See Branch List on [Change Control](Change-Control.md). The loads need a token.
- The chief engineer's decision, in the form [Roles](../../Introduction/Roles.md) gives under Decision Form, with the plan reference where the program's CM plan names the milestone. Bring the chief engineer the branch list from `cm change list`, and point out the rows that read `unauthorized` and the rows of the first pull request.
- For a day, the day. It is the day the first pull request's commits reached the integration branch, which the `Date` column of the branch list shows for those commits. The chief engineer can choose a later day. The commits between then read `before control` too, and the decision form says why.
- For an audited release, its tag, `<control-tag>`, and where the record of its audit is kept, `<audit-reference>`, such as a document number or a folder.
- For a converted branch, its last converted commit, which the conversion showed when it pushed the branch. To find it again, take the newest commit on the branch whose message has a `git-svn-id:` line.
- A clone of the repository, or the server's Files page, for reading the decisions file the integration branch has.

### Policy In Effect

Print the policy the branch has now, before you record a change to it.

PowerShell:

```powershell
cm governance control
```

Git Bash:

```bash
cm governance control
```

The kit shows `Policy in effect on`, the branch, and a line for each part of the branch's policy. The line `Control:` reads `none`, or names the control point recorded, who decided it, and its plan reference.

Also read the decisions file the integration branch has. It is `cm-decisions.json` at the top of the repository, on the server's Files page with the integration branch selected, or in a clone with `git show origin/<integration-branch>:cm-decisions.json`. The builds judge by that file, and a build's log shows the same lines under `Decisions:`. On a branch that is yet to get a decisions file, the Files page lists the repository's files with `cm-decisions.json` missing, and `git show` shows `fatal: path 'cm-decisions.json' does not exist`. The builds then judge each commit by the rule alone. A build refuses a file whose branch, workspace, or network is another, or whose entries are in another form. See Decisions File on [Reports](../../Reference/Reports.md). A control point in the file that the store lacks was recorded in another workspace folder, or written by hand. Confirm it with the chief engineer, or replace it by this page's steps.

### Control Day

`<day>` is the day, written as year, month, and day with hyphens. `<name>` is the name of the person who decided it, and `<reason>` is the reason in a few words. `<plan-reference>` is the part of the CM plan that names the milestone. Leave `--plan` out when the plan is yet to name the milestone, and the policy reads `not stated`. Put quotation marks round each value that has a space in it. Run it with `--dry-run` first to check it, and the store stays as it was.

PowerShell:

```powershell
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>
```

Git Bash:

```bash
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>
```

The kit shows the branch's name, `is controlled from`, the day, and the name. A commit dated before the day reads `before control`, whatever status the rule gave it. A commit's `Date` is in UTC, so a commit made late in your evening can have the next day's date.

| Commit | Status |
| --- | --- |
| Dated before the day | `before control`, whatever the rule gave it |
| Dated on the day or after it | The rule's status |
| The first pull request's commits, dated on the day | The rule's status, which is `authorized` once their change is approved |
| A direct push dated on the day or after it | `unauthorized`, until it is accepted |

### Audited Release

In place of a day, record the release audited before the kit as the control point. Where the release's media is recorded, compare the tag's build with it first with `cm release verify`, and give the chief engineer the result for the decision form.

PowerShell:

```powershell
cm governance control --tag <control-tag> --audit <audit-reference> --by <name> --reason <reason> --plan <plan-reference>
```

Git Bash:

```bash
cm governance control --tag <control-tag> --audit <audit-reference> --by <name> --reason <reason> --plan <plan-reference>
```

The kit shows that the branch is controlled from the release, with the first eight characters of the commit its tag marks. Run the code load again. The load reads from the server the commits that commit reaches, and the next list reads each of them `before control`. Where a release is recorded, the control day does not apply to the branch.

### Converted Commit

For a branch whose history was converted from Subversion, record its last converted commit in place of a day. `<commit>` is its id, or its first seven characters or more. A converted commit keeps the date Subversion gave it, so a day cannot tell the converted history from a later copy of a commit, and the control commit can. The kit records a commit the store lists on the branch, so run the code load first.

PowerShell:

```powershell
cm governance control --commit <commit> --by <name> --reason <reason> --plan <plan-reference>
```

Git Bash:

```bash
cm governance control --commit <commit> --by <name> --reason <reason> --plan <plan-reference>
```

The kit shows the branch's name, `is controlled from commit`, the whole id, and the name. Run the code load again, and the next list reads each commit the control commit reaches `converted`.

### Branch List After The Record

List the branch again.

PowerShell:

```powershell
cm change list
```

Git Bash:

```bash
cm change list
```

The commits before the day or the commit you recorded read as the table at the start of Control Change gives for that form.

### Withdrawn Control Commit

To take a converted commit or an audited release back, record its withdrawal with the name of the person who decided it and the reason. `<name>` is that person's name, and `<reason>` is the reason in a few words. Run it with `--dry-run` first to check it.

PowerShell:

```powershell
cm governance control --withdraw --by <name> --reason <reason>
```

Git Bash:

```bash
cm governance control --withdraw --by <name> --reason <reason>
```

The kit shows what it withdrew, then the control point the branch has after it. That is the control day for a branch that has one recorded, or the line `<integration-branch> has no control point`. Its last line names the command that writes the decisions file.

```text
The control commit <commit> of <integration-branch> is withdrawn by <name>: <reason>
<integration-branch> has no control point
Write the decisions file and bring it to the integration branch: cm governance decisions
```

Where the branch has a control day, the second line reads `<integration-branch> is controlled from`, then the day, and `again`. With `--repository`, the last line ends with `--repository` and the repository's name.

The record stays, with who withdrew it, when, and why. `cm governance control` reads `none`, or the day, on its line `Control:`, and names the withdrawn record on a line `Withdrawn control:`. The commits it reached read their own status again in the next list, and the release audit judges them by the rule. A control day is not withdrawn. Record another day in its place. See Control Day.

Give the withdrawal to the builds. See Decisions File. The decisions file written after it leaves out the control commit, so a build judges the branch as it did before that control point. Until that file is on the integration branch, each build still passes the commits the withdrawn control point reached.

### Control Change For The Builds

Give the control change to the builds. See Decisions File. A build makes a store of its own, so the gate in a build has the control point only from the decisions file on the integration branch. Until the file is there, each build stops on each commit before the control change that the rule flags.

### Each Repository

Each repository's integration branch has a control change of its own. The commands on this page that record a control change work on the default repository's branch. For another repository, add `--repository <repository>` to each of them, and the control change applies to that branch alone. `cm governance control` alone shows each repository's control change, each under a line with its name and its branch. Record one for each repository the team governs. Then bring each to its repository's builds. See Decisions File.

### Another Repository On The Branch

The kit stores the control change and the acceptances under the repository and its integration branch. Two repositories whose integration branches have the same name, such as `DevMaster` in two projects, each keep their own. When you change the settings file's default repository, the other repository's decisions stay with it. Record the control point of the repository you made the default by this page's steps.

### Result

`cm governance control` names the control point and its plan reference on its line `Control:`. `before control` and `converted` count as passing. The branch check and the release audit pass those commits. In a build, the commits pass once the decisions file with the control change is on the integration branch.

A commit made after the control point is judged by the rule. Where a direct push came after the first pull request, leave the control day where it is, since a day that clears the push would clear each flagged pull request commit before it too. Accept the push instead. See Acceptance. The same goes for the commit that started the repository where its date is the first pull request's day. A control day recorded again replaces the day the store has, and the next list follows it. A control commit and a control release are kept apart from the day, and either takes the day's place while it stands. So a day recorded after one of them is kept and does not change how the branch reads, and the command says so. To take a control commit or a control release back, withdraw it. See Withdrawn Control Commit. A control commit recorded while another stands takes its place. The kit refuses a day after today.

## Acceptance

Settle a commit the rule flags on the integration branch: correct it where its trace can be restored, record an acceptance that the chief engineer approves for a commit whose trace is lost, and give that decision to the builds. The configuration management lead does this when a branch check or a build flags a commit. A commit pushed straight to the branch is the usual case for an acceptance. A commit whose change the product owner refuses is another. One acceptance can cover a run of flagged commits, such as the commits of the weeks after control while the team learns to link its pull requests. Until each flagged commit is settled, the branch check exits 1, the gate stops each build of the branch, and a release audit that covers the commit fails. Change Rule on [Concepts](Concepts.md) explains the rule, and Report Period covers a period in which the gate reports and does not stop.

An acceptance is the team's own disposition on its development line. Deviations and waivers against the customer's baselines go through the customer's own process.

This section needs the following.

- The work items and the code loaded. See Branch List on [Change Control](Change-Control.md). Proposing a run reads the server's history, so it needs a token with the scope Code (Read). See [Tokens](../../Installation/Tokens.md).
- For an acceptance, the fields the chief engineer and you agree, in the form [Roles](../../Introduction/Roles.md) gives under Decision Form. The classification is `minor` or `major` by the criteria of the program's CM plan. The justification, the cause, and the corrective action with its owner and due day come next. The chief engineer reads each commit's files on the server's commit page first. See Branch List on [Change Control](Change-Control.md).
- The finding's owner recorded, where the commit is a finding of a release. See Baseline Audit on [Releases](Releases.md). The finding then reads `resolved` once the commit is accepted.

### Flagged Commits

PowerShell:

```powershell
cm change list
```

Git Bash:

```bash
cm change list
```

Each row that does not read `authorized`, `before control`, `accepted`, `converted`, `promotion`, or `closed` is flagged. The `Commit` column has each commit's id as the next steps need it. The rows run newest first.

### Corrections

Correct a commit first where its trace can be restored, so an acceptance covers only the commits that cannot be.

| Status | Correction |
| --- | --- |
| `unlinked` | The developer links the pull request to its Feature or parentless Bug. See Pull Request on [Development](Development.md). |
| `unapproved` | The product owner approves the change, where they will |
| `bypassed` | The product owner approves the change, and the team lead says why the policies were bypassed |

Load the work items and the code again, and list the branch. A corrected commit reads `authorized`. The commits still flagged are the ones to accept, such as a commit pushed straight to the branch, which reads `unauthorized`.

### Proposal

For one commit, give its id. `<commit>` is the id from the list. `<name>` is your name. `<reason>` is the justification, `<class>` the classification, `<cause>` the cause, `<action>` the corrective action, `<owner>` its owner, and `<due-day>` its due day as year-month-day. Put quotation marks round each value that has a space in it.

PowerShell:

```powershell
cm governance settle <commit> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

Git Bash:

```bash
cm governance settle <commit> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

For a run, give `--from <from-commit>` and `--through <through-commit>` in place of the commit. `<from-commit>` is the oldest flagged commit of the run, the lowest in the list, and `<through-commit>` the newest, the highest.

PowerShell:

```powershell
cm governance settle --from <from-commit> --through <through-commit> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

Git Bash:

```bash
cm governance settle --from <from-commit> --through <through-commit> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

The kit shows `Acceptance A-1 proposed for`, the count of its commits, the branch, and your name, then a row for each commit it covers, with its pull request, status, and date. The commits of the run that pass are left out and keep their status. A line `Evidence:` names the file that keeps the list. The commits keep the status they had until the chief engineer approves. `--description <description>`, `--limitations <limitations>`, and `--closure <closure>` add those fields, and `--dry-run` checks the proposal and leaves the store as it was.

### Chief Engineer's Decision

Send the chief engineer the identifier and the evidence file. The chief engineer reads the list and gives you the decision in writing. See Decision Form on [Roles](../../Introduction/Roles.md). Record it with the identifier. `<acceptance-id>` is the identifier the proposal showed, and `<name>` the chief engineer's name.

PowerShell:

```powershell
cm governance settle <acceptance-id> --approve --by <name>
```

Git Bash:

```bash
cm governance settle <acceptance-id> --approve --by <name>
```

The kit shows `Acceptance`, the identifier, the branch, `is approved by`, and the name. Where the chief engineer defers or disapproves it, record that with `--defer` or `--disapprove` in place of `--approve`, with `--reason <reason>`. The acceptance stays on record either way. The kit refuses an approval where a commit of the acceptance reads otherwise than when you proposed it, and names each such commit. Propose it again then.

### Decision For The Builds

Give the decision to the builds. See Decisions File. Until the decisions file with the approved acceptance is on the integration branch, each build still stops on those commits.

### Corrective Action

List the acceptances.

PowerShell:

```powershell
cm governance settled
```

Git Bash:

```bash
cm governance settled
```

The kit shows a row for each acceptance, with its classification, disposition, what it covers, and its corrective action's owner, due day, and state. An action open past its due day reads `overdue`. Each release's findings list names the approved acceptances whose action is open, under `Corrective actions open:`, so the chief engineer reviews each one at least once a release. Record each due day the chief engineer sets.

PowerShell:

```powershell
cm governance settle <acceptance-id> --reschedule --due <due-day> --by <name>
```

Git Bash:

```bash
cm governance settle <acceptance-id> --reschedule --due <due-day> --by <name>
```

Once the action is done, record the close. The commits stay accepted.

PowerShell:

```powershell
cm governance settle <acceptance-id> --close --by <name> --reason <reason>
```

Git Bash:

```bash
cm governance settle <acceptance-id> --close --by <name> --reason <reason>
```

Bring each of these to the builds.

### Words On This Page

| Word | What it is |
| --- | --- |
| Acceptance | A record that names the flagged commits it covers, why they are accepted, what caused them, and the action that keeps them from recurring, with its owner and due day. Its identifier is `A-` and a number |
| Run | The commits from one commit through a later one on the branch. The kit reads the run from the server's history, so it covers the commits merged in between |
| Disposition | The chief engineer's decision on an acceptance: `approved`, `deferred`, `disapproved`, or `closed` once its corrective action is done. It is `proposed` until then |

### Each Repository

The `cm governance settle` command works on the default repository's integration branch. With several repositories, `cm governance settled` run alone lists each repository's acceptances under its name. For a commit on another repository's branch, add `--repository <repository>` to each `cm governance settle` and `cm governance settled` command, and find the commit with `cm change list --repository <repository>`. Then bring the acceptance to that repository's builds. See Decisions File.

### Withdrawn Acceptance

To take an acceptance back, record its withdrawal with your name. The record stays, with who withdrew it and when, and its commits read their own status again in the next list.

PowerShell:

```powershell
cm governance settle <acceptance-id> --withdraw --by <name>
```

Git Bash:

```bash
cm governance settle <acceptance-id> --withdraw --by <name>
```

A commit that cm-kit 0.1.0 accepted on its own is listed under the acceptances. Withdraw it with its id in place of the identifier. Give the withdrawal to the builds. See Decisions File.

### Result

List the branch again. Each commit the approved acceptance covers reads `accepted` in the `Status` column, and `accepted` counts as passing. The command exits 0 once each row passes. `cm change list --json` gives each row's own status beside it, and the acceptance that covers it.

Once the file is on the integration branch, the commits read `accepted` in the builds as well, and the gate passes when the commit being built and the commits beneath it pass. See Decisions File. The build's log names the acceptance on its line `Acceptances:`.

## Report Period

Let the gate report a flagged commit and not stop the build, for a period that ends by itself on a day you set. The configuration management lead records the period on the chief engineer's decision, for a team new to the rule while it learns to bring each commit in under an approved change. The release audit still judges each release, so a flagged commit is a finding before the release ships. A period is an acceptance whose effectivity is a period, with a cause and a corrective action like any other. See Acceptance.

A period meant to last is a change to the branch's policy through the program's CM plan, and the kit refuses an end day further ahead than the settings file allows.

This section needs the following.

- The longest period the team allows, in days, on the `code` section's `report_period_days` line. It is 90 days where the line is absent. [Settings File](../../Reference/Settings-File.md) gives the line.
- The chief engineer's decision in writing, in the form [Roles](../../Introduction/Roles.md) gives under Decision Form, with the period's end day and the acceptance's fields. Its corrective action is the team's plan to meet the rule by the end day.
- Each build that should report runs `cm pipeline gate` with `--stop` left out. The deployment gate runs with `--stop`, so a deployment stops on a flagged commit in any period. See [Pipelines](../../Configuration/Pipelines.md).

### Proposal

`<report-end-day>` is the last day of the period, as year-month-day. The other values are the acceptance's fields. See Acceptance. For another repository's branch, add `--repository <repository>` to each command of this section.

PowerShell:

```powershell
cm governance settle --report --until <report-end-day> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

Git Bash:

```bash
cm governance settle --report --until <report-end-day> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

The kit shows `Acceptance`, the identifier, `proposed for a report period on`, the branch, `until`, the end day, and your name, then the evidence file. The period runs from today through the end day once it is approved.

### Chief Engineer's Approval

PowerShell:

```powershell
cm governance settle <acceptance-id> --approve --by <name>
```

Git Bash:

```bash
cm governance settle <acceptance-id> --approve --by <name>
```

The kit shows that the acceptance is approved.

### Period For The Builds

Bring the decisions file to the integration branch. See Decisions File. The file gives the period under `report_until`.

Print the branch's policy in effect.

PowerShell:

```powershell
cm governance control
```

Git Bash:

```bash
cm governance control
```

The line `Report period:` names the acceptance and `until` the end day.

In a build of the integration branch with a flagged commit, the gate's log shows `Reported, not stopped:` with the acceptance and the end day, the build goes on, and the gate's evidence file names the mode `report`. From the day after the end day the gate stops the build on a flagged commit again, and shows that the period ended. The release audit and the release's findings list judge each release the same way whether a period is in effect or over.

## Decisions File

Bring the governance decisions of an integration branch to its builds. The kit writes them to `cm-decisions.json` at the top of the repository's clone. You commit the file on a branch and bring it to the integration branch with a pull request the chief engineer's group approves. The configuration management lead does this after each decision recorded in the workspace.

| Decision | Recorded as |
| --- | --- |
| A control day, an audited release, or a converted commit, and the withdrawal of either of the last two | Control Change |
| An acceptance approved, closed, or withdrawn, and a changed due day of its corrective action | Acceptance |
| A report period approved or withdrawn | Report Period |
| A release closed or its close withdrawn | Baseline Audit on [Releases](Releases.md) |

A build loads a store of its own from the server, and takes its decisions from `cm-decisions.json` at the top of the integration branch. Until the file is there, each build judges the commits by the rule alone.

This section needs the following.

- The repository's clone, listed in `cm-local.toml` under `clones` as `"<repository>" = "<clone-folder>"`. Clone a repository that is yet to have one, and add the line. See Local File on [Settings File](../../Reference/Settings-File.md).
- A pipeline of the repository that runs the gate, with its file on the integration branch. It is the pull request pipeline, with `cm-pipeline.yml` and `cm-repository.toml`. Or it is the ATC build, whose file extends the compliance stage. See [Pipelines](../../Configuration/Pipelines.md) and [ATC](../../Configuration/ATC.md). The server queues the branch's builds once the pipeline's file is on it.
- The chief engineer's decision recorded in the workspace, with the name of the person who decided.
- The commit check's environment on the path of the terminal, where the developers installed ATC's commit check in the clone. Git runs `atc-lab` at each commit, also at yours. Developer Computers on [ATC](../../Configuration/ATC.md) gives the command under After A Restart.
- The kit's wheel on each build agent, at the version that reads each entry the file has. A build with a kit below that version skips each acceptance's disposition, report period, and closed release, so it stops where your kit passes. See [Upgrades](../../Maintenance/Upgrades.md).

### Feature And Branch

Make the branch in the repository's clone, not in the workspace folder. The workspace folder is a clone of the settings repository, and a branch made there goes to the wrong repository.

The branch is named by the id of a Feature for the kit's own files, with a title such as `Keep the kit's own files in <repository>`. Make the Feature once. The product owner approves it once, and each later decisions file uses it again. See Feature Branch on [Pipelines](../../Configuration/Pipelines.md). `<work-item>` is the Feature's id.

Make the branch from the integration branch as the server has it now. The branch of the last decisions file, with the same name, may still be on the server. Delete it there first, under Repos, then Branches, then the three dots beside it. A pull request completed with Delete source branch selected deletes it for you. `--prune` then makes the clone forget it.

PowerShell:

```powershell
cd <clone-folder>
git fetch --prune origin
git switch -C <work-item> origin/<integration-branch>
```

Git Bash:

```bash
cd <clone-folder>
git fetch --prune origin
git switch -C <work-item> origin/<integration-branch>
```

Git shows `Switched to a new branch` and the name, or `Switched to and reset branch` for a branch made before. Where it also shows `Your branch and 'origin/<work-item>' have diverged`, the clone still has the deleted branch. Go on, since the push makes the branch again. Where Git cannot sign in, give it the token. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md).

### File

Write the file into the clone. The command names the workspace folder, so it reads your store while the terminal stays in the clone.

PowerShell:

```powershell
cm --workspace <workspace-folder> governance decisions --repository <repository>
```

Git Bash:

```bash
cm --workspace <workspace-folder> governance decisions --repository <repository>
```

The kit shows `Decisions file:` and the file's path, `<clone-folder>\cm-decisions.json`, then the next step: a commit on a branch named by the Feature's id, and a pull request into `<integration-branch>`. The file has the branch's decisions, whose entries [Reports](../../Reference/Reports.md) gives under Decisions File.

Before it writes over the clone's `cm-decisions.json`, the kit compares that file with yours. Where the clone's file has a decision your store lacks, such as an acceptance another lead recorded, the kit names each one, leaves the file as it was, and exits 2. Record each decision in your workspace, as the page that records it gives, and run the command again. Where the decision was withdrawn in your workspace, give `--replace` to write over the file.

For a repository missing from the `clones` section of `cm-local.toml`, the kit writes `decisions.json` under `output\decisions\<repository>` in the workspace folder and says where it belongs. List the clone and run the command again, so the file goes into the clone.

### Commit And Push

Commit the file in the clone, on the branch.

PowerShell:

```powershell
cd <clone-folder>
git add cm-decisions.json
git commit -m "Bring the governance decisions to the builds"
git log -1
git push -u origin <work-item>
```

Git Bash:

```bash
cd <clone-folder>
git add cm-decisions.json
git commit -m "Bring the governance decisions to the builds"
git log -1
git push -u origin <work-item>
```

`git log -1` shows your commit. Where the clone's commit check showed `Failed` or ``Executable `atc-lab` not found``, Git stopped before the commit, and the Troubleshooting table gives the fix. Where the server refuses the push with `TF402455`, a blocking policy covers each branch of the repository. Push on a branch of another name, and link the pull request to the Feature yourself. See Pull Request on [Development](Development.md).

### Pull Request

Open the pull request from the branch into the integration branch. See Pull Request on [Development](Development.md). The server adds the reviewers its policies require. The team lead and a project lead vote on it from accounts other than yours. Have them vote once the Reviewers list shows the required groups, since the server can reset a vote cast before then. The server also lists `<decision-group>` on a branch with the required reviewer for the decisions file, and a member of that group votes. That vote is the server's record of the decision.

Once the votes and the build pass, complete the pull request with a squash merge. In the box that opens, clear Complete associated work items after merging, so the Feature stays approved for the next decisions file. The box keeps the choice made last.

### Each Repository

A decision is for one repository's integration branch. Do the steps in that repository's clone, with its values. The filled manual has the default repository's `<repository>`, `<clone-folder>`, and `<integration-branch>` in place, so for another repository put its values in their place. See [Filled Manuals](../../Installation/Filled-Manuals.md). Where a decision is for several repositories, such as a control day the team sets for each, do the steps once for each. A repository's builds refuse another repository's file with `is not a decisions file for <integration-branch>`.

### Result

Have the build engineer queue the pipeline on the integration branch once the pull request is completed. See Stopped Builds on [Change Control](../../Troubleshooting/Change-Control.md). The gate step's log shows `Decisions:` with the file's name, then the branch's policy in effect, one line each: `Control`, `Report period`, `Closed release`, and `Acceptances`. They read as `cm governance control` reads them in your workspace. The gate judges the commit being built and the commits beneath it by those decisions.

A log that shows the decisions on the line `Decisions:` alone, ending with a count of accepted commits, means the agent's kit cannot read the file's form. Put the kit's wheel on the agent, and queue the build again. See [Upgrades](../../Maintenance/Upgrades.md).

## Examples

On the development computer, the control commit of the repository `Data-Viewer` was recorded, brought to the builds, withdrawn, and brought to the builds again. The workspace was the lead's own, `C:\cm\projects\cm-workspace`, whose store has the branch's control day and its acceptances. The kit's commands and Git ran in PowerShell.

The branch's policy in effect before the record had the day.

```text
PS C:\cm\projects\cm-workspace> cm governance control --repository Data-Viewer
Policy in effect on Data-Viewer-Dev
Control: from 2026-03-22, decided by cm-chief; plan CM plan, branch control
Report period: none
Closed release: none
Acceptances: A-4, A-5
```

Pull request 1491 brought commit `98bf9d84` to `Data-Viewer-Dev`, linked to Feature 3753, which the product owner had not approved. Build 2097 of the branch, started by its trigger, stopped on it as `unapproved`. After the loads of the work items and the code, the commit was recorded as the control commit, with `--dry-run` first.

```text
PS C:\cm\projects\cm-workspace> cm governance control --commit 98bf9d84 --by cm-chief --reason 'The branch is held to the change rule from the commit after this one' --plan 'CM plan, branch control' --repository Data-Viewer
Data-Viewer-Dev is controlled from commit 98bf9d842782c9fd8d7baed1bec2bcc7e5471e68, decided by cm-chief
```

`cm change list --repository Data-Viewer` still read `98bf9d84` as `unapproved` until the next code load. After it, the list read `98bf9d84` and each commit before it `converted`. `cm governance decisions --repository Data-Viewer` wrote the file. The file it wrote differed from the branch's `cm-decisions.json` in its `controlled_from_commit` entry alone, so the store had each decision the branch's file had.

Pull request 1492, linked to the approved Feature 3754, brought the file. The chief engineers' group, the team leads, and the project leads were under Required. Build 2099 of the branch then passed.

The control commit was withdrawn.

```text
PS C:\cm\projects\cm-workspace> cm governance control --withdraw --by cm-chief --reason 'The branch was not converted from Subversion' --repository Data-Viewer
The control commit 98bf9d84 of Data-Viewer-Dev is withdrawn by cm-chief: The branch was not converted from Subversion
Data-Viewer-Dev is controlled from 2026-03-22 again
Write the decisions file and bring it to the integration branch: cm governance decisions --repository Data-Viewer
PS C:\cm\projects\cm-workspace> cm governance control --repository Data-Viewer
Policy in effect on Data-Viewer-Dev
Control: from 2026-03-22, decided by cm-chief; plan CM plan, branch control
Report period: none
Closed release: none
Acceptances: A-4, A-5
Withdrawn control: commit 98bf9d84, converted, withdrawn by cm-chief on 2026-11-14: The branch was not converted from Subversion
```

After the code load, the branch list read `98bf9d84` as `unapproved`. The merge commit of pull request 1492 read `unlinked` until the work item load brought Feature 3754 into the store. It then read `authorized`.

Pull request 1493 brought the file written after the withdrawal. The project lead's first vote was reset with `Changes pushed to source branch`, since the branch's push reached the server in the same second, and the project lead voted again. Build 2111 of the branch stopped on `98bf9d84`.

![The log of the gate's step in build 2111 of Data-Viewer-Dev, with the control day on the Control line and commit 98bf9d84 unapproved beneath the built commit](../../../src/setup/examples/screenshots/gate-stopped-after-a-withdrawn-control-commit.png)

The product owner approved Feature 3753. The build engineer queued the pipeline on `Data-Viewer-Dev` again, and build 2113 passed.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No record store: <workspace-folder>/record.db; run cm record create` | The store is yet to be made in the workspace folder | Make the store and run the loads. See [First Run](../../Introduction/First-Run.md). |
| `Give --by and --reason with the day`, or with the commit or the tag | The command lacks the name or the reason | Add both |
| `date <day> is not year-month-day` | The day is written another way | Write it as `2026-10-07` |
| `Settings file lists no repository; add a table for each under code.repositories, or under repositories in the split layout's settings.toml` | The settings file is yet to list a repository | Add a table for each repository. See Code Repositories Section on [Settings File](../../Reference/Settings-File.md). |
| `is after today` | The day is in the future | Give a day on or before today |
| `Give the day before --by and --reason` | The command has a name or a reason, and the day, commit, or tag is missing | Put the day after `control` |
| `Give --audit, where the record of the release's audit made before the kit is kept` | The tag form lacks the audit reference | Add `--audit` |
| `<integration-branch> has no control commit or control release to withdraw` | The branch has a control day alone, or its control point is yet to be recorded, or its control commit is withdrawn already | Read the branch's control point with `cm governance control`. For a day, record another day in its place |
| `Give --by and --reason with --withdraw: who withdraws it, and why` | The withdrawal lacks the name or the reason | Add both |
| `--withdraw takes no day, commit, or tag` | The withdrawal was given a day, `--commit`, or `--tag` | Leave them out. The command withdraws the control commit or the control release the branch has |
| `No tag <control-tag> in the store; run cm record load tags` | The tag load has not read the tag | Run the tag load |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | Listing the branch needs the loads | Run the loads |
| `<commit> is shorter than seven characters` | The commit is given by too few characters | Give its first seven characters or more |
| `<commit> is no commit the store lists on <branch>` | The commit, or the tag's commit, is on another branch, or the code load has not run since it was pushed | Run the code load, then give a commit of the integration branch |
| `<commit> names more than one commit on <branch>` | Two commits start with the characters given | Give more of its id |
| `Commit <commit> is not on <integration-branch> in the store` | The id is mistyped, or names a commit on another branch | Copy the id from `cm change list` |
| `Give eight characters or more of the commit` | The id given is shorter than eight characters | Copy the id from `cm change list` |
| `Commit <commit> matches <count> commits on <integration-branch>` | The eight or more characters given begin more than one commit's id | Give more of the id |
| `No commit of these needs an acceptance; each passes` | Each commit given passes already | Leave it as it is |
| `Give --by, the person who proposes the acceptance` | The proposal lacks your name | Add `--by <name>` |
| `Give`, then the options left out, then `with the commits; each acceptance has them` | The proposal lacks a field | Add each option the message names |
| `is covered by <acceptance-id>, which is in effect` | An approved acceptance covers the commit already | Leave it as it is, or withdraw that acceptance first |
| `does not reach commit <from-commit>; give the older first` | The `--through` commit is older than the `--from` commit, or on another line | Give the oldest flagged commit as `--from` and the newest as `--through` |
| `<acceptance-id>'s commits changed since it was proposed` | A commit was corrected, or flagged otherwise, after the proposal | Propose the acceptance again |
| `<acceptance-id> is <disposition>; it cannot be approved` | The acceptance is approved, disapproved, or closed already | Leave an approved acceptance as it is. Propose another one for a disapproved or closed one |
| `Give <acceptance-id> one of --approve` and the others | The identifier was given, and the disposition was left out | Add the disposition the chief engineer gave |
| `has no acceptance to withdraw` | The commit form withdraws an acceptance cm-kit 0.1.0 made, and this commit's acceptances came from a version after it | Withdraw the acceptance by its identifier |
| `<token-variable> is not set, and Credential Manager has no cm-kit/<token-variable>` | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../../Installation/Tokens.md). |
| `No work items in the store; run cm record load work-items` | The list needs the loads | Run the loads |
| `unrecognized arguments`, then part of a value | A value with a space in it is missing its quotation marks | Put quotation marks round the value |
| `End day <report-end-day> is more than <count> days after <day>` | The end day is further ahead than `report_period_days` allows | Choose an earlier end day. A longer period is a change to the branch's policy |
| `End day <report-end-day> is before <day>` | The end day passed | Choose today or a later day |
| `Give --until, the last day of the report period, with --report` | The command lacks the end day | Add `--until` |
| `--report takes no commit` | The command names a commit or a run as well | Remove the commit, `--from`, and `--through` |
| `Report period <acceptance-id> ended <report-end-day>; the gate stops` | The period ended | Settle the flagged commits, or propose another period with its own justification. See Acceptance. |
| `is not a decisions file for <integration-branch>` in a build's log | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so cm-kit 0.1.0 wrote it` | The `cm-decisions.json` in the repository was written by cm-kit 0.1.0, which left the workspace name out | Write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as the folder of another project, or on another network | Write the file in the project's own workspace folder and bring it to the branch |
| ``Executable `atc-lab` not found``, under each check of the commit | Git ran the clone's commit check from a terminal whose path lacks the check's environment. The kit's environment is another one | Go to the top of the clone and set the path, then commit again. See After A Restart under Developer Computers on [ATC](../../Configuration/ATC.md). |
| `no commit brought` in the unit test audit | The branch was pushed before the commit was made, and the pull request was completed. The server completed it and left the integration branch at the commit it had | The row stays in each later audit. Write the pull request's entry in `review-notes.md`, then commit the file and open a pull request again. See Unit Test Audit on [Change Control](Change-Control.md). |
| `File /<pipeline-file> not found in repository` when a build is queued | The pipeline's file is not on the branch the build runs on, so the pipeline setup is not complete | Complete the pull request that brings the pipeline's file, then queue the build again. See [Pipelines](../../Configuration/Pipelines.md). |
| `accepts commit <commit> under acceptance <acceptance-id>, which is proposed` in a build's log | The file was edited by hand | Record the approval, write the file again, and bring it to the branch |
| `gives report period <acceptance-id>, which is proposed` in a build's log | The same, for a report period | The same |
| `Closed release <tag>:` in a build's log | The closed release's commit left the branch, its tag moved, or its tag is not on the server | See the `Closed release` rows under Troubleshooting on [Releases](Releases.md). |
| A reviewer sees `VS800075` and cannot vote | The reviewer's account is outside the project's groups. A member of a group such as `<decision-group>` also needs the project's Contributors group | Add the account to the project's Contributors group. See Groups on [Server Project](../../Configuration/Server-Project.md). |
