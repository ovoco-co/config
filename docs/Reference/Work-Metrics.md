# Work Metrics

Each work metric `cm status metrics` shows has a measurement specification below. A specification starts with the question the metric answers and the people who ask it. It says what the kit counts and how it works out the figure. It ends with how to read the figure and the role that owns the metric. The configuration management lead produces the metrics, and hands them to the readers each specification names. See Work Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md). [Reports](Reports.md) explains the lines and columns under Work Metrics Report.

## Counting Rules

A metric counts the team's work, and names the team alone. Read each metric beside the metric that balances it, which its table names, so a rise in one figure is not bought with a fall in another.

The metrics read the warehouse's `fact_work_item_revision`, which has a row for each revision of a work item, and the iterations' days from `dim_iteration`. [Warehouse Tables](Warehouse-Tables.md) lists their columns.

A day is a day in UTC, from its first second to its last. The iteration's days are its first and last day on the server, and both count. A period's days are its first and last day, and both count. The days after the warehouse's last facts load are not counted, so the metrics of an iteration still running read up to the day of that load.

A work item reads on a day as its last revision made before the day ended. A member is a work item that, at the end of the last day counted, is in the iteration or under it, and in the area or under it where `--area` is given, and whose state is not in the `Removed` category. With `--period`, the iteration can be any iteration whose days overlap the period. A work item moved from one iteration to another counts once, in the iteration it ended in.

The server gives each state of a work item type a category, which is `Proposed`, `InProgress`, `Resolved`, `Completed`, or `Removed`. The metrics count by category, as the server's own Velocity, Cycle Time, and Cumulative Flow widgets do. A work item starts on its first move into an `InProgress` or `Resolved` state. It finishes on its first move into a `Completed` state, and the metrics count it as finished in the iteration where that move falls within the days. The settings file's `defect_types` line names the types that are defects, and the kit counts `Bug` where the file leaves the line out.

The warehouse keeps each revision, so a later change to a work item leaves the figures of the days before it as they were.

## Velocity

| Part | Specification |
| --- | --- |
| Question | How much work does the team finish in an iteration? |
| Readers | The team lead, who plans the next iteration with it, and the customer, each iteration |
| Counted | The story points a member has when it first moves into a `Completed` state within the days |
| Figure | The sum of those points |
| Reading | The trend over the iterations. A single iteration's figure says little on its own. Read it beside the defect rate, since points finished with more defects are not more work done |
| Data check | A finished work item whose story points field is blank is named and counted as 0 |
| Owner | The team lead |
| Review | Once a program increment, with the other metrics |

## Burndown And Burnup

| Part | Specification |
| --- | --- |
| Question | Is the iteration on track, and did its scope change? |
| Readers | The team, each day, and the customer, each iteration |
| Counted | The story points and the state category a member has when a day ends, on the days it is in the iteration |
| Figure | For each day, the scope is the points of the members in the iteration and not `Removed`. Done is the points of those in a `Completed` state, and remaining is the scope less done. The ideal line runs straight from the first day's scope to 0 on the last day |
| Reading | The burndown is remaining against the ideal line. The burnup is done against the scope. A rise in scope is work added to the iteration, and the report names the work items that joined it. Where the work joined after the first day, the ideal line starts at that day's smaller scope, and can be 0 throughout, so read the burnup instead |
| Data check | An iteration whose start or finish date is blank on the server is refused. A work item added after the first day is named on its day |
| Owner | The team lead |
| Review | Once a program increment, with the other metrics |

## Cycle Time And Lead Time

| Part | Specification |
| --- | --- |
| Question | How long does a work item take to finish from its start, and from the day it was made? |
| Readers | The team lead, who looks for waits in the work |
| Counted | Each finished member's first revision, its start, and its finish |
| Figure | The cycle time is the days from the start to the finish. The lead time is the days from the first revision to the finish. The report gives the median and the eighty-fifth percentile of each, in days with one decimal. The eighty-fifth percentile is the time 85 work items in 100 finish within |
| Reading | The trend over the iterations, and the work items past the eighty-fifth percentile, which the report names. Read it beside velocity, since faster work that finishes less is a loss |
| Data check | A finished work item that moved into a `Completed` state before any move into an `InProgress` or `Resolved` state is timed from its first revision and named |
| Owner | The team lead |
| Review | Once a program increment, with the other metrics |

