# Governance

Governance records what people decide about the findings of a release audit and about flagged commits on the integration branch, and reports the approvals the record has. The configuration management lead runs it, with the chief engineer's decisions. Release Kinds on [Releases](Releases.md) covers the audit itself, and Rule on [Change Control](Change-Control.md) covers the gate a build runs.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Decisions

### Behavior

Some of the commands record a decision in the store, and the others show what the store has or write it to a file.

- The findings command lists a release's findings, each with its disposition, and the line after the list says whether the release may ship. Findings says what a finding is and how it ends.
- The assign command records a finding's owner and due date. See Due Date.
- The accept command records a named person's acceptance of a finding. See Accepted Finding.
- The control command records the control point from which the rule governs the integration branch. See Control Point under Rule on [Change Control](Change-Control.md). Run with no control point, it shows the branch's policy in effect, a line for each part. See Control Day on [Reports](../../Reference/Reports.md).
- The settle command records an acceptance of flagged commits on the integration branch, and a report period. See Commit Acceptance. See Report Period.
- The settled command lists the acceptances, with the disposition of each.
- The close command closes a release whose audit is decided. See Closed Release.
- The measures command counts how a release's commits arrived, how quickly flagged commits were settled, and whether the same departures recur. See Governance Measures on [Reports](../../Reference/Reports.md). With `--trend` it counts the flagged commits and findings across releases. The kit keeps when it first judged each commit flagged, and when it first read it passing after that.
- The decisions command writes the branch's decisions and each release's findings to a file, whose entries [Reports](../../Reference/Reports.md) gives under Decisions File. A build makes a store of its own, so the gate in a build reads those decisions from that file, committed at the top of the repository as `cm-decisions.json`. The gate fails closed. It stops on a file it refuses, and on an accepted commit whose acceptance the file does not give as approved or closed. It stops on a report period that is not approved, and on a closed release whose commit left the branch or whose tag moved.
- The approvals command lists the approvals the store has from the other modules, newest first. It shows who approved a change or a service change. It shows who approved a transfer or a document revision, who accepted a finding, and who approved each acceptance, by its identifier. It shows who confirmed a release's baseline.

#### Repositories Read

The control and settle commands write records for the default repository's integration branch, or for the repository `--repository` names. The close command writes for the repository its tag is in. With several repositories and no `--repository`, the settled command and the control command with no control point show each repository under its name. The measures and decisions commands read the default repository's branch, or the one `--repository` names. The findings, assign, and accept commands work out a release's commit findings from the release audit, which judges the release on the integration branch of the repository its tag is in. [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section how the kit judges another repository's commits and how the chief engineer accepts them, and lists the repositories each command reads.

### Baseline

A baseline is a set of approved items at a known point, and an audit checks a baseline against the record. The kit's baseline is a release. A release is marked by a tag, and the tag fixes the commits the release contains. What the baseline should contain is the approved changes, and the release audit compares the two.

The customer's baselines are outside the kit. They change only through the customer's change process, and neither a closed release nor an acceptance the kit records stands in for any part of it. A release audit prepares a release for the customer's audits.

#### Closed Release

A closed release is the team's internal baseline of its development line. The configuration management lead closes a release whose audit is decided, on the chief engineer's decision. See Baseline Audit on [Releases](Releases.md). The findings accepted at its audit become one acceptance.

A closed release is tied to the commit its tag marks. The commits that commit reaches read `closed` where their own status does not pass, so from then on the gate judges only the commits after it. Closing a release changes no release audit.

### Findings

A finding is a commit that a release audit flags, or a difference that the database design audit or design check of the release found. The kit works out the commit findings from the audit each time. It reads the design findings that the last design audit and design check of each database kept for the release. It stores the owner, the due date, and the acceptance of each finding.

The findings stop a release while one is open. `cm governance findings` says so on the line after its table and in its exit code. Where an approved acceptance has an open corrective action, the line `Corrective actions open:` and a table follow that line.

#### Due Date

A finding gets an owner and a due date, which the chief engineer names. A finding that is open after its due date reads `overdue`. The kit counts the days up to the audit's `As of` time, which is the time of the oldest among the latest loads the audit reads, so run the loads to bring that time up to today.

#### Resolved Finding

A finding ends when its cause is fixed. The audit stops flagging the commit, or the next design audit or design check does not find the difference. The next list then shows the finding as `resolved` where it has an owner or an acceptance on record. A fixed finding with neither is off the list, and the record then does not show it was a finding. So record the owner first. See Baseline Audit on [Releases](Releases.md).

