# Approvals

An approval is a decision with a named person behind it. This page says which approvals the kit reads, who gives them, and what the kit does with them. The approval of a change and the votes on a pull request are recorded on the server, and the page covers them first. The decisions a person records with a kit command come after.

## Change Approval

The product owner approves a change by moving its Feature or Bug to the approved state on the server. The server records who moved it and when.

This approval is the team's decision that the change is ready to work, usually once the team has refined it in its backlog. It is not the customer's approval. The customer's board approves a change request before the customer's tracker exports it, so a change request that reaches Intake is approved already, and the product owner's approval comes after it. For a change the team makes itself, such as a Bug or a database change, the product owner's approval is the only one.

Record's work item load writes that move as a work item state row. Intake's list shows it beside the change request. Change's rule and the gate use it to decide whether a commit is authorized.

A change is approved from the time the product owner moves it into the approved state. The approval stands while the change moves on to the states that follow, such as one that says work has started or one that says it is closed. It ends when the change is sent back to the state it started in, or moved to a state the `withdrawn_states` line of the settings file names. A change approved again after that has the later approval. So a Feature that is active or closed still reads as approved, with the name and the time of the approval.

The kit reports the person who made the move. To have it check the person too, list the people who may approve on the `approvers` line of the settings file. A move by another person then does not count, and the change's commits read `unapproved`. `cm governance approvals` shows, for each change that stands approved, who made its latest move into the approved state, whether or not the person is on the line.

The settings file names the approved state on its `approved_state` line. A process that gives that state another name changes that one line.

## Pull Request Votes

A reviewer approves a pull request by voting on it. Record's code load writes a pull request vote row for a reviewer, with the vote and whether the reviewer was required. `cm change show` prints the votes of the pull requests tied to a change, so a person can read who reviewed the work.

The team lead group and the project lead group are required reviewers on a pull request into the integration branch, and their approval is the unit test audit. With the reviewer policy that [Server Requirements](../Reference/Server-Requirements.md) gives, a push to the pull request's source branch, a merge from the integration branch included, resets their votes, and they approve again. Without it the votes stay in place. The server's branch policies decide whether a pull request has the approvals it needs to complete. The kit leaves that decision to the server and reads its outcome. A person with the permission can complete a pull request with the policies bypassed. Where an approved change is behind such a pull request, its commits read `authorized`. Where none is, they read `bypassed`, and the branch check, the gate, and the release audit stop on them. A bypass of the branch policies is no approval of the change.

## Recorded Decisions

The other decisions the kit keeps are in this table. A person records each with the name of the person who decided. The kit keeps the name and the time, so the record answers who allowed a thing.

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

`cm governance approvals` lists the approvals of changes, service changes, transfers, and document revisions, the acceptances of findings and of commits on the branch, and the baselines confirmed, newest first. `cm release status` shows a release's scan exception, its baseline confirmation, and its promotion decision.