## Cumulative Flow

| Part | Specification |
| --- | --- |
| Question | Where does work pile up? |
| Readers | The team lead |
| Counted | The state category a member has when a day ends, on the days it is in the iteration |
| Figure | The count of members in each category, for each day. The days table gives a column for each category |
| Reading | A band that widens from day to day is a queue. A `Resolved` band that grows while `Completed` stays flat is work that waits on its last step |
| Data check | A work item in a `Removed` state is left out |
| Owner | The team lead |
| Review | Once a program increment, with the other metrics |

## Work By Type

| Part | Specification |
| --- | --- |
| Question | What share of the finished work is features, defects, and other work? |
| Readers | The product owner |
| Counted | The type of each work item finished within the days, at its finish |
| Figure | The count of finished work items of each type, and its share of the work items finished, with three decimals |
| Reading | The shares' trend over the iterations. A growing share of defects is time taken from Feature work |
| Data check | A work item's type is its type at its finish |
| Owner | The product owner |
| Review | Once a program increment, with the other metrics |

## Defect Rate

| Part | Specification |
| --- | --- |
| Question | How much of the finished work is defects, and how severe are they? |
| Readers | The customer, each iteration, and Software Quality Assurance |
| Counted | The defects finished within the days, by severity, and the work items finished |
| Figure | The defects finished over the work items finished, as a share with three decimals, for the defects together and for each severity |
| Reading | The trend over the iterations. Read it beside velocity |
| Data check | A defect whose severity field is blank is counted apart and named |
| Owner | Software Quality Assurance |
| Review | Once a program increment, with the other metrics |

## Increment Commitment

`cm status commitment` reads the same revisions and days, and counts by the rules above. A program increment is a name a Feature's increment field gives, such as `PI-63`, and the settings file's `work_tracking.increments` section gives its iteration path. The increment's days are its iteration's days, and the last day counted is its last day, or the day of the warehouse's last facts load where that is earlier.

A Feature reads as it stood at the end of the last day counted. Its category is `ER` or `DR`, from its change request type as the settings file's `intake.categories` section maps it. A Feature is committed to the increment where its increment field names the increment and its category is `ER` or `DR`. The commitment counts what a Feature states, so a Feature in the increment's iteration whose field is blank is named for the lead to have it filled, and left out of the totals. A Feature's children are the work items whose parent it is at the end of the day, not `Removed`. A committed Feature whose children are all `Removed`, or that has zero children, counts 0 points.

| Part | Specification |
| --- | --- |
| Question | Did the program increment deliver what its planning committed to? |
| Readers | The team lead and the customer, at the increment's end, and the product owner during it |
| Counted | Each committed Feature's children, with the story points and the state category each child has when the increment's first day ends, and when the last day counted ends |
| Figure | Points planned are the story points the children have when the first day ends. Points now are the story points they have when the last day counted ends, and points done are those of the children in a `Completed` state then. The share of planned points done has three decimals |
| Reading | The share at the increment's end, and its trend over the increments. Read it beside the Features moved out, the Features taken on after planning, and the points now, since a high share bought by moving work out, or by taking on less, is a loss |
| Data check | A Feature in the increment's iteration whose increment field is blank, and a Feature whose change request type maps to neither `ER` nor `DR`, are named and left out of the totals. A committed Feature whose increment field changed after the first day is named |
| Owner | The team lead |
| Review | Once a program increment, with the other metrics |

## Problem Status

`cm status problems` reads the same revisions, and each work item's earliest delivering release. A problem is a work item of a type the settings file's `defect_types` line names, or a Feature of category `DR`, as it stands at the end of the day of the warehouse's last facts load. A problem whose Duplicate Of link names another work item is left out of every count and listed apart. A problem is closed where its state is in the `Completed` or `Removed` category, and its closed time is its latest move into such a state. An open problem's age is the days from its first revision to the day of the load. Its fixed in release is the earliest release, by the time its tag was made, whose tag reaches a commit that a completed pull request linked to the problem, or to one of its children, brought.