#### Accepted Finding

A finding also ends when the chief engineer accepts it for the release, and the lead records the engineer's name and reason. An accepted finding does not stop that release. A flagged commit can instead be accepted on the branch, and the audit of that release and of each later one passes it. See Commit Acceptance.

### Commit Acceptance

An acceptance covers one flagged commit, or the flagged commits of a run. The configuration management lead proposes it, and the chief engineer's disposition approves, defers, disapproves, or closes it.

An acceptance has an identifier and a classification. It gives the justification and the cause. It names a corrective action, with the owner of the action and its due day.

While an approved or closed acceptance covers a commit, the commit reads `accepted`. It passes the branch check, the gate, and each release audit, so it is no finding of a later release. A withdrawal keeps the record. Each release's findings list names the acceptances whose corrective action is open, so each is reviewed once a release.

#### Report Period

A report period is an acceptance whose effectivity is a period ending on a day. Through that day, the gate reports a flagged commit and the build goes on. After it, the gate stops on the commit again. The deployment gate stops in any period. Report Period gives the steps.

### Checks

The kit runs a check at each point where an unapproved item could get through. The table lists them.

| Check | Command | Question it answers |
| --- | --- | --- |
| Branch check | `cm change list` | Did each commit on the integration branch come from an approved change? |
| Gate | `cm pipeline gate` | Do the commit this build is made from, and each commit of the branch beneath it, have an approved change behind them? |
| Peer review report | `cm status reviews` | Did a person other than the author approve each pull request? |
| Unit test audit | `cm pipeline audit` | Was each merged pull request reviewed by another person and linked to a change? Where you run ATC, did its latest ATC run pass? |
| Release audit | `cm release audit` | Did each commit the release adds come from an approved change? |
| Unimplemented requirements | `cm status unimplemented` | Where you run ATC, does each requirement of the release's build have code? |
| Test trace | `cm status test-trace` | Where you run ATC, does each requirement of the release's build have tests, and did the latest run of each pass? |
| Component list check | `cm excerpt check` | Does each change in the release have its component list? |
| Library check | `cm document verify` | Is each registered document file still the file that was registered? |
| Transfer check | `cm transfer receive` | Did each file arrive on the other network as it left? |
| Site comparison | `cm install compare` | Does each site system run what it should? |
| Release state | `cm release status` | Do the release's scans block it? |
| Media check | `cm release verify` | Is each file on a copy of the media the file that was recorded? |
| Bundle check | `cm document bundles` | Is each delivery bundle still the file that was built? |
| Delivery status | `cm document deliveries` | Is a deliverable overdue? |
| Deliverable evidence | `cm status evidence` | Is one deliverable submitted, registered, intact, and reviewed? |
| Service requests | `cm service requests` | Does each request name a known service, and did the board approve each service change? |
| Support report | `cm service support` | Has a shared service's support ended, or does it end within 90 days, or the count `--days` gives? |

A check exits 1 when it finds a difference, so a pipeline or a scheduled job can stop on it. A check reads the store, so have such a job run the loads first. A check run without a fresh load gives the answer it gave before, and its count of days stops at the loads it reads. The gate and the release audit each write an evidence file. See Evidence under Build Steps on [Change Control](Change-Control.md).

#### Trace Reports In An Audit

The release audit reads the commits and the approvals behind them, and none of ATC's traces. Where you run ATC, an audit of a release also asks whether each requirement has code and a passing test, and how each change traces from its change request to its tests. The trace reports of the release answer those questions.

| Question of the audit | Trace report |
| --- | --- |
| Which requirements have no code behind them? | `cm status unimplemented <tag>` |
| Which tests verify each requirement, and did each pass? | `cm status test-trace <tag>` |
| Which requirements and design elements did each change touch, and which pull requests delivered it? | `cm status requirements-trace <tag>` |
| What is the whole chain for each change, from the change request to the tests? | `cm status matrix <tag>` |
| Which paragraph of a specification does each requirement trace up to? | `cm status parents <tag>` |

`<tag>` is the release's tag. Produce the reports when the release's build stored its ATC run. Each writes its tables as CSV files under `output/reports`, with the tag in each file's name. [Trace Reports](Trace-Reports.md) gives the steps.

### Release Readiness

