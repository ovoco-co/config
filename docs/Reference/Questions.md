# Questions

The questions people ask are under the role that usually asks each one. A row gives the command that answers the question, the page that walks through it, and the place in the output where the answer is. The configuration management lead or an analyst runs the commands. A person who works outside the kit's commands, such as the product owner or a developer, asks the lead for the answer. [Commands](Commands.md) gives the options of a command, and [Reports](Reports.md) explains the columns it shows.

## Fresh Answers

A command on this page reads the store, so its answer is as old as the last load. `cm status metrics`, `cm status commitment`, `cm status problems`, `cm status pareto`, `cm status screening`, and `cm status predictability` read the warehouse, so their answer is as old as the last facts load, which the first line of each gives. Run the loads first. See Work Item Load on [Records](../User-Guide/cm-kit/Records.md) and Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md). Record Store on [Concepts](../User-Guide/cm-kit/Concepts.md) lists the loads and the collect in one sequence under Record Update. A report's first line starts with `As of` and gives the time of the oldest of the loads it reads, which [Glossary](Glossary.md) defines under As of.

Many answers are in the exit code, which is the number a command hands back when it ends. [Exit Codes](Exit-Codes.md) shows how to show it in each shell. In the tables, exit 1 means a row needs a person to act, and exit 0 means each row is in order.

## Values In The Commands

Type your own value in place of a name in angle brackets.

| Placeholder | Value |
| --- | --- |
| `<tag>` | The name of a release's tag |
| `<base-tag>` | The name of the tag of a release before `<tag>` |
| `<change-id>` | The work item id of a change, which is a Feature or a Bug whose Parent field is blank |
| `<work-item>` | The id of a work item of any type |
| `<id>` | A pull request's id |
| `<sha>` | The id of a commit, or its first eight characters |
| `<state>` | The name of a work item state, such as `New` |
| `<work-item-type>` | The name of a work item type on the server, such as `Feature` |
| `<site>` | The name of a site |
| `<copy-folder>` | The folder or drive a copy of the media is on |
| `<deliverable>` | A deliverable's identifier, as the submissions sheet spells it |
| `<reference>` | A transfer's or a receipt's reference, as the transfer list or the receipt list shows it |
| `<service>` | The name of a shared service |
| `<days>` | A count of days |