| Part | Specification |
| --- | --- |
| Question | How many problems are open, and how long have they stood? |
| Readers | The program's monthly metrics report, the customer, and Software Quality Assurance |
| Counted | Each problem's state category, first revision, latest move into a closed state, Board Priority, found in release, and delivering release |
| Figure | The count open and the count closed. The days the oldest open problem has stood, and the median of the open problems' days, with one decimal |
| Reading | The open count and the median age over the months. Read them beside the Pareto of causes, since closing problems fast while the same cause recurs is a loss |
| Data check | A problem whose Board Priority field or found in release field is blank is named. A Duplicate is left out and listed apart |
| Owner | Software Quality Assurance |
| Review | Once a month, with the metrics report |

## Pareto Of Causes

`cm status pareto` counts the problems `cm status problems` lists by their Cause. With `--release`, it counts the problems whose found in release is the release given.

| Part | Specification |
| --- | --- |
| Question | Which causes produce most of the problems, so corrective action goes where it pays? |
| Readers | Software Quality Assurance and the team lead |
| Counted | Each problem's Cause, and its found in release where `--release` is given |
| Figure | The count of problems for each Cause, largest first. Its share of the problems with a Cause, and the running share, each with three decimals |
| Reading | The causes that together make most of the problems, read over the releases. Read it beside the problem status, since a cause that falls away while open problems age is not fixed |
| Data check | A problem whose Cause field is blank is named and counted apart. A Duplicate is left out |
| Owner | Software Quality Assurance |
| Review | Once a program increment, with the other metrics |

## Problem Screening

`cm status screening` screens the open problems `cm status problems` lists. The release a site system runs is the release of its latest install, by the install's day. A problem's found in release is the Version of that name in the warehouse, ignoring capitals, and its product line is what that Version is a version of. Its fixed in release is the Version whose name is the tag of its fixed in release. Where the warehouse lacks a Version of that name, the screening cannot place the fix and reads `undetermined`. The releases of a line are ordered by their version numbers, compared part by part, a number as a number, so 1.10 follows 1.9. A problem is in a release of its line at or after its found in release, and before its fixed in release.

| Part | Specification |
| --- | --- |
| Question | Which open problems are non-conformances, and which causes recur enough to need corrective action? |
| Readers | Software Quality Assurance and the board |
| Counted | Each open problem's Board Priority, found in release, fixed in release, Cause, and first revision. Each site system's latest install and its release. Each release's product line and version number |
| Figure | For each open problem, a non-conformance screening and a corrective action screening, each `yes`, `no`, or `undetermined`. A non-conformance is a problem of Board Priority 1, whose first number is 1, in a release a site system runs. A corrective action is due where at least two other problems found since the day given share the Cause. The figures count each outcome |
| Reading | Each `yes` goes to the board. Read the counts beside the problem status and the Pareto of causes |
| Data check | A screening missing an input reads `undetermined` and names every input it lacks: a blank Board Priority, a blank found in release, a found in release or a fixed in release that names a Version the warehouse lacks, a site system the warehouse has zero installs of, or a blank Cause. The figures count the site systems with an install |
| Owner | Software Quality Assurance |
| Review | Once a month, with the metrics report |

## PI Predictability

`cm status predictability` reads the PI objectives of the increment's latest load in the warehouse, which `cm record load objectives` keeps from the release train's sheet. Each objective has its team, whether the team committed to it at planning, its business value planned, and, after the increment's end, its business value achieved, each from 1 to 10 as the business owners give it. The value planned counts the committed objectives alone, and the value achieved counts every objective, committed and uncommitted, as SAFe counts program predictability.

| Part | Specification |
| --- | --- |
| Question | Does each team deliver the business value it commits to at planning, so the program can plan on it? |
| Readers | The release train, the product owner, and the customer, at each increment's end |
| Counted | Each objective's team, whether it was committed, and its business value planned and achieved, from the latest load of the increment's sheet |
| Figure | For each team and for the program, the value planned counts the committed objectives, and the value achieved counts every objective. The predictability is their share, with three decimals |
| Reading | The share against SAFe's band of 0.800 to 1.000. A share far above 1.000 reads as planning that commits too little. Read it beside the increment commitment, since a team can achieve its objectives while its Features move out |
| Data check | A sheet with a blank required cell, a value outside 1 to 10, or an objective named twice is not loaded. An objective whose achieved value is blank after the increment's last day is named |
| Owner | The release train engineer, with each team lead for the team's row |
| Review | Once an increment, at its end |

