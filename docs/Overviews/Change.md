# Change

Change ties a commit on the integration branch to the change it was made for, and says whether that change is approved. The configuration management lead or an analyst runs it before integration testing, and the integration test leader reads the result. [Changes](../Concepts/Changes.md) explains the idea behind it.

## Behavior

Change reads what Record loaded and applies one rule.

The rule starts at a commit and finds the completed pull request that brought it to the integration branch. It reads the work items that pull request links. From a linked work item it walks up the parents until it reaches a Feature, or a Bug with no parent. That Feature or Bug is the commit's change. The change is approved when it has been moved into the approved state the settings file names and has not since been sent back to the state it started in or moved to a withdrawn state.

The rule reads links and states, which the server records. It reads no commit message, pull request title, or branch name, since a person types those freely.

The list command prints one row for a commit. The row shows the pull request, the change, the change's state, the approver, the time of the approval, and a status. [Reports](../Reference/Reports.md) explains the statuses under Branch List, and says which of them pass. The command exits 1 when a row has a status that does not pass, so a script can stop on it.

The show command prints one change with the pull requests tied to it, their votes, and their commits.

## Commands

| Command | Result |
| --- | --- |
| `cm change list` | Prints the integration branch's commits with the status of each. With `--repository <repository>`, prints the named repository's integration branch |
| `cm change show <change-id>` | Prints one change with its pull requests, votes, and commits |

The steps are on [Check A Branch Before Integration Testing](../Tasks/Check-A-Branch-Before-Integration-Testing.md).

## Records

Change reads Record's work items, states, commits, and pull requests, and prints its result. It writes no record of its own, so the store is the same after a Change command as before it. [Exchanges](../Reference/Exchanges.md) says who takes the branch check.
