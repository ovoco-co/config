# Governance

Governance records what people decide about the findings of a release audit and about flagged commits on the integration branch, and reports the approvals the record has. The configuration management lead runs it, with the chief engineer's decisions. [Release](Release.md) covers the audit itself, and [Pipeline](Pipeline.md) covers the gate a build runs.

## Behavior

Some of the commands record a decision in the store, and the others print what the store has or write it to a file.

### Findings Command

The findings command lists a release's findings, each with its disposition, and its last line says whether the release may ship. Findings says what a finding is and how it ends.

### Assign Command

The assign command records a finding's owner and due date, as Due Date gives.

### Accept Command

The accept command records a named person's acceptance of a finding, as Accepted Finding gives.

### Control Command

The control command records the control point from which the rule governs the integration branch, as [Change](Change.md) gives under Control Point. Run with no control point, it prints the branch's policy in effect, a line for each part, as [Reports](../Reference/Reports.md) gives under Control Day.

### Settle Command

The settle command records an acceptance of flagged commits on the integration branch, as Commit Acceptance gives, and a report period, as Report Period gives.

### Settled Command

The settled command lists the acceptances, with the disposition of each.

### Close Command

The close command closes a release whose audit is decided, as Closed Release gives.

### Measures Command

The measures command counts how a release's commits arrived, how quickly flagged commits were settled, and whether the same departures recur, as [Reports](../Reference/Reports.md) gives under Governance Measures. With `--trend` it counts the flagged commits and findings across releases. The kit keeps when it first judged each commit flagged, and when it first read it passing after that.

### Decisions Command

The decisions command writes the branch's decisions and each release's findings to a file, whose entries [Reports](../Reference/Reports.md) gives under Decisions File. A build makes a store of its own, so the gate in a build reads those decisions from that file, committed at the top of the repository as `cm-decisions.json`. The gate fails closed. It stops on a file it refuses, and on an accepted commit whose acceptance the file does not give as approved. It stops on a report period that is not approved, and on a closed release whose commit left the branch or whose tag moved.

### Approvals Command

The approvals command lists the approvals the store has from the other modules, newest first. It shows who approved a change or a service change. It shows who approved a transfer or a document revision, who accepted a finding, and who approved each acceptance, by its identifier.

### Repositories Read

The control, settle, and close commands write records for the `code` section's integration branch alone, and the settled, measures, and decisions commands read that branch alone. The findings, assign, and accept commands work out a release's commit findings from the release audit, which judges the release on the integration branch of the repository its tag is in. [Settings File](../Reference/Settings-File.md) says under Code Repositories Section how the kit judges a further repository's commits and how the chief engineer accepts them, and lists the repositories each command reads.

## Baseline

A baseline is a set of approved items at a known point, and an audit checks a baseline against the record. The kit's baseline is a release. A release is marked by a tag, and the tag fixes the commits the release contains. What the baseline should contain is the approved changes, and the release audit compares the two.

The customer's baselines are outside the kit. They change only through the customer's change process, and neither a closed release nor an acceptance the kit records stands in for any part of it. A release audit prepares a release for the customer's audits.

### Closed Release

A closed release is the team's internal baseline of its development line. The configuration management lead closes a release whose audit is decided, on the chief engineer's decision, as [Close An Audited Release](../Tasks/Close-An-Audited-Release.md) gives. The findings accepted at its audit become one acceptance.

A closed release is tied to the commit its tag marks. The commits that commit reaches read `closed` where their own status does not pass, so from then on the gate judges only the commits after it. Closing a release changes no release audit.

## Findings

A finding is a commit that a release audit flags, or a difference that the database design audit or design check of the release found. The kit works out the commit findings from the audit each time. It reads the design findings that the last design audit and design check of each database kept for the release. It stores the owner, the due date, and the acceptance of each finding.

The findings stop a release while one is open. `cm governance findings` says so on its last line and in its exit code.

### Due Date

A finding gets an owner and a due date, which the chief engineer names. A finding that is open after its due date reads `overdue`. The kit counts the days up to the audit's `As of` time, which is the time of the oldest among the latest loads the audit reads, so run the loads to bring that time up to today.

### Resolved Finding

A finding ends when its cause is fixed. The audit stops flagging the commit, or the next design audit or design check does not find the difference. The next list then shows the finding as `resolved` where it has an owner or an acceptance on record. A fixed finding with neither is off the list, and the record then does not show it was a finding. So record the owner first, as [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md) gives.

### Accepted Finding

A finding also ends when the chief engineer accepts it for the release, and the lead records the engineer's name and reason. An accepted finding does not stop that release. A flagged commit can instead be accepted on the branch, as Commit Acceptance gives, and the audit of that release and of each later one passes it.

## Commit Acceptance

An acceptance covers one flagged commit, or the flagged commits of a run. The configuration management lead proposes it, and the chief engineer's disposition approves, defers, disapproves, or closes it.

An acceptance has an identifier and a classification. It gives the justification and the cause. It names a corrective action, with the owner of the action and its due day.

