# Status

Status produces the status reports from the store, and the work metrics from the warehouse. The configuration management lead or an analyst runs it, on your reporting schedule or when a reader asks for a report. It reads what Record loaded, and the warehouse what the facts load wrote, and sends no request to the server. [Record](Record.md) explains the store.

## Behavior

A report describes the store as of its last load. Its first line gives that time, and the kit counts days up to that time. Run the same report twice on the same store and the rows are the same. A report is also written as a CSV file under `output/reports`, so you can hand it on or open it in a reporting tool.

The trace commands put what ATC found in a build beside the kit's record of a release. The kit works out no trace of its own, and each trace in these reports is one ATC wrote. [ATC](ATC.md) says more.

### Changes Command

The changes command prints the change status report, which has one row for a change, which is a Feature or a Bug with no parent. The row names the change request the change came from. It gives the change's state, with the time the change entered that state and the days since. It gives the approver and the time of the approval for an approved change. It counts the completed pull requests and the commits on the integration branch that are tied to the change.

### Approved Command

The approved command prints the approved changes report, which lists the changes in the approved state, oldest approval first. The product owner reads it to see the approved work that waits.

### Reviews Command

The reviews command prints the peer review report, which has one row for a completed pull request into the integration branch. It counts the approving votes from people other than the person who opened the pull request, and the rejecting votes. Its last column is the review result. The command exits 1 when a pull request was completed without an approval from another person.

### Metrics Command

The metrics command counts an iteration's work from the warehouse, for one team by its area path or for the whole program. The work metrics give the velocity, the burndown and burnup by day, the cycle time and lead time, the cumulative flow, the work by type, and the defect rate by severity. Each figure comes with the rule it was counted by. The engineering metrics count, for each repository and the program, the share of pull requests another person reviewed and their review time, the share of integration builds that passed and the time to restore a failed one, and the requirements test coverage beside the statement coverage. The release and delivery metrics count the releases of each type and the share a defect was found in, the days from a release's tag to each install, and the share of deliverables submitted on time and accepted. The release quality metrics count the releases' blocking security findings beside the share scanned, their database design findings beside the share read, and the share of site systems at the expected release. [Work Metrics](../Reference/Work-Metrics.md) gives each metric's measurement specification.

### Commitment Command

The commitment command lists the Features a program increment committed to, with the story points of their children planned, now, and done, and the Features its iteration has that it did not commit.

### Predictability Command

The predictability command prints a row for each team and one for the program from the increment's PI objectives. A row gives the business value planned for the committed objectives and the value achieved, and their share, which is the predictability.

### Problems Command

The problems command lists the problems with their releases and age.

### Pareto Command

`cm status pareto` counts the problems by Cause, largest first.

### Screening Command

The screening command screens the open problems for non-conformance and corrective action.

### Evidence Command

The evidence command gathers the facts behind one deliverable from Document's records. It shows whether the deliverable was submitted and whether the revision it delivers is registered. It also checks that revision's library copy and its reviews. It exits 1 when one of them has a gap.

### Unimplemented Command

The unimplemented command lists the requirements a release leaves with no code.

### Test Trace Command

The test-trace command gives each requirement's tests and their results.

### Requirements Trace Command

The requirements-trace command follows each change of a release to its requirements, their design elements, and the pull requests that delivered it.

### Matrix Command

The matrix command puts that whole chain in one row for a change.

### Parents Command

The parents command gives each requirement's parent paragraph in a specification.

## Commands

| Command | Result |
| --- | --- |
| `cm status changes` | Prints the change status report |
| `cm status approved` | Prints the approved changes report |
| `cm status metrics --iteration <iteration-path>` | Prints the work metrics of an iteration from the warehouse, and exits 1 when a finished work item lacks a value the metrics count |
| `cm status problems` | Prints the problems with their state, priority, and releases from the warehouse, and exits 1 when a problem lacks a Board Priority or a found in release |
| `cm status pareto [--release <release>]` | Prints the problems counted by Cause from the warehouse, and exits 1 when a problem has no Cause |
| `cm status predictability --pi <increment>` | Prints each team's PI predictability from the objectives in the warehouse, and exits 1 when an objective has no achieved value after the increment's end |
| `cm status screening [--since <day>]` | Screens the open problems for non-conformance and corrective action from the warehouse, and exits 1 when one screens `yes` or `undetermined` |
| `cm status commitment --pi <increment>` | Prints the commitment of a program increment from the warehouse, and exits 1 when a Feature in its iteration names no increment or has no category |
| `cm status evidence <deliverable>` | Prints the evidence behind a deliverable, and exits 1 on a gap |
| `cm status reviews` | Prints the peer review report, and exits 1 for a pull request without an approval from another person |
| `cm status unimplemented <tag>` | Lists the requirements a release leaves with no code, and exits 1 when it lists one |
| `cm status test-trace <tag>` | Lists each requirement of a release with its tests and results, and exits 1 for one that is failing or unverified |
| `cm status requirements-trace <tag>` | Follows each change of a release to its requirements and design elements |
| `cm status matrix <tag>` | Prints the traceability matrix of a release |
| `cm status parents <tag>` | Lists each requirement's parent paragraph in a specification, as the release's build has it. Without the tag it reads the branch's build of the highest number |

The steps are on [Produce A Status Report](../Tasks/Produce-A-Status-Report.md), [Produce The Work Metrics](../Tasks/Produce-The-Work-Metrics.md), [Produce The Engineering Metrics](../Tasks/Produce-The-Engineering-Metrics.md), [Produce The Release And Delivery Metrics](../Tasks/Produce-The-Release-And-Delivery-Metrics.md), [Produce The Release Quality Metrics](../Tasks/Produce-The-Release-Quality-Metrics.md), [Produce The Increment Commitment](../Tasks/Produce-The-Increment-Commitment.md), [Produce The Problem Reports](../Tasks/Produce-The-Problem-Reports.md), [Screen The Problems](../Tasks/Screen-The-Problems.md), [Load The PI Objectives And Read The Predictability](../Tasks/Load-The-PI-Objectives-And-Read-The-Predictability.md), [Assemble The Evidence Behind A Deliverable](../Tasks/Assemble-The-Evidence-Behind-A-Deliverable.md), and [Produce The Trace Reports Of A Release](../Tasks/Produce-The-Trace-Reports-Of-A-Release.md). [Reports](../Reference/Reports.md) explains the columns.

## Records

Status owns the report files under `output/reports` whose names start with `status-`, and the evidence files under `output/evidence` whose names start with `deliverable-`. It writes no record in the store. It reads Record's work items, states, commits, pull requests, votes, and load runs, and Intake's change requests. For a deliverable's evidence it reads Document's revisions, reviews, and submissions. For the trace reports it reads Pipeline's ATC runs and their evidence, and Record's tags. For the work metrics it reads the warehouse's `fact_work_item_revision`, `dim_iteration`, and `load_control`. [Exchanges](../Reference/Exchanges.md) says who takes the reports.