A release is ready on the word of several commands together. The kit shows `The release may ship` for the findings alone. A release is ready when each row of this table reads as the `Ready when` column says. A reading in the `A no` column means the release is not ready.

`cm release status` exits 0 on some readings that are a no, and the last column names them. So read its rows, and do not go by its exit code alone. `<iteration-path>` is the iteration path of the release's increment, and `<copy-folder>` is the folder or drive the copy of the media is on. `<database>` is the name of a database's `designs` section. The design findings are findings of the release too, so the `cm governance findings` row reads them once the design commands have run.

| Question | Command | Ready when | A no | Exit code on a no |
| --- | --- | --- | --- | --- |
| Did each commit come from an approved change, or is each finding settled? | `cm governance findings <tag>` | The line after the table reads `The release may ship` | The line after the table reads `The release may not ship`, while a finding is `open` or `overdue` | 1 |
| Does the release deliver what its increment planned? | `cm release audit <tag> --iteration '<iteration-path>'` | No line starts with `Plan:` | A `Plan:` line names a planned change the release does not deliver, or a change it delivers that was not planned | 1 |
| Do the scans block the release? | `cm release status <tag>` | The `Scans` row reads `clear` or `exception` | The row reads `blocked`, or `not loaded`. With `not loaded` the kit has no scan results to judge | 1 for `blocked`, and 0 for `not loaded` |
| Is the media recorded? | `cm release status <tag>` | The `Media` row reads `recorded` | The row reads `not recorded`. The kit then has no record to check a copy against | 0 |
| Is the copy that ships the recorded one? | `cm release verify <tag> <copy-folder>` | The `Result` line reads `intact` | The line reads `differs`, or the command stops with `No media is recorded for <tag>` | 1 for `differs`, and 2 for the stop |
| Does each change have its component list? | `cm excerpt check <tag>` | Each row reads `produced` under `Excerpt` | A row reads another value there | 1 |
| Is the baseline confirmed? | `cm release status <tag>` | The `Baseline` row reads `confirmed` | The row reads `not confirmed`, or `withdrawn` where the tag was moved after the confirmation | 1 |
| Did the release declare its problems? | `cm release status <tag>` | The `Problems` row reads `declared` | The row reads `not declared` | 0 |
| Is the promotion decided? | `cm release status <tag>` | The `Promotion` row reads `decided`, and its `Detail` cell gives a decision to promote | The row reads `not decided`. A decision against promotion reads `decided` too, so read the `Detail` cell | 0 |
| Did the release's build pass ATC's quality gates? | `cm release status <tag>`, where you run ATC | The `ATC` row reads `passed`, or `passed with issues` where you accept that | The row reads `failed`, or `not run` | 1 for `failed`, and 0 for `not run` |
| Is the delivered database the one its design describes? | `cm release design-check <tag> --database <database>`, for each database the settings file names | The first line reads that the design and delivered databases are the same, or `cm governance findings <tag>` lists each difference as `accepted` | A difference is not accepted, or the command stops with `No designed reading` or `No delivered reading` | 1 for a difference, and 2 for the stop |
| Did a reviewed change ask for each change of the database's design? | `cm release design-audit <tag> --database <database>`, for each database | The first line ends `0 not requested, 0 not shown`, or `cm governance findings <tag>` lists each of its findings as `accepted` | A finding is not accepted, or the command stops with `No delivered reading` | 1 for a finding, and 2 for the stop |
| Does each requirement of the release's build have a passing test? | `cm status test-trace <tag>`, where you run ATC | Each requirement reads `verified` | A requirement reads `failing` or `unverified`, or the report reads `No build of <tag> has been loaded` | 1 |

A build can read `passed` on the `ATC` row while a requirement reads `failing` or `unverified` in the test trace. See Run Result under ATC Runs on [Change Control](Change-Control.md). Where the pipeline runs the kit's gate after ATC's store step, the row also reads `passed` for a build the gate stopped, and the findings row and the release audit show the stop. [ATC](../../Configuration/ATC.md) puts the gate before the store step.

The kit records a promotion decision only for a confirmed baseline, and it confirms a baseline only while no finding is open. A finding can still open after the confirmation, such as a difference a later design check finds. The `Promotion` row can then read `decided` while the findings row reads `The release may not ship`. When that happens, the configuration management lead tells the chief engineer. See Scans And Promotion on [Releases](Releases.md).

### Commands