## Engineering Metrics

`cm status engineering` reads three pairs of metrics from the warehouse, each with the metric that balances it. Peer review is read beside review time, build health beside time to restore, and requirements test coverage beside statement coverage. Each has a row for each repository the settings file's `code` section names, and a row for the program, all those repositories together. A repository counts on its integration branch alone, which is the branch the settings file gives it.

The days are counted as the work metrics count them, under Counting Rules above. A pull request counts on the day it was completed, and an ATC run on the day ATC stored its evidence. The warehouse keeps each pull request's review result and its counts of votes, and leaves out the voters' names, so the figures are the team's.

## Peer Review

| Part | Specification |
| --- | --- |
| Question | Is each change into the integration branch reviewed by another person before it is completed? |
| Readers | The chief engineer and Software Quality Assurance, each iteration, and the customer through the program's review process |
| Counted | Each pull request completed into the integration branch within the days, with its review result and whether its completion bypassed policy. The result is `reviewed` where a person other than its author approved it, `self-approved` where only its author did, and `no approval` otherwise, as `cm status reviews` reads it |
| Figure | The pull requests reviewed over all those completed, as a share with three decimals, with the two counts |
| Reading | 1.000 is expected. Each pull request below it is named, and so is each one whose policy was bypassed. Read it beside review time, since a review held to a full count can still become a queue |
| Data check | A pull request that completed with zero votes reads `no approval`. The server closes voting when a pull request completes, so a review after completion is not counted |
| Owner | The chief engineer |
| Review | Once a program increment, with the other metrics |

## Review Time

| Part | Specification |
| --- | --- |
| Question | Does review hold changes up? |
| Readers | The team lead, so review stays thorough and moves at the pace of the work |
| Counted | The time each of the same pull requests was opened and the time it was completed |
| Figure | The hours from opened to completed. The median, and the eighty-fifth percentile, each with one decimal. The eighty-fifth percentile is the time 85 pull requests in 100 are completed within |
| Reading | The trend over the iterations, and the pull requests past the eighty-fifth percentile of the program's, which the report names. Read it beside peer review, since review time cut by skipping review is a loss |
| Data check | A pull request still open is not counted |
| Owner | The team lead |
| Review | Once a program increment, with the other metrics |

## Build Health

| Part | Specification |
| --- | --- |
| Question | Does the integration branch build and pass its quality gates? |
| Readers | The build engineer and the team lead |
| Counted | Each ATC run of the integration branch whose evidence ATC stored within the days, with the job's status. A run passed where the job succeeded, or succeeded with issues |
| Figure | The runs that passed over all those runs, as a share with three decimals, with the two counts |
| Reading | The trend. Each failed run is named with its build. Read it beside time to restore, since a branch that fails seldom but stays broken costs more |
| Data check | A build stopped before ATC's store step, so the evidence store lacks its run, and it is not counted. A pull request build's run is not counted |
| Owner | The build engineer |
| Review | Once a program increment, with the other metrics |

## Time To Restore

| Part | Specification |
| --- | --- |
| Question | When the integration branch breaks, how long until it builds again? |
| Readers | The build engineer |
| Counted | The time each failed run's evidence was stored, and the time of the next passed run of the same repository's integration branch, which can fall after the days |
| Figure | The hours from the failed run to the next passed run. The median, with one decimal |
| Reading | The trend. A failed run that is the branch's latest, with a passed run still to come, is named as not restored, and the command exits 1 |
| Data check | A failed run not restored is named, and not counted as 0 |
| Owner | The build engineer |
| Review | Once a program increment, with the other metrics |

## Requirements Test Coverage

| Part | Specification |
| --- | --- |
| Question | Does each requirement have a test case? |
| Readers | The systems engineering lead, Software Quality Assurance, and the customer through the program's trace |
| Counted | The latest run of the integration branch within the days that has a traceability summary. For the system, high-level, and low-level requirements, the total and the count that have test cases, which are the run's measures `sys_reqs`, `hlrs`, and `llrs` with `.total` and `.that.have_test_cases` |
| Figure | For each level, the requirements with test cases over all of them, as a share with three decimals, with the two counts and the run's build. The program's row adds the counts of each repository's run |
| Reading | The trend over the iterations toward 1.000 at each level. Read it beside statement coverage |
| Data check | A level whose requirement count is zero reads `none`, not 0. A repository whose latest run lacks a traceability summary is named, and the figure reads the latest run that has one |
| Owner | The systems engineering lead |
| Review | Once a program increment, with the other metrics |