## Configuration Management Lead

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Does a release have all its Software Version Description needs? | `cm release svd <tag>` | Software Version Description on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md) | Each value with the record it came from, and `Wrote` with the document's path. Where an input is absent, a line names it and the record, file, or command that gives it, and the command stops before it writes the document |
| Which problems did a release ship with, and where do they stand now? | `cm release problems <tag>` | Known Problems on [Releases](../User-Guide/cm-kit/Releases.md) | One row for each problem open on the release's day, with its state then. A `State now` column gives each one's state at its last revision, for a release that declared them |
| Do the sites run the release the plan expects? | `cm status release-quality --period <from>:<to>` | Release Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Sites at the expected release` rows for each site. A line `Not at the expected release:` names each site system with the release it runs |
| Were the deliverables submitted on time, and did the customer accept them? | `cm status delivery --period <from>:<to>` | Release Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `On-time delivery` and `Acceptance` rows for each contract. Lines `Late:`, `Overdue:`, and `Not accepted:` name the deliverables, and the command exits 1 |
| How many lines of code did a release change, in each language? | `cm status lines --release <tag>` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | A row for each language of the product's source, with the files and the lines added and removed, then the total. The counts are Git's changed lines, each line counted once whatever its language |
| Which Features have a blank design document field? | `cm status design-documents` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | One row for each Feature, not withdrawn, whose design document field is unfilled on the server. The command exits 1 when it lists one |
| Does the server enforce the branch policies the settings file states? | `cm pipeline policies` | Policy Check on [Server Project](../Configuration/Server-Project.md) | One row for each stated policy of each repository, `present`, `absent`, or `different` with the setting that differs, then a `not stated` row for each other policy on the branch. The command exits 1 when a row reads `absent` or `different` |
| Did the commits on the integration branch come from approved changes? | `cm change list` | Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `Status` column, which is the last one. The command exits 0 when the rows read `authorized`, `before control`, or `accepted`, and 1 when a row reads another status |
| From which day does the rule govern the branch? | `cm governance control` | Control Change on [Governance](../User-Guide/cm-kit/Governance.md) | The line `Control:`, which names the control point. It reads `none` until a control point is recorded, and again once the recorded one is withdrawn |
| Which flagged commits are accepted, and is each corrective action done? | `cm governance settled` | Acceptance on [Governance](../User-Guide/cm-kit/Governance.md) | One row for each acceptance, with its disposition, what it covers, and its action's owner, due day, and state. A branch whose acceptances count zero shows the one line `No acceptance on` and the branch's name |
| Which decisions do the builds read? | `cm governance control`, then `cm governance decisions` | Decisions File on [Governance](../User-Guide/cm-kit/Governance.md) | The first shows the branch's policy in effect. The second writes the decisions file and shows its path after `Decisions file:`. A build has the answer once that file is in the repository as `cm-decisions.json` |
| How well does the team follow the rule? | `cm governance measures <tag>`, and `--trend` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | One row for each measure, by the question it answers. The trend gives each release's flagged commits and findings, with their mean and standard deviation |
| Who approved what, and when? | `cm governance approvals` | Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md) | One row for an approval, newest first. The `Kind` column says what was approved, and `Approved by` says who did |
| Does each change request have its Feature and its requirement file? | `cm intake list` | Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) | The `Feature` column is blank until the Feature is made. The `Requirement file` column reads `found` or `missing`. The list has that column where the settings file's `atc.requirements` line names the folder |
| Is the evidence ATC stored still as it was stored? | `cm pipeline runs --verify` | ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `Evidence` column, which reads `intact`, `altered`, or `missing`. The command exits 1 when a row is not `intact` |
| Does each site system run the release it should? | `cm install compare` | Site Comparison on [Sites](../User-Guide/cm-kit/Sites.md) | A row is a site system that differs, and the `Difference` column says how. The command exits 1 when it lists a site system |
| Which installs did one site report? | `cm install list --site <site>` | Site Comparison on [Sites](../User-Guide/cm-kit/Sites.md) | One row for an install, newest first, with the `Release` and `Updates` columns |
| Is this copy of the media the one that was recorded? | `cm release verify <tag> <copy-folder>` | Media on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md) | The last line, which reads `Result: intact` or `Result: differs`. The command exits 0 for `intact` and 1 for `differs` |
| Is each delivery bundle still the file that was built? | `cm document bundles` | Delivery Bundle on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md) | The `Result` column, which reads `intact`, `altered`, or `missing`. The command exits 1 when a row is not `intact` |
| Which components did one change touch? | `cm excerpt components <change-id>` | Excerpt on [Model Excerpts](../User-Guide/cm-kit/Model-Excerpts.md) | One row for a component, with the count of files under `Files`. The `Unmapped files:` line reads `none` when the map covers the change's files, and the command exits 1 when it names a file. The command also records that the list was produced |
| Does each change in a release have its component list? | `cm excerpt check <tag>` | Excerpt on [Model Excerpts](../User-Guide/cm-kit/Model-Excerpts.md) | The `Excerpt` column, which reads `produced`, `unmapped files`, or `not produced`. The command exits 0 when the rows read `produced` |
| Which fields does a work item type have on the server? | `cm record fields <work-item-type>` | Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) | The `Reference name` column has the name the settings file takes. This command reads the server, so it needs the token |
| How many records of each type does the store have? | `cm record status` | Work Item Load on [Records](../User-Guide/cm-kit/Records.md) | The `Rows` column |
| Who last changed each file of a release, under which change, and who approved it? | `cm status file-status --release <tag>` | File Status Report on [Reports](../User-Guide/cm-kit/Reports.md) | One row for a file, with its change, pull request, author, day, approvers, and the unit test audit's finding. The command exits 1 on a finding |
| Which files did one change alter? | `cm change show <change-id>` | [Reports](Reports.md), under Change Detail | The lines under `Files:`, one for a file, with the kind of its last change and the commit that made it. A `Files not read for commit` line names a commit to run `cm record load files` for |
| Which record is this file? | `cm record find <file-or-sha256>` | [Reports](Reports.md), under Record Lookup | One line for each record whose stored checksum is the file's: a document revision and its submission, a transfer item, a receipt item, a release media file, a delivery bundle, or a file of an ATC run. The command exits 1 when the file's checksum matches zero stored records |

## Product Owner

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Which changes are in the approved state? | `cm status approved` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | One row for a change, oldest approval first. `Approved by` is the person who approved it, and `Days` counts the days since |
| Which changes are planned for an increment? | `cm status planned --iteration '<iteration-path>'` | Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) | One row for each Feature, and each Bug whose Parent field is blank, in the increment or below it, with its state, in each area. The command exits 1 when the increment plans zero changes |
| Which changes of an increment are in the approved state? | `cm status approved --iteration '<iteration-path>'` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | One row for an approved change in the increment or below it, oldest approval first |
| Which state is each change in, and for how long? | `cm status changes` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | The `State` and `Days` columns. A blank `Approved by` column means the change waits for an approval that stands |
| Which changes wait on approval? | `cm status changes --state <state>` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | Give the state a change starts in. A row is a change in that state |
| Which change requests wait on approval, and does each have its requirement file? | `cm intake list` | Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) | One row for a change request, with the Feature's id under `Feature` and its state under `State`. `Approved by` is blank for a Feature that waits for an approval that stands. The `Requirement file` column reads `found` or `missing`. The list has that column where the settings file's `atc.requirements` line names the folder. The file is where the request's text is, since the Feature's description is unfilled |
| Which problems the team found are open? | `cm status changes --type Bug` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | One row for a Bug whose Parent field is blank, with its `State` and the `Days` it has been in that state. A Bug under a Feature is not listed |
| How many problems are open, and how long have they stood? | `cm status problems` | Problem Reports on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Open` and `Median open age, days` rows, and a row for each problem with its `Age days` |
| Which release fixed a problem? | `cm status problems` | Problem Reports on [Metrics](../User-Guide/cm-kit/Metrics.md) | The problem's `Fixed in` column |
| Which open problems are non-conformances, and which need a corrective action? | `cm status screening --since <day>` | Problem Reports on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Non-conformance` and `Corrective action` columns, each with its reason |
| Which causes produce most of the problems? | `cm status pareto --release <release>` | Problem Reports on [Metrics](../User-Guide/cm-kit/Metrics.md) | The rows, largest first, with each Cause's share and the running share |
| Did each team deliver the business value it committed to? | `cm status predictability --pi <increment>` | Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Predictability` column of the team's row, and of the program's last row |
| Did the program increment deliver what its planning committed to? | `cm status commitment --pi <increment>` | Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Share of planned points done` row, and a row for each committed Feature with its points planned, now, and done |
| Which Features did the increment take on after planning, or move out? | `cm status commitment --pi <increment>` | Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Taken on after planning` line, and the committed rows whose `Moved` column reads `moved` |
| What share of the finished work is features, defects, and other work? | `cm status metrics --iteration '<iteration-path>'` | Work Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Work by type` rows, with the count and the share of each type |
| How much of the finished work is defects, and how severe? | `cm status metrics --iteration '<iteration-path>'` | Work Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Defect rate` row, then a row for each severity. A line names each finished defect whose severity is unfilled on the server |
| Which work was merged for one change? | `cm change show <change-id>` | Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The first line has the change's state. A line that starts with `Pull request` is a pull request tied to the change, with its status, such as `completed` or `abandoned`. The `commit` lines under it are its commits. The lines under `Files:` are the files the change's commits altered |