| Command | Result |
| --- | --- |
| `cm governance findings <tag>` | Lists a release's findings, and exits 1 when one is open or overdue |
| `cm governance assign <tag> <commit>` | Records a finding's owner and due date |
| `cm governance accept <tag> <commit>` | Records a person's acceptance of a finding |
| `cm governance control` | Records the day, the audited release, or the converted commit the rule governs the integration branch from, withdraws an audited release or a converted commit, or shows the branch's policy in effect |
| `cm governance settle <commit>` | Proposes an acceptance of a flagged commit or a run, or of a report period, and records its disposition, new due day, or withdrawal |
| `cm governance settled` | Lists the acceptances |
| `cm governance close <tag>` | Closes an audited release |
| `cm governance measures <tag>` | Shows a release's governance measures, or the trend |
| `cm governance decisions` | Writes the file a build reads the decisions from |
| `cm governance approvals` | Lists the approvals the record has |

The steps are under Baseline Audit on [Releases](Releases.md), Control Change, Acceptance, Report Period, Status Reports on [Reports](Reports.md) for the measures, and Decisions File, which gives each decision to the builds.

### Records

Governance owns the finding, acceptance, and commit acceptance records, the closed release record, and the commit flag record. It owns the control change record and the control commit record too. It reads Release's audit and its design findings, and for the approvals it reads Release's baseline confirmations and the records of Record, Transfer, and Document. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who accepts a finding.

## Control Change

Record the point from which the kit's rule governs the integration branch. The configuration management lead does this once for each integration branch, in its workspace folder, when the branch comes under control, on the chief engineer's decision. Where the chief engineer has not decided yet, ask and come back to this page. The loads and the checks run without it, and each commit reads by the rule until the control change is recorded. Rule on [Change Control](Change-Control.md) explains the rule.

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
- For a day, the day. It is the day the first pull request's commits reached the integration branch, which the `Date` column of the branch list shows for those commits. Where the chief engineer chooses a later day, the commits between read `before control` too, and the decision form says why.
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

Also read the decisions file the integration branch has. It is `cm-decisions.json` at the top of the repository, on the server's Files page with the integration branch selected, or in a clone with `git show origin/<integration-branch>:cm-decisions.json`. The builds judge by that file, and a build's log shows the same lines under `Decisions:`. Where the branch has no decisions file yet, the Files page lists none and `git show` shows `fatal: path 'cm-decisions.json' does not exist`. The builds then judge by no decision. A build refuses a file whose branch, workspace, or network is another, or whose entries are in another form. See Decisions File on [Reports](../../Reference/Reports.md). A control point in the file that the store lacks was recorded in another workspace folder, or written by hand. Confirm it with the chief engineer, or replace it by this page's steps.

### Control Day

`<day>` is the day, written as year, month, and day with hyphens. `<name>` is the name of the person who decided it, and `<reason>` is the reason in a few words. `<plan-reference>` is the part of the CM plan that names the milestone. Leave `--plan` out where the plan names none, and the policy reads `not stated`. Put quotation marks round each value that has a space in it. Run it with `--dry-run` first to check it, and the store stays as it was.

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

Each earlier commit reads as the table at the start of Control Change gives for the form you recorded.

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

The kit shows what it withdrew, then the control point the branch has after it. That is the control day where one is recorded, and no control point otherwise. Its last line names the command that writes the decisions file.

```text
The control commit <commit> of <integration-branch> is withdrawn by <name>: <reason>
<integration-branch> has no control point
Write the decisions file and bring it to the integration branch: cm governance decisions
```

Where the branch has a control day, the second line reads `<integration-branch> is controlled from`, then the day, and `again`. With `--repository`, the last line ends with `--repository` and the repository's name.

The record stays, with who withdrew it, when, and why. `cm governance control` reads `none`, or the day, on its line `Control:`, and names the withdrawn record on a line `Withdrawn control:`. The commits it reached read their own status again in the next list, and the release audit judges them by the rule. A control day is not withdrawn. Record another day in its place. See Control Day.

Give the withdrawal to the builds. See Decisions File. The decisions file written after it has no control commit, so a build judges the branch as it did before that control point. Until that file is on the integration branch, each build still passes the commits the withdrawn control point reached.

### Control Change For The Builds

Give the control change to the builds. See Decisions File. A build makes a store of its own, so the gate in a build has the control point only from the decisions file on the integration branch. Until the file is there, each build stops on each commit before the control change that the rule flags.

