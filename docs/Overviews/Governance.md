# Governance

Governance records what people decide about the findings of a release audit and about flagged commits on the integration branch, and reports the approvals the record has. The configuration management lead runs it, with the chief engineer's decisions. A finding is a commit that a release audit flags, or a difference that the database design audit or design check of the release found. [Baselines And Audits](../Concepts/Baselines-And-Audits.md) explains the audits behind it.

## Behavior

A release audit that fails names the commits whose status does not pass. [Reports](../Reference/Reports.md) lists the statuses under Branch List. The findings command lists those commits for a release, and the design findings that the release's database design audit and design comparison kept. Each has a disposition, and a last line says whether the release may ship.

The assign command records a finding's owner and due date. A finding that is open after its due date reads `overdue`. The kit counts the days up to the audit's `As of` time, which is the time of the oldest among the latest loads the audit reads, so run the loads to bring that day up to today.

The accept command records that a named person accepted a finding, with the reason. The chief engineer makes that decision, and the lead records it. An accepted finding does not stop the release.

The kit works out the commit findings from the audit each time. It reads the design findings that the last design audit and design comparison of each database kept for the release. It stores the owner, the due date, and the acceptance of each.

When a finding's cause is fixed, such as a change being approved, the next list shows the finding as `resolved` where it has an owner or an acceptance on record, with no edit by a person. A fixed finding with neither is off the list, and the record then does not show it was a finding. So the lead records the owner first, as [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md) shows in the step that assigns an owner.

The control command records the point from which the rule governs the integration branch: a day, the tag of a release audited before the kit was in use, or for a branch converted from Subversion its last converted commit. Commits before a day or an audited release read `before control`, and commits a converted commit reaches read `converted`, and both pass the branch check and the release audit. Each form takes the part of the program's CM plan that names the milestone. Without a day, the control command prints the branch's policy in effect, a line for each part, as [Reports](../Reference/Reports.md) gives under Control Day.

The settle command records an acceptance of flagged commits on the integration branch: one commit, or the flagged commits of a run. An acceptance has an identifier, a classification, a justification, a cause, and a corrective action with its owner and due day. The lead proposes it, and the chief engineer's disposition approves, defers, disapproves, or closes it. While an approved or closed acceptance covers a commit, the commit reads `accepted` and passes the branch check, the gate, and each release audit, so it is no finding of a later release. A withdrawal keeps the record. The accept command, by contrast, settles a finding for the one release it names. Each release's findings list names the acceptances whose corrective action is open, so each is reviewed once a release.

The settle command also records a report period: an acceptance whose effectivity is a period ending on a day. Through that day, the gate reports a flagged commit and the build goes on, and after it the gate stops as before. The deployment gate stops in any period.

The close command closes a release whose audit is decided, as the team's internal baseline. The commits its commit reaches read `closed` where their own status does not pass, so the gate judges only the commits after it. The findings accepted at the audit become one acceptance. A build checks that the closed release's commit is still on the branch and that its tag still marks it.

The measures command counts how a release's commits arrived, how quickly flagged commits were settled, and whether the same departures recur, as [Reports](../Reference/Reports.md) gives under Governance Measures. With `--trend` it counts the flagged commits and findings across releases. The kit keeps when it first judged each commit flagged, and when it first read it passing after that.

The decisions command writes the branch's decisions and each release's findings to a file, whose entries [Reports](../Reference/Reports.md) gives under Decisions File. A build makes a store of its own, so the gate in a build reads those decisions from that file, committed at the top of the repository as `cm-decisions.json`. The gate fails closed: it stops on a file it refuses, an accepted commit whose acceptance the file does not give as approved, a report period not approved, and a closed release whose commit left the branch or whose tag moved.

The approvals command lists the approvals the store has from the other modules, newest first. It shows who approved a change or a service change. It shows who approved a transfer or a document revision, who accepted a finding, and who approved each acceptance, by its identifier.

The control, settle, and close commands write records for the `code` section's integration branch alone, and the settled, measures, and decisions commands read that branch alone. The findings, assign, and accept commands work out a release's commit findings from the release audit, which judges the release on the integration branch of the repository its tag is in. [Settings File](../Reference/Settings-File.md) says under Code Repositories Section how the kit judges a further repository's commits and how the chief engineer accepts them, and lists the repositories each command reads.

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