## Chief Engineer

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Do the releases have security findings that stop them, and was each release scanned? | `cm status release-quality --period <from>:<to>` | Release Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Security findings` rows give the blocking findings of all, and the `Scan coverage` rows the share scanned. Lines `Blocking findings:` and `Not scanned:` name the releases, and the command exits 1 on a blocking finding |
| How often does the program release, and how many releases have a defect found in them? | `cm status delivery --period <from>:<to>` | Release Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Release frequency` and `Change failure rate` rows for each release type. A line `Failed:` names each release with its defects |
| Did another person review each change into the integration branch? | `cm status engineering --iteration '<iteration-path>'` | Engineering Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Peer review` rows, which read `1.000` where each pull request had another person's review. A line `Completed without another person's review` names the rest, and the command exits 1 |
| May this release ship? | `cm governance findings <tag>` | Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md) | The last line, which reads `The release may ship`, or `The release may not ship` with the count of open findings. The command exits 0 or 1 to match. That line speaks for the findings alone, and Decisions on [Concepts](../User-Guide/cm-kit/Concepts.md) lists the other checks under Release Readiness |
| Which findings of a release are open, and whose are they? | `cm governance findings <tag>` | Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md) | The `Disposition` column reads `open`, `overdue`, `accepted`, or `resolved`. The `Owner` and `Due` columns are blank until the finding is assigned |
| Which commits does a release add that fail the change rule? | `cm release audit <tag>` | Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) | The `Status` column of each row, and the `Result:` line, which reads `pass` or `fail` with the count of flagged commits. The command exits 1 for `fail` |
| Does a release deliver what its increment planned? | `cm release audit <tag> --iteration '<iteration-path>'` | Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) | The `Plan:` lines, each a planned change the release does not deliver or a change it delivers that was not planned. A planned change the release does not deliver is named for the repository's area alone, where the settings file gives the repository an `area` line. Either makes the command exit 1, and the `Result:` line still reads the commits' `pass` or `fail` |
| Which files did each change of a release alter? | `cm release contents <tag> --files` | Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) | One row for a change and a file, with the kind of the file's last change and its commit |
| Do the scans stop the release? | `cm release status <tag>` | Scans on [Releases](../User-Guide/cm-kit/Releases.md) | The `Scans` row, which reads `clear`, `blocked`, `exception`, or `not loaded`. The command exits 1 for `blocked`. It exits 0 for `not loaded` too, so read the row |
| Is the media recorded, and is the promotion decided? | `cm release status <tag>` | Media on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md) | The `Media` row reads `recorded` or `not recorded`. The `Promotion` row reads `decided` or `not decided` |
| Which findings and commits did the chief engineer accept? | `cm governance approvals --kind "finding accepted"` and `cm governance approvals --kind "commit accepted"` | Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md) | The `Approved by` column has the person's name, and the `Item` column has the release tag or the branch, then the commit |