### Each Repository

Each repository's integration branch has a control change of its own. The commands on this page that record a control change work on the default repository's branch. For another repository, add `--repository <repository>` to each of them, and the control change applies to that branch alone. `cm governance control` with no day shows each repository's control change, each under a line with its name and its branch. Record one for each repository the team governs. Then bring each to its repository's builds. See Decisions File.

### Another Repository On The Branch

The kit stores the control change and the acceptances under the repository and its integration branch. Two repositories whose integration branches have the same name, such as `DevMaster` in two projects, each keep their own. When you change the settings file's default repository, the other repository's decisions stay with it. Record the new default repository's control point by this page's steps.

### Result

`cm governance control` names the control point and its plan reference on its line `Control:`. `before control` and `converted` count as passing. The branch check and the release audit pass those commits, and they are no findings of a release audit. In a build, the commits pass once the decisions file with the control change is on the integration branch.

A commit made after the control point is judged by the rule. Where a direct push came after the first pull request, leave the control day where it is, since a day that clears the push would clear each flagged pull request commit before it too. Accept the push instead. See Acceptance. The same goes for the commit that started the repository where its date is the first pull request's day. A control day recorded again replaces the day the store has, and the next list follows it. A control commit and a control release are kept apart from the day, and either takes the day's place while it stands. So a day recorded after one of them is kept and does not change how the branch reads, and the command says so. To take a control commit or a control release back, withdraw it. See Withdrawn Control Commit. A control commit recorded while another stands takes its place. The kit refuses a day after today.

## Acceptance

Settle a commit the rule flags on the integration branch: correct it where its trace can be restored, and where it cannot, record an acceptance of it that the chief engineer approves, and give that decision to the builds. The configuration management lead does this when a branch check or a build flags a commit. A commit pushed without a pull request is the usual case for an acceptance. A commit whose change the product owner will not approve is another. One acceptance can cover a run of flagged commits, such as the commits of the weeks after control while the team learns to link its pull requests. Until each flagged commit is settled, the branch check exits 1, the gate stops each build of the branch, and a release audit that covers the commit fails. Rule on [Change Control](Change-Control.md) explains the rule, and Report Period covers a period in which the gate reports and does not stop.

An acceptance is the team's own disposition on its development line. It stands in for no deviation or waiver against the customer's baselines.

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
| `unlinked` | The developer links the pull request to its Feature or parentless Bug. See Branch And Pull Request on [Development](Development.md). |
| `unapproved` | The product owner approves the change, where they will |
| `bypassed` | The product owner approves the change, and the team lead says why the policies were bypassed |

Load the work items and the code again, and list the branch. A corrected commit reads `authorized`. The commits still flagged are the ones to accept, such as a commit pushed without a pull request, which reads `unauthorized`.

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

The kit shows a row for each acceptance, with its classification, disposition, what it covers, and its corrective action's owner, due day, and state. An action open past its due day reads `overdue`. Each release's findings list names the approved acceptances whose action is open, under `Corrective actions open:`, so the chief engineer reviews each one at least once a release. Where the chief engineer sets a new due day, record it.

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

The `cm governance settle` command works on the default repository's integration branch. With several repositories and no `--repository`, `cm governance settled` lists each repository's acceptances under its name. For a commit on another repository's branch, add `--repository <repository>` to each `cm governance settle` and `cm governance settled` command, and find the commit with `cm change list --repository <repository>`. The repository's filled copy of this page has the option in place. Then bring the acceptance to that repository's builds. See Decisions File.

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

A commit an earlier version of the kit accepted on its own is listed under the acceptances, and is withdrawn by its id in place of the identifier. Give the withdrawal to the builds. See Decisions File.

### Result

List the branch again. Each commit the approved acceptance covers reads `accepted` in the `Status` column, and `accepted` counts as passing. The command exits 0 once each row passes. `cm change list --json` gives each row's own status beside it, and the acceptance that covers it.

Once the file is on the integration branch, the commits read `accepted` in the builds as well, and the gate passes when the commit being built and the commits beneath it pass. See Decisions File. The build's log names the acceptance on its line `Acceptances:`.

## Report Period

Let the gate report a flagged commit and not stop the build, for a period that ends by itself on a day you set. The configuration management lead records the period on the chief engineer's decision, for a team new to the rule while it learns to bring each commit in under an approved change. The release audit still judges each release, so a flagged commit is a finding before the release ships. A period is an acceptance whose effectivity is a period, with a cause and a corrective action like any other. See Acceptance.