## Statement Coverage

| Part | Specification |
| --- | --- |
| Question | Do the tests run the code? |
| Readers | The team lead and Software Quality Assurance |
| Counted | The statements covered and the statements in all, from the code coverage summary of the run the requirements test coverage read |
| Figure | The statements covered over all of them, as a share with three decimals, with the two counts and the run's build |
| Reading | The trend, beside the requirements test coverage. A high requirements coverage with a low statement coverage shows code outside each requirement, or tests that miss it |
| Data check | A run that lacks a code coverage summary reads `none` |
| Owner | The team lead |
| Review | Once a program increment, with the other metrics |

## Release And Delivery Metrics

`cm status delivery` reads the releases, the installs, and the deliverables' submissions from the warehouse. Release frequency and delivery lead time are each read beside the change failure rate, and on-time delivery beside acceptance. The release metrics have a row for each release type and a row for all releases. A release is a tag whose name matches a form in the settings file's `release.types`, and its type is that form's name. The deliverable metrics have a row for each contract and a row for all contracts.

The days are counted as the work metrics count them, under Counting Rules above. A release counts on the day it was tagged, an install on its install day, a submission on its due day, and a decision on its decided day. The warehouse keeps the tags and the submissions, and leaves out the names of the people behind them.

## Release Frequency

| Part | Specification |
| --- | --- |
| Question | How often does the program release? |
| Readers | The configuration management lead and the customer, each month |
| Counted | Each tag made within the days whose name matches a release type, with its type |
| Figure | The count of releases of each type, and of all |
| Reading | The trend over the periods. Read it beside the change failure rate, since more releases with more problems are a loss |
| Data check | A tag counts as a release where it matches a form in `release.types` |
| Owner | The configuration management lead |
| Review | Once a program increment, with the other metrics |

## Change Failure Rate

| Part | Specification |
| --- | --- |
| Question | How many releases have a problem found in them? |
| Readers | The chief engineer, Software Quality Assurance, and the customer |
| Counted | Each release within the days, and each defect whose found-in release at its latest revision is that release. The defects are the types the settings file's `defect_types` line names, and `Bug` where the file leaves the line out |
| Figure | The releases with a defect found in them over all those releases, as a share with three decimals, with the two counts |
| Reading | The trend. Each failed release is named with its defects |
| Data check | A defect found later increases the figure at the next run, since the figure reads the defects as of the last facts load. A defect whose found-in release field is blank is not counted |
| Owner | The chief engineer |
| Review | Once a program increment, with the other metrics |

## Delivery Lead Time

| Part | Specification |
| --- | --- |
| Question | How long does a release take to reach the sites? |
| Readers | The configuration management lead and the field service lead |
| Counted | Each install within the days, the day its release was tagged, and its install day |
| Figure | The days from the tag to the install. The median, and the eighty-fifth percentile, each with one decimal, for each release type and for all |
| Reading | The trend. Read it beside the change failure rate, since a release that reaches the sites sooner with more problems is a loss |
| Data check | An install whose release names a tag the warehouse lacks is named and not counted |
| Owner | The configuration management lead |
| Review | Once a program increment, with the other metrics |

## On-Time Delivery

| Part | Specification |
| --- | --- |
| Question | Are the deliverables submitted by their due days? |
| Readers | The configuration management lead, and the customer in the program progress metrics |
| Counted | Each submission due within the days, its due day, and its submitted day |
| Figure | The submissions made on or before their due day over those due, as a share with three decimals, with the two counts |
| Reading | 1.000 is expected. Each late or overdue deliverable is named. Read it beside acceptance, since a deliverable sent on time and sent back is not delivered |
| Data check | A submission not yet due is not counted. One whose submitted day is blank and whose due day passed by the day of the last facts load is overdue, and counts as late |
| Owner | The configuration management lead |
| Review | Once a program increment, with the other metrics |

## Acceptance

