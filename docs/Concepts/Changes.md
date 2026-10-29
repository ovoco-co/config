# Changes

A change is the unit of work the product owner approves and a commit is made for. This page says what counts as a change, when it is approved, and how a commit belongs to one. It assumes you know work items and pull requests in Azure DevOps Server. [Traceability](Traceability.md) follows a change from the customer's request to a build.

## Change

On the server a change is a Feature, or a Bug with no parent. A User Story, a Task, or a Bug under a Feature is work on that Feature, and the Feature is the change.

The kit finds the change of a work item by reading its parent, then that parent's parent, until it reaches a Feature or a Bug with no parent. A project whose changes are another type of work item, such as Change Request, names it in the settings file's `change_types` line, and the kit stops at that type as it stops at a Feature.

A customer change request becomes a change when Intake creates its Feature. A problem the team finds itself is filed as a Bug. With no parent, that Bug is the change.

## Approval

The product owner approves a change by moving it into the approved state on the server. The settings file names that state, and its default is `Approved`. The server records who moved the work item and when, and the kit reads both from the work item's history. The move says the change is ready to work. A change request from the customer was approved by the customer's board before it arrived, and [Approvals](Approvals.md) explains the two approvals under Change Approval.

A change is approved from the time the product owner moves it into the approved state. The approval stands while the change moves on to the states that follow, such as one that says work has started or one that says it is closed. It ends when the change is sent back to the state it started in, or moved to a state the `withdrawn_states` line of the settings file names. A change approved again after that has the later approval.

Where the settings file has an `approvers` line, a move into the approved state counts only when a person on that line made it. [Approvals](Approvals.md) says more.

## Commit

A commit belongs to a change through its pull request. The steps below show how the kit gets from one to the other.

1. A developer opens a pull request and links it to the work item the work was done under.
2. The developer who created the pull request completes it into the integration branch as a squash, which puts one new commit on the branch.
3. The kit asks the server which commits the completion put on the branch, and ties each of them to that pull request.
4. The kit reads the pull request's linked work item and walks up its parents to the change.

The link is the one thing a developer has to get right. The pull request build adds it for a pull request whose source branch is named by the change's id. [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) gives the developer's steps.

A commit pushed straight to the integration branch has no pull request, so it belongs to no change. The branch check and the gate report it as `unauthorized`.

## Control Day

A branch comes under the rule on a day the chief engineer decides, which is the day the first pull request's commits reached the branch. Commits made before that day, such as the one that started the repository, are older than the rule. Once the day is recorded, the kit reports those commits as `before control` and lets them pass, and judges the first pull request's commits and each later commit by the rule. [Record The Control Change](../Tasks/Record-The-Control-Change.md) gives the steps.

A branch whose history was converted from Subversion comes under the rule from a commit in place of a day. That commit is the branch's last converted commit, which the conversion printed when it pushed the branch. The commits it reaches read `converted` and pass, and each commit made after it is judged by the rule.

## Accepted Commit

A flagged commit stays in the branch's history, and a later pull request does not change its status. The chief engineer can accept such a commit as it is. The configuration management lead records the acceptance with the engineer's name and reason, and the kit then reports the commit as `accepted` and lets it pass. [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md) gives the steps.
