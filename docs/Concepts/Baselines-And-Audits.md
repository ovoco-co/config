# Baselines And Audits

A baseline is a set of approved items at a known point, and an audit checks a baseline against the record. This page says what the kit treats as a baseline, which checks it runs, and what happens to what a check finds. It assumes you have read [Changes](Changes.md).

## Baseline

The kit's baseline is a release. A release is marked by a tag, and the tag fixes the commits the release contains. [Releases](Releases.md) explains how the kit reads a tag.

What the baseline should contain is the approved changes. The release audit compares the two.

A closed release is the team's internal baseline of its development line: a release whose audit is decided, which the configuration management lead closes on the chief engineer's decision, as [Close An Audited Release](../Tasks/Close-An-Audited-Release.md) gives. It is tied to the commit its tag marks, and from then on the gate judges only the commits after it. The customer's baselines are outside the kit. They change only through the customer's change process, and neither a closed release nor an acceptance the kit records stands in for any part of it. A release audit prepares a release for the customer's audits, and closing it changes no release audit.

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
| Support report | `cm service support` | Has a shared service's support ended, or does it end soon? |

A check exits 1 when it finds a difference, so a pipeline or a scheduled job can stop on it. Have such a job run the loads first. A check reads the store, and a count of days is taken up to the day of the last load, so a check run without a fresh load gives the answer it gave before.

## Trace Reports In An Audit

The release audit reads the commits and the approvals behind them. It reads none of ATC's traces. Where you run ATC, an audit of a release also asks whether each requirement has code and a passing test, and how each change traces from its change request to its tests. The trace reports of the release answer those questions.

| Question of the audit | Trace report |
| --- | --- |
| Which requirements have no code behind them? | `cm status unimplemented <tag>` |
| Which tests verify each requirement, and did each pass? | `cm status test-trace <tag>` |
| Which requirements and design elements did each change touch, and which pull requests delivered it? | `cm status requirements-trace <tag>` |
| What is the whole chain for each change, from the change request to the tests? | `cm status matrix <tag>` |
| Which paragraph of a specification does each requirement trace up to? | `cm status parents <tag>` |

`<tag>` is the release's tag. Produce them when the release's build has stored its ATC run. Each writes its tables as CSV files under `output/reports`, with the tag in each file's name. [Produce The Trace Reports Of A Release](../Tasks/Produce-The-Trace-Reports-Of-A-Release.md) gives the steps.

## Findings

A commit that the release audit flags is a finding. So is a difference that the database design audit or the design comparison of the release found. A finding gets an owner and a due date. It ends in one of three ways. Its cause is fixed, and the audit stops flagging the commit, or the next design audit or comparison does not find the difference. Or the chief engineer accepts the finding for that release, and the kit records the engineer's name and reason. Or, for a commit, the chief engineer accepts the commit on the branch, and the audit of that release and of each later one passes it.

The findings stop a release while one is open. `cm governance findings` states that on its last line and in its exit code.

## Release Readiness

A release is ready on the word of several commands together. The kit prints `The release may ship` for the findings alone. A release is ready when each row of this table reads as the `Ready when` column says. A reading in the `A no` column means the release is not ready.

`cm release status` exits 0 on some readings that are a no, and the last column names them. So read its rows, and do not go by its exit code alone. `<tag>` is the release's tag, `<iteration-path>` is the iteration path of the release's increment, and `<copy-folder>` is the folder or drive the copy of the media is on. `<database>` is the name of a database's `designs` section. The design findings are findings of the release too, so the first row reads them once the design commands have run.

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

The kit records a promotion decision while a finding is open. So the `Promotion` row can read `decided` while the findings row reads `The release may not ship`. When that happens, the configuration management lead tells the chief engineer, as the step that records the decision on [Record Scan Results And The Promotion Decision](../Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) gives.

## Evidence

The gate and the release audit each write an evidence file with what they judged and the result, and `cm status evidence` writes one for a deliverable. [Build Evidence](Build-Evidence.md) describes the files. A release audit also leaves a record in the store. A gate run in a build leaves its evidence file with the build, as [Build Evidence](Build-Evidence.md) explains.