A period meant to last is a change to the branch's policy through the program's CM plan, and the kit refuses an end day further ahead than the settings file allows.

This section needs the following.

- The longest period the team allows, in days, on the `code` section's `report_period_days` line. It is 90 days where the line is absent. [Settings File](../../Reference/Settings-File.md) gives the line.
- The chief engineer's decision in writing, in the form [Roles](../../Introduction/Roles.md) gives under Decision Form, with the period's end day and the acceptance's fields. Its corrective action is the team's plan to meet the rule by the end day.
- Each build that should report runs `cm pipeline gate` without `--stop`. The deployment gate runs with `--stop`, so a deployment stops on a flagged commit in any period. See [Pipelines](../../Configuration/Pipelines.md).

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

In a build of the integration branch with a flagged commit, the gate's log shows `Reported, not stopped:` with the acceptance and the end day, the build goes on, and the gate's evidence file names the mode `report`. From the day after the end day the gate stops the build on a flagged commit again, and shows that the period ended. The release audit and the release's findings list judge each release the same way with a period as without one.

## Decisions File

Write the governance decisions of the integration branch, and each release's finding records and baseline confirmation, to the file a build reads, and bring the file to the branch with a pull request the chief engineer's group approves. The configuration management lead does this after each decision recorded in the workspace.

| Decision | Recorded as |
| --- | --- |
| A control day, an audited release, or a converted commit, and the withdrawal of either of the last two | Control Change |
| An acceptance approved, closed, or withdrawn, and a new due day of its corrective action | Acceptance |
| A report period approved or withdrawn | Report Period |
| A release closed or its close withdrawn | Baseline Audit on [Releases](Releases.md) |

A build has a store of its own, so it reads those decisions only from `cm-decisions.json` at the top of the repository. Until the file is on the integration branch, each build judges the commits as if the decisions were not made.

This section needs the following.

- The repository's clone, `<clone-folder>`, which the `clone` line of its table under `code.repositories` names. Where there is none, clone the repository, and add the `clone` line to its table, such as `clone = "<clone-folder>"`. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md) where Git cannot sign in.
- The commit check's environment on the path of the terminal you commit from, where the developers installed ATC's commit check in the clone. Git runs `atc-lab` at each commit, also at yours, and the kit's own environment does not have it. Developer Computers on [ATC](../../Configuration/ATC.md) gives the command under After A Restart.
- The repository's pull request pipeline set up, with `settings.toml` and the pipeline's file on its integration branch. See [Pipelines](../../Configuration/Pipelines.md). A build of the integration branch reads both, and the server queues no build of the branch until the pipeline's file is on it.
- The chief engineer's decision recorded in the workspace, with the name of the person who decided.
- The kit's wheel on each build agent at the version that reads each entry the file has. A build with an earlier kit reads no acceptance's disposition, report period, or closed release, so it stops where the lead's kit would pass. Put the wheel in the agent's wheel folder first. See [Upgrades](../../Maintenance/Upgrades.md).

### Feature And Branch

