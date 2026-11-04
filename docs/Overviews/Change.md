# Change

Change ties a commit on the integration branch to the change it was made for, and says whether that change is approved. The configuration management lead or an analyst runs it before integration testing, and the integration test leader reads the result. [Traceability](Traceability.md) follows a change from the customer's request to a build.

## Behavior

Change reads what Record loaded and applies one rule. The rule starts at a commit and finds the completed pull request that brought it to the integration branch, as Commit gives. From the work items that pull request links it finds the change, as Unit Of Change gives, and reads whether that change is approved, as Change Approval gives.

The rule reads links and states, which the server records. It reads no commit message, pull request title, or branch name, since a person types those freely.

### List Command

The list command prints one row for a commit. The row shows the pull request, the change, the change's state, the approver, the time of the approval, and a status. [Reports](../Reference/Reports.md) explains the statuses under Branch List, and says which of them pass. The command exits 1 when a row has a status that does not pass, so a script can stop on it.

### Show Command

The show command prints one change with the pull requests tied to it, their votes, and their commits.

## Unit Of Change

A change is the unit of work the product owner approves and a commit is made for. On the server a change is a Feature, or a Bug with no parent. A User Story, a Task, or a Bug under a Feature is work on that Feature, and the Feature is the change.

The kit finds the change of a work item by reading its parent, then that parent's parent, until it reaches a Feature or a Bug with no parent. A project whose changes are another type of work item, such as Change Request, names it in the settings file's `change_types` line, and the kit stops at that type as it stops at a Feature.

A customer change request becomes a change when Intake creates its Feature. A problem the team finds itself is filed as a Bug. With no parent, that Bug is the change.

## Change Approval

The product owner approves a change by moving its Feature or Bug into the approved state on the server. The settings file names that state on its `approved_state` line, and its default is `Approved`. The server records who moved the work item and when, and Record's work item load writes the move as a work item state row. Intake's list shows it beside the change request, and the rule and the gate read it.

This approval is the team's decision that the change is ready to work, usually once the team has refined it in its backlog. It is not the customer's approval. The customer's board approves a change request before the customer's tracker exports it, so a change request that reaches Intake is approved already, and the product owner's approval comes after it. For a change the team makes itself, such as a Bug or a database change, the product owner's approval is the only one.

A change is approved from the time the product owner moves it into the approved state. The approval stands, with the name and the time of the approval, while the change moves on to the states that follow, such as one that says work has started or one that says it is closed. It ends when the change is sent back to the state it started in, or moved to a state the `withdrawn_states` line of the settings file names. A change approved again after that has the later approval.

The kit reports the person who made the move. To have it check the person too, list the people who may approve on the `approvers` line of the settings file. A move by another person then does not count, and the change's commits read `unapproved`.

## Pull Request Votes

A reviewer approves a pull request by voting on it. Record's code load writes a pull request vote row for a reviewer, with the vote and whether the reviewer was required. `cm change show` prints the votes of the pull requests tied to a change, so a person can read who reviewed the work.

The team lead group and the project lead group are required reviewers on a pull request into the integration branch, and their approval is the unit test audit. With the reviewer policy that [Server Requirements](../Reference/Server-Requirements.md) gives, a push to the pull request's source branch, a merge from the integration branch included, resets their votes, and they approve again. Without it the votes stay in place.

The server's branch policies decide whether a pull request has the approvals it needs to complete. The kit leaves that decision to the server and reads its outcome. A person with the permission can complete a pull request with the policies bypassed. Where an approved change is behind such a pull request, its commits read `authorized`. Where none is, they read `bypassed`, and the branch check, the gate, and the release audit stop on them. A bypass of the branch policies is no approval of the change.

## Commit

A commit belongs to a change through its pull request. A developer opens a pull request and links it to the work item the work was done under. The developer who created the pull request completes it into the integration branch as a squash, which puts one new commit on the branch. The kit asks the server which commits the completion put on the branch, and ties each of them to that pull request.

The link is the one thing a developer has to get right. The pull request build adds it for a pull request whose source branch is named by the change's id. [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) gives the developer's steps.

A commit pushed straight to the integration branch has no pull request, so it belongs to no change. The branch check and the gate report it as `unauthorized`.

## Control Point

A branch comes under the rule at a control point the chief engineer decides, and commits older than it pass. Governance records the control point, and the record names the part of the program's configuration management plan that sets the milestone. [Record The Control Change](../Tasks/Record-The-Control-Change.md) gives the steps.

### Control Day

The control day is the day the first pull request's commits reached the branch. Commits made before that day, such as the one that started the repository, are older than the rule. Once the day is recorded, the kit reports those commits as `before control` and lets them pass, and judges the first pull request's commits and each later commit by the rule.

### Audited Release

A branch that had a release audited before the kit was in use comes under the rule from that release's tag. The commits the tag reaches read `before control` and pass.

### Converted Commit

A branch whose history was converted from Subversion comes under the rule from its last converted commit, which the conversion printed when it pushed the branch. The commits it reaches read `converted` and pass, and each commit made after it is judged by the rule.

## Accepted Commit

A flagged commit stays in the branch's history, and a later pull request does not change its status. The chief engineer can accept such a commit as it is. The configuration management lead records the acceptance with the engineer's name and reason, and the kit then reports the commit as `accepted` and lets it pass. [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md) gives the steps.

## Recorded Decisions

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

## Commands

| Command | Result |
| --- | --- |
| `cm change list` | Prints the integration branch's commits with the status of each. With `--repository <repository>`, prints the named repository's integration branch |
| `cm change show <change-id>` | Prints one change with its pull requests, votes, and commits |

The steps are on [Check A Branch Before Integration Testing](../Tasks/Check-A-Branch-Before-Integration-Testing.md).

## Records

Change reads Record's work items, states, commits, and pull requests, and prints its result. It writes no record of its own, so the store is the same after a Change command as before it. [Exchanges](../Reference/Exchanges.md) says who takes the branch check.