## Team Lead

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Did another person approve each pull request? | `cm status reviews` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | The `Review` column, which reads `reviewed`, `self-approved`, or `no approval`. The command exits 1 when a row is not `reviewed`. `reviewed` says that another person approved, and stops there. Whether the vote counted for your group is the unit test audit's answer, which the `cm pipeline audit` rows of this table give |
| Which pull requests were completed with the branch policies bypassed, and by whom? | `cm status reviews` | Status Reports on [Reports](../User-Guide/cm-kit/Reports.md) | The `Override` column reads `yes` for such a pull request, and `Completed by` has the person |
| Which pull requests were completed although their ATC run failed? | `cm pipeline audit` | Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `Finding` column reads `ATC gates failed`. The `ATC` column has the result of each pull request's last run, and is there when the settings file names the evidence store |
| Which pull requests trace to zero changes? | `cm pipeline audit` | Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `Finding` column reads `no change linked`, and the `Change` column is blank. The command exits 1 when a row has a finding |
| Did the team lead and a project lead approve each merge after its last push? | `cm pipeline audit` | Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `Approvers` column names each approver with the role. The `Finding` column reads `team lead approval missing`, `project lead approval missing`, or `approval before the last push` where one fails |
| Does each merge have its definition of done and its unit test evidence? | `cm pipeline audit` | Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `Finding` column reads `definition of done items open` or `unit test evidence missing` where one fails |
| Which pull requests lead to more than one change? | `cm pipeline audit` | Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `Finding` column reads `more than one change:` with each change's id |
| How much work did the team finish in an iteration? | `cm status metrics --iteration '<iteration-path>' --area '<area-path>'` | Work Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Velocity` row, in points, beside the `Defect rate` row. Read the trend over the iterations |
| Is the iteration on track, and did its scope change? | `cm status metrics --iteration '<iteration-path>' --area '<area-path>'` | Work Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The days table. `Remaining` against `Ideal` is the burndown. A line `Added to the scope after the first day` names the work items that joined it |
| How long does the team's work take, and where does it wait? | `cm status metrics --iteration '<iteration-path>' --area '<area-path>'` | Work Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The cycle time and lead time rows, in days. The category columns of the days table show where work piles up |
| Who voted on the pull requests of one change? | `cm change show <change-id>` | [Reports](Reports.md), under Change Detail | The `vote` lines under a pull request. A line has the vote as a number, then the reviewer. 10 is an approval and -10 is a rejection |

## Build Engineer

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| How often does the integration branch fail, and how long does it stay broken? | `cm status engineering --iteration '<iteration-path>'` | Engineering Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Build health` rows, the share of builds that passed, and the `Time to restore` rows, in hours. A line `Failed and not restored` names a build the branch has not passed since |
| Would a build of this commit stop at the gate? | `cm pipeline gate --commit <sha>` | Gate on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `Status` column of the row, and the rows under `Flagged commits beneath it:` where that line is shown. The command exits 0 when a build would go on and 1 when it would stop. It runs the loads, so it needs the token |
| Did the kit read a tag as a release, and of which type? | `cm release list` | Release Tag on [Releases](../User-Guide/cm-kit/Releases.md) | The row with the tag's name under `Tag`. The `Type` column has the release type, and is blank for a tag outside each form in the settings file. The command exits 1 when a tag falls outside each form |
| Which release came before this one? | `cm release list` | Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) | The `Previous` column, which is blank for the first tagged release in its repository's history |
| Did a tag move, or leave the server, after it was loaded? | `cm record load tags` | Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) | The `Moved tags` line and the `Absent from the server` line, which read `none` when each tag stayed on its commit and on the server. The load exits 1 when either names a tag. It reads the server, so it needs the token |
| Did the build of the release's commit pass ATC? | `cm release status <tag>` | ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `ATC` row, which reads `passed`, `passed with issues`, `failed`, or `not run`. The command exits 1 for `failed`. The row is there when the settings file names the evidence store |
| Which ATC runs are stored, and how did each end? | `cm pipeline runs` | ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) | One row for a run, newest first. The `Result` column reads `passed`, `passed with issues`, or `failed` |