Make the Feature and the branch for the kit's own files, with a title such as `Keep the kit's own files in <repository>`. See Feature And Branch on [Pipelines](../../Configuration/Pipelines.md). The product owner approves the Feature once, and each later decisions file uses it again, on a new branch named by its id. Make the branch from the integration branch as the server has it now, so the next steps compare your file with the file the builds read.

For a later decisions file, the branch of an earlier one may still be on the server and in your clone. Delete it on the server first, under Repos, then Branches, then the three dots beside it. A pull request completed with Delete source branch selected deletes it for you. Then fetch with `--prune`, so the clone forgets the deleted branch, and make your clone's branch of that name again from the integration branch. `<work-item>` is the Feature's id.

PowerShell:

```powershell
git fetch --prune origin
git switch -C <work-item> origin/<integration-branch>
```

Git Bash:

```bash
git fetch --prune origin
git switch -C <work-item> origin/<integration-branch>
```

Git shows `Switched to and reset branch` and the name, or `Switched to a new branch` the first time. Where it also shows `Your branch and 'origin/<work-item>' have diverged`, the clone still has the deleted branch. The push then makes the branch again on the server, so go on to the next step. Where Git cannot sign in to fetch, give it the token. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md).

### File

PowerShell:

```powershell
cm governance decisions --repository <repository>
```

Git Bash:

```bash
cm governance decisions --repository <repository>
```

The kit writes `output/decisions/<repository>/decisions.json` and shows its path, then a line that says a build reads the file as `cm-decisions.json` in its workspace folder. For a build, that folder is the top of the repository, which is where File In The Clone puts the file. The file has the branch's decisions, whose entries [Reports](../../Reference/Reports.md) gives under Decisions File.

### File In The Clone

Copy the file to the top of the clone, beside `settings.toml`, under the name `cm-decisions.json`. The copy replaces a `cm-decisions.json` already there, which the builds read until then and whose decisions your store may lack. Before you copy, compare your file with the clone's. Where the clone's file has a decision your file lacks, record that decision in your workspace from the file's entry, as the page that records it gives, and write the file again. 

PowerShell:

```powershell
Copy-Item output\decisions\<repository>\decisions.json <clone-folder>\cm-decisions.json
```

Git Bash:

```bash
cp output/decisions/<repository>/decisions.json <clone-folder>/cm-decisions.json
```

A repository's builds read the file as their own branch's. They refuse another repository's file with `is not a decisions file for <integration-branch>`, so copy each repository's file to its own clone.

### Commit And Push

`<work-item>` is the Feature's id, which is the branch's name.

PowerShell:

```powershell
git add cm-decisions.json
git commit -m "Bring the governance decisions to the builds"
git log -1
git push -u origin <work-item>
```

Git Bash:

```bash
git add cm-decisions.json
git commit -m "Bring the governance decisions to the builds"
git log -1
git push -u origin <work-item>
```

`git log -1` shows your commit. Where the clone's commit check showed `Failed` or ``Executable `atc-lab` not found``, Git made no commit, and the Troubleshooting table gives the fix. A branch pushed with no commit of its own can still be made a pull request and completed, and that pull request then reads `no commit brought` in each later unit test audit.

Where Git cannot sign in to push, give it the token. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md).

Where the server refuses the push with `TF402455`, a blocking policy covers every branch of the repository, and the Troubleshooting table on [Development](Development.md) gives the cause. Push the file on a branch of another name, and link the pull request to the Feature yourself. See Branch And Pull Request on [Development](Development.md).

### Pull Request

Open the pull request from the branch into the integration branch. See Branch And Pull Request on [Development](Development.md). The server adds the reviewers its policies require. The team lead and a project lead vote on it from accounts other than yours, like any other. Have them vote once the Reviewers list shows the required groups. The server can set a vote given before that back to no vote. Where the branch has the required reviewer for the decisions file, the server lists `<decision-group>` as a required reviewer too, and a member of that group votes. That vote is the server's record of the decision.

Once the votes and the build pass, complete the pull request yourself with a squash merge, as the team completes each pull request it opens. In the box that opens, clear Complete associated work items after merging, so the Feature stays approved for the next decisions file. The box keeps the choice made last.

### Each Repository

A decision is for one repository's integration branch. Do the steps in that repository's clone, with its values. `<repository>`, `<clone-folder>`, and `<integration-branch>` are that repository's. Follow the page in the repository's own filled copy, which has its values in place. See [Filled Manuals](../../Installation/Filled-Manuals.md). Where a decision is for several repositories, such as a control day the team sets for each, do the steps once for each.

### Result

Have the build engineer queue the pipeline on the integration branch after the pull request with the file is completed. See Stopped Builds on [Change Control](Change-Control.md). The gate step's log shows `Decisions:` with the file's name, then the branch's policy in effect, one line each: `Control`, `Report period`, `Closed release`, and `Acceptances`. They read as `cm governance control` reads them in your workspace. The gate judges the commit being built and the commits beneath it by those decisions.

Where the log shows the decisions on the line `Decisions:` alone, ending with a count of accepted commits, the agent's kit is older than the file: it reads no acceptance's disposition, report period, or closed release. Put the kit's wheel on the agent, and queue the build again. The list at the start of Decisions File says how.

The file replaces the decisions in the store of the folder the gate runs in, so a build with the file has the same control point, acceptances, report period, and closed releases as the lead's store.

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

`cm change list --repository Data-Viewer` still read `98bf9d84` as `unapproved` until the next code load. After it, the list read `98bf9d84` and each commit before it `converted`. `cm governance decisions --repository Data-Viewer` wrote the file. The new file differed from the branch's `cm-decisions.json` in its `controlled_from_commit` entry alone, so the branch's file had no decision the store lacked.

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
| `No record store: <workspace-folder>/record.db; run cm record create` | The workspace folder has no store yet | Make the store and run the loads. See [First Run](../../Introduction/First-Run.md). |
| `Give --by and --reason with the day`, or with the commit or the tag | The command lacks the name or the reason | Add both |
| `date <day> is not year-month-day` | The day is written another way | Write it as `2026-10-07` |
| `Settings file lists no repository; add a table for each under code.repositories` | The settings file lists no repository | Add a table for each repository. See Code Repositories Section on [Settings File](../../Reference/Settings-File.md). |
| `is after today` | The day is in the future | Give a day on or before today |
| `Give the day before --by and --reason` | The command has a name or a reason and no day, commit, or tag | Put the day after `control` |
| `Give --audit, where the record of the earlier audit is kept` | The tag form lacks the audit reference | Add `--audit` |
| `<integration-branch> has no control commit or control release to withdraw` | The branch has a control day alone, or no control point, or its control commit is withdrawn already | Read the branch's control point with `cm governance control`. For a day, record another day in its place |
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
| `<acceptance-id> is <disposition>; it cannot be approved` | The acceptance is approved, disapproved, or closed already | Leave an approved acceptance as it is. Propose a new one for a disapproved or closed one |
| `Give <acceptance-id> one of --approve` and the others | The identifier was given with no disposition | Add the disposition the chief engineer gave |
| `has no acceptance to withdraw` | The commit has no acceptance of an earlier kit | Withdraw the acceptance by its identifier |
| `Environment variable <token-variable> is not set` | Proposing a run reads the server | Set the token. See [Tokens](../../Installation/Tokens.md). |
| `No work items in the store; run cm record load work-items` | The list needs the loads | Run the loads |
| `unrecognized arguments`, then part of a value | A value with a space in it has no quotation marks round it | Put quotation marks round the value |
| `End day <report-end-day> is more than <count> days after <day>` | The end day is further ahead than `report_period_days` allows | Choose an earlier end day. A longer period is a change to the branch's policy |
| `End day <report-end-day> is before <day>` | The end day passed | Choose today or a later day |
| `Give --until, the last day of the report period, with --report` | The command lacks the end day | Add `--until` |
| `--report takes no commit` | The command names a commit or a run as well | Remove the commit, `--from`, and `--through` |
| `Report period <acceptance-id> ended <report-end-day>; the gate stops` | The period ended | Settle the flagged commits, or propose a new period with its own justification. See Acceptance. |
| `is not a decisions file for <integration-branch>` in a build's log | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so an earlier version of the kit wrote it` | The `cm-decisions.json` in the repository was written by an earlier version of the kit | Write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as the folder of another project, or on another network | Write the file in the project's own workspace folder and bring it to the branch |
| ``Executable `atc-lab` not found``, under each check of the commit | Git ran the clone's commit check from a terminal whose path lacks the check's environment. The kit's environment is another one | Go to the top of the clone and set the path, then commit again. See After A Restart under Developer Computers on [ATC](../../Configuration/ATC.md). |
| `no commit brought` in the unit test audit | The branch was pushed before the commit was made, and the pull request was completed. The server completed it with no merge commit and left the integration branch as it was | The row stays in each later audit. Write the pull request's entry in `review-notes.md`, then commit the file and open a pull request again. See Unit Test Audit on [Change Control](Change-Control.md). |
| `File /<pipeline-file> not found in repository` when a build is queued | The pipeline's file is not on the branch the build runs on, so the pipeline setup is not complete | Complete the pull request that brings the pipeline's file, then queue the build again. See [Pipelines](../../Configuration/Pipelines.md). |
| `accepts commit <commit> under acceptance <acceptance-id>, which is proposed` in a build's log | The file was edited by hand | Record the approval, write the file again, and bring it to the branch |
| `gives report period <acceptance-id>, which is proposed` in a build's log | The same, for a report period | The same |
| `Closed release <tag>:` in a build's log | The closed release's commit left the branch, its tag moved, or its tag is not on the server | See the `Closed release` rows under Troubleshooting on [Releases](Releases.md). |
| A reviewer sees `VS800075` and cannot vote | The reviewer's account has no access to the project. A member of a group such as `<decision-group>` also needs the project's Contributors group | Add the account to the project's Contributors group. See Groups on [Server Project](../../Configuration/Server-Project.md). |