While an approved or closed acceptance covers a commit, the commit reads `accepted`. It passes the branch check, the gate, and each release audit, so it is no finding of a later release. A withdrawal keeps the record. Each release's findings list names the acceptances whose corrective action is open, so each is reviewed once a release.

### Report Period

A report period is an acceptance whose effectivity is a period ending on a day. Through that day, the gate reports a flagged commit and the build goes on. After it, the gate stops on the commit again. The deployment gate stops in any period. [Report For A Set Period](../Tasks/Report-For-A-Set-Period.md) gives the steps.

## Checks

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
| Support report | `cm service support` | Has a shared service's support ended, or does it end within the warning the settings file gives? |

A check exits 1 when it finds a difference, so a pipeline or a scheduled job can stop on it. A check reads the store, so have such a job run the loads first. A check run without a fresh load gives the answer it gave before, and its count of days stops at the loads it reads. The gate and the release audit each write an evidence file, as [Pipeline](Pipeline.md) gives under Evidence.

### Trace Reports In An Audit

The release audit reads the commits and the approvals behind them, and none of ATC's traces. Where you run ATC, an audit of a release also asks whether each requirement has code and a passing test, and how each change traces from its change request to its tests. The trace reports of the release answer those questions.

| Question of the audit | Trace report |
| --- | --- |
| Which requirements have no code behind them? | `cm status unimplemented <tag>` |
| Which tests verify each requirement, and did each pass? | `cm status test-trace <tag>` |
| Which requirements and design elements did each change touch, and which pull requests delivered it? | `cm status requirements-trace <tag>` |
| What is the whole chain for each change, from the change request to the tests? | `cm status matrix <tag>` |
| Which paragraph of a specification does each requirement trace up to? | `cm status parents <tag>` |

`<tag>` is the release's tag. Produce the reports when the release's build has stored its ATC run. Each writes its tables as CSV files under `output/reports`, with the tag in each file's name. [Produce The Trace Reports Of A Release](../Tasks/Produce-The-Trace-Reports-Of-A-Release.md) gives the steps.

## Release Readiness

A release is ready on the word of several commands together. The kit prints `The release may ship` for the findings alone. A release is ready when each row of this table reads as the `Ready when` column says. A reading in the `A no` column means the release is not ready.

`cm release status` exits 0 on some readings that are a no, and the last column names them. So read its rows, and do not go by its exit code alone. `<iteration-path>` is the iteration path of the release's increment, and `<copy-folder>` is the folder or drive the copy of the media is on. `<database>` is the name of a database's `designs` section. The design findings are findings of the release too, so the `cm governance findings` row reads them once the design commands have run.

| Question | Command | Ready when | A no | Exit code on a no |
| --- | --- | --- | --- | --- |
| Did each commit come from an approved change, or is each finding settled? | `cm governance findings <tag>` | The last line reads `The release may ship` | The last line reads `The release may not ship`, while a finding is `open` or `overdue` | 1 |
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

A build can read `passed` on the `ATC` row while a requirement reads `failing` or `unverified` in the test trace, as [ATC](ATC.md) explains under Run Result. Where the pipeline runs the kit's gate after ATC's store step, the row also reads `passed` for a build the gate stopped, and the findings row and the release audit show the stop. [Run ATC In The Pull Request Build](../Tasks/Run-ATC-In-The-Pull-Request-Build.md) puts the gate before the store step.

The kit records a promotion decision while a finding is open. So the `Promotion` row can read `decided` while the findings row reads `The release may not ship`. When that happens, the configuration management lead tells the chief engineer, as [Record Scan Results And The Promotion Decision](../Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) gives.

## Commands

| Command | Result |
| --- | --- |
| `cm governance findings <tag>` | Lists a release's findings, and exits 1 when one is open or overdue |
| `cm governance assign <tag> <commit>` | Records a finding's owner and due date |
| `cm governance accept <tag> <commit>` | Records a person's acceptance of a finding |
| `cm governance control` | Records the day, the audited release, or the converted commit the rule governs the integration branch from, or prints the branch's policy in effect |
| `cm governance settle <commit>` | Proposes an acceptance of a flagged commit or a run, or of a report period, and records its disposition, new due day, or withdrawal |
| `cm governance settled` | Lists the acceptances |
| `cm governance close <tag>` | Closes an audited release |
| `cm governance measures <tag>` | Prints a release's governance measures, or the trend |
| `cm governance decisions` | Writes the file a build reads the decisions from |
| `cm governance approvals` | Lists the approvals the record has |

The steps are on [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md), [Record The Control Change](../Tasks/Record-The-Control-Change.md), [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md), [Report For A Set Period](../Tasks/Report-For-A-Set-Period.md), [Close An Audited Release](../Tasks/Close-An-Audited-Release.md), [Produce A Status Report](../Tasks/Produce-A-Status-Report.md) for the measures, and [Bring The Decisions To The Builds](../Tasks/Bring-The-Decisions-To-The-Builds.md), which gives each decision to the builds.

## Records

Governance owns the finding, acceptance, and commit acceptance records, the closed release record, and the commit flag record. It owns the control change record and the control commit record too. It reads Release's audit and its design findings, and for the approvals it reads the records of Record, Transfer, and Document. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who accepts a finding.