## Integration Test Leader

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Is this branch ready to test? | `cm change list` | Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The exit code. 0 means each commit has an approved change behind it, was made before the control day, or was accepted. 1 means a row reads `unapproved`, `bypassed`, `unlinked`, or `unauthorized` under `Status` |
| Who last changed each file of a release, under which change, and who approved it? | `cm status file-status --release <tag>` | File Status Report on [Reports](../User-Guide/cm-kit/Reports.md) | One row for a file, with its change, pull request, author, day, approvers, and the unit test audit's finding. The command exits 1 on a finding |
| Were the merges into this branch approved by the leads and unit tested? | `cm pipeline audit` | Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md) | Each row's `Finding` column is blank, and the command exits 0 |
| Which changes are in this release? | `cm release contents <tag>` | Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) | One row for a change the release installs. The first line names the release before it, which the kit compared with |
| Which changes came in between two releases? | `cm release contents <tag> --since <base-tag>` | Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) | One row for a change that `<tag>` installs and `<base-tag>` does not |
| Did the build of each merged pull request pass ATC? | `cm pipeline audit` | ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The `ATC` column, which reads `passed`, `passed with issues`, or `failed`, and `none` where the store's runs leave that pull request out. `passed` means the build met its quality gates, which is another question than the next one |
| Which tests verify each requirement of a release, and what was each test's last result? | `cm status test-trace <tag>` | [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md) | The `State` column of the first table, which reads `verified`, `failing`, or `unverified`. The command exits 1 when a requirement is not `verified` |
| Which requirements does a release leave that zero source files implement? | `cm status unimplemented <tag>` | [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md) | One row for such a requirement. The command exits 1 when it lists one |