| Part | Specification |
| --- | --- |
| Question | Does the customer accept what is submitted? |
| Readers | The configuration management lead, the document owners, and the customer |
| Counted | Each decision within the days |
| Figure | The decisions that read `approved` or `approved with comments` over all decisions, as a share with three decimals, with the two counts |
| Reading | The trend toward 1.000. Each decision that did not accept is named. The command exits 1 while a deliverable's latest decision within the days did not accept |
| Data check | A submission still waiting for its decision is not counted |
| Owner | The configuration management lead |
| Review | Once a program increment, with the other metrics |

## Release Quality Metrics

`cm status release-quality` reads the releases' scan results, their database design readings and findings, and the site systems' expected releases and installs from the warehouse. Security findings are read beside the scan coverage, database findings beside the design coverage, and the sites at the expected release beside the delivery lead time under Release And Delivery Metrics. The release metrics count the releases of the release and delivery metrics, with a row for each release type and a row for all. The sites have a row for each site and a row for all.

## Security Findings

| Part | Specification |
| --- | --- |
| Question | Do the releases have security findings that stop a release? |
| Readers | The chief engineer, the information system security officer, and the customer |
| Counted | Each scan result of each release within the days: its tool, its category or level, and its count of findings. A finding blocks as the release status reads it. A sheet's category blocks where the settings file's `release.blocking_categories` names it, and a SARIF result's level where `release.blocking_levels` names it. Every one blocks where the line is absent |
| Figure | The blocking findings and all the findings of the releases scanned, for each release type and for all |
| Reading | 0 blocking findings is expected. Each release with blocking findings is named, and the command exits 1. Read it beside the scan coverage, since few findings from few scans prove little |
| Data check | A release still to be scanned counts zero findings, and is named under the scan coverage |
| Owner | The chief engineer |
| Review | Once a program increment, with the other metrics |

## Scan Coverage

| Part | Specification |
| --- | --- |
| Question | Was each release scanned? |
| Readers | The configuration management lead and the information system security officer |
| Counted | Each release within the days, and whether it has a scan result of any tool |
| Figure | The releases scanned over all those releases, as a share with three decimals, with the two counts |
| Reading | 1.000 is expected. Each release not scanned is named |
| Data check | A tag counts as a release where it matches a form in `release.types` |
| Owner | The configuration management lead |
| Review | Once a program increment, with the other metrics |

## Database Findings

| Part | Specification |
| --- | --- |
| Question | Do the releases change the database design in ways outside the scripts' requests? |
| Readers | The database administrator group and the chief engineer |
| Counted | Each design finding the database design audit kept for each release within the days |
| Figure | The count of findings, and the count of releases read for their design |
| Reading | 0 is expected. Each release with findings is named. Read it beside the design coverage, since a release still to be read counts zero findings |
| Data check | A release not read for its design is named under the design coverage |
| Owner | The database administrator group |
| Review | Once a program increment, with the other metrics |

## Design Coverage

| Part | Specification |
| --- | --- |
| Question | Was each release's database design read? |
| Readers | The configuration management lead and the database administrator group |
| Counted | Each release within the days, and whether it has a design reading of any database. A clean audit leaves zero findings, so the reading is what shows the design was checked |
| Figure | The releases read over all those releases, as a share with three decimals, with the two counts |
| Reading | 1.000 is expected where the team keeps a design database. Each release not read is named |
| Data check | A tag counts as a release where it matches a form in `release.types` |
| Owner | The configuration management lead |
| Review | Once a program increment, with the other metrics |

## Sites At The Expected Release

| Part | Specification |
| --- | --- |
| Question | Do the sites run the release the plan expects? |
| Readers | The configuration management lead, the field service lead, and the customer |
| Counted | Each site system the expected sheet names, with its expected release, and its latest install on or before the last day counted |
| Figure | The site systems whose latest install is of the expected release over all the expected site systems, as a share with three decimals, with the two counts, for each site and for all |
| Reading | The trend toward 1.000 over a rollout. Each site system not at its expected release is named with the release it runs, or `not installed`. Read it beside the delivery lead time, since a rollout hurried to the sites is read there. Site Comparison on [Sites](../User-Guide/cm-kit/Sites.md) compares the updates as well |
| Data check | A site system the warehouse has zero installs of reads `not installed`. An install after the last day counted is not read |
| Owner | The configuration management lead |
| Review | Once a program increment, with the other metrics |