## Developer

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Is this commit tied to an approved change? | `cm change list` | Pull Request on [Development](../User-Guide/cm-kit/Development.md) | Find the row by the first eight characters of the commit's id under `Commit`. The `Status` column reads `authorized` when it is |
| Which change is this work item under? | `cm change show <work-item>` | Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md) | For a Story, a Task, or a Bug under a Feature, the one line names the work item's type and ends with `its change is`, then the change's id. The command exits 1 for that line. For a change, the command shows the change itself |
| Does the build link this pull request to its change? | `cm pipeline link --pull-request <id> --dry-run` | [Pipelines](../Configuration/Pipelines.md), under Check | A line that reads `is linked to` or `Would link` means it does. The line `Branch`, then the branch's name, then `names no work item` means you add the link by hand, and the command exits 1. It reads the server, so it needs the token |
| Did this pull request's build pass ATC? | `cm pipeline runs` | ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The row whose `Branch` column reads `pull request`, then the pull request's id. Its `Result` column has the answer |

## Requirements Developer

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Does each requirement have a test case, and do the tests run the code? | `cm status engineering --iteration '<iteration-path>'` | Engineering Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) | The `Requirements test coverage` rows give a share for the system, high-level, and low-level requirements, or `none` for a level with zero requirements. The `Statement coverage` rows read the same build |
| Which change requests still wait for a Feature, an approval, or a requirement file? | `cm intake list` | Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) | One row for a change request. `Feature` is blank until `cm intake create` has run. `Approved by` is blank for a Feature that waits for an approval that stands, and fills after the work item load. The `Requirement file` column reads `found` or `missing`. The list has that column where the settings file's `atc.requirements` line names the folder |
| Which requirements lack a parent paragraph? | `cm status parents <tag>` | [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md) | The table `Requirements Lacking A Parent Paragraph`, whose `Reason` column reads `names <specification> and no paragraph` or `states no parent`. The command exits 1 when the table has a row. With `<tag>` left out, the command reads the stored run with the highest build number, from any branch of your repository |

## Records Owner

The data manager asks the questions about deliverables.

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Which document revisions are registered, and is each one reviewed? | `cm document list` | Document Revision on [Documents](../User-Guide/cm-kit/Documents.md) | The `Review state` column, which reads `reviewed`, `open comments`, or `no review`. The command exits 1 when a row is not `reviewed` |
| Which revision of each document is the approved one? | `cm document list --latest` | Document Revision on [Documents](../User-Guide/cm-kit/Documents.md) | One row for a document, with the `Revision` and `Approved on` columns |
| Is each file in the library still the file that was registered? | `cm document verify` | Document Revision on [Documents](../User-Guide/cm-kit/Documents.md) | The `Result` column, which reads `intact`, `altered`, or `missing`. The command exits 1 when a row is not `intact` |
| Which deliverables are due, overdue, or submitted? | `cm document deliveries` | Deliverables on [Documents](../User-Guide/cm-kit/Documents.md) | The `Status` column, which reads `submitted`, `late`, `due`, or `overdue`. The command exits 1 when a row reads `overdue` |
| Which deliverables did the government approve or disapprove? | `cm document deliveries` | Deliverables on [Documents](../User-Guide/cm-kit/Documents.md) | The `Decision` column, which reads `approved`, `approved with comments`, `disapproved`, or `awaiting`. The command exits 1 when a deliverable's last row reads `disapproved` |
| Is one deliverable submitted, decided, registered, intact, and reviewed? | `cm status evidence <deliverable>` | Deliverables on [Documents](../User-Guide/cm-kit/Documents.md) | The `State` column of the `Submission`, `Decision`, `Revision`, `Library copy`, and `Reviews` rows. The command exits 1 when a row shows a gap |

## Data Transfer Agent

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Which transfers wait on the agent's approval? | `cm transfer list` | Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md) | The rows whose `State` column reads `requested`. Their `Agent` column is blank |
| Which files are in one transfer? | `cm transfer show <reference>` | Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md) | The lines at the top are the transfer's facts, such as who asked for it and who read the files. Under them is one row for a file, with its size and its hash |
| Did the files of a transfer arrive as they left? | `cm transfer list` | Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md) | The `Result` column on the receiving network, which reads `intact` or `differs` once the files are checked on arrival |
| Which software came in from another organization, and which checks did it get? | `cm transfer receipts` | Receipt on [Transfers](../User-Guide/cm-kit/Transfers.md) | One row for a receipt, newest first. The `Checks` column has the intake checks, and `Exception` and `Authorized by` are filled where a check was waived |
| Which files came with one receipt? | `cm transfer receipts --reference <reference>` | Receipt on [Transfers](../User-Guide/cm-kit/Transfers.md) | One row for a file, with the `Item`, `Size`, and `Hash` columns |

## Service Owner

| Question | Command | Page | Reading the answer |
| --- | --- | --- | --- |
| Which shared services are registered? | `cm service list` | Service Register on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) | One row for a service, in order of name, with its `Owner` and `Support end` columns |
| Which services have lost their support, or lose it within 90 days? | `cm service support` | Service Register on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) | A row is a service whose support ended or ends within 90 days. The `Support` column reads `ended` or `ends soon`. The command exits 1 when it lists a service. `--days <days>` sets another count of days |
| Which services does a change to one service reach? | `cm service impact <service>` | Service Change on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) | One row for a service that depends on the one you name. The `Through` column gives the path between the two |
| Which requests name a service, and did the board approve each change to it? | `cm service requests` | Service Request on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) | The `Service` column has the service a work item names. `Decided by` has the person who approved a change. The `Finding` column reads `no service named`, `unknown service`, or `approved outside the board`, and the command exits 1 when a row has a finding |

## Questions With No Command

These questions are answered outside the kit's commands. Where another tool has the answer, the line names it.

- The configuration items and their identifiers. The CMDB module's records have them: an item is identified by its Name, and a part number or a serial number is an alias on the item's record.
- The history of one file, and whether a file was deleted or renamed. Git has both, with `git log --follow` on the file.
- The component one file belongs to. The map sheet the database designer keeps has the pattern the file fits.
- The reason a person completed a pull request with the branch policies bypassed. The pull request on the server has it, where the person wrote one.
- The people who may approve at each step. The server's branch policies and the `approvers` line of the settings file state them, and `cm pipeline policies` checks the reviewer policies.
- The states a work item type has on the server. The project's process settings show them.
- A unit test for each changed file. The unit test audit reads the unit test evidence in each pull request's definition of done.
- A requirement's bearing on safety and on security. The responsible engineers decide it, and the requirement file ATC keeps for a change request has the safety and security lines. ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) says more under Requirement Files.
- The builds between two runs, and how each ended. The pipeline's page on the server lists them.
- The requirements that trace to zero design elements. ATC's reports in the evidence store have them.
- The requirements a proposed change would reach. ATC's reports have that too.
- The full contents of the document that describes a release. The kit gives the list of changes the release installs, with `cm release contents`.
- A database change that traces to zero changes.
- A release as built compared with the documents that describe it.
- The problems that were open on the day a release was delivered.
- The fielded problems sorted by cause, and the work items marked as duplicates.
- The size of the work planned for a release. The boards and queries on the server have it, and `cm status planned` lists the changes planned for an increment.
- The work in each sprint, and the hours spent on a piece of work. The server has both.
- The team's rate of work from sprint to sprint.
- The results of the static analysis of the source before review.
- The reports that went out in a period, other than the document revisions `cm document list` and `cm document verify` cover. Given one file, `cm record find` names the record it is.
- The marking that says which customer may receive a release.
- The configuration items that left the product, and the person in each role.
