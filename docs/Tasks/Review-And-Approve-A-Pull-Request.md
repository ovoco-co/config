# Review And Approve A Pull Request

Review a pull request into the integration branch and give a vote the kit counts. A reviewer does this for each pull request the team asks them to read. The team lead and a project lead do it for each pull request into the integration branch, since their two approvals are the unit test audit. You run no kit command. The kit reads who voted, how, and when, and the configuration management lead reads the result in [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md). [Role Guide](../Overviews/Role-Guide.md) says what reaches each of the three roles.

## Prerequisites

- `Contribute to pull requests` on the repository, which lets you vote. [Server Requirements](../Reference/Server-Requirements.md) lists it under Permissions.
- An account other than the one that opened the pull request and the one that pushed its last commit. The server records those votes and counts them for no policy. On a merge back, the last push is the completion of the hotfix, so the person who completed it does not approve the merge back.
- For the DBA group's approval of a database script, membership of the group the settings file's `policies.required_reviewers` section names. The pull request's Reviewers list shows the group as required where the change has a file under the policy's path.
- The pull request's Files page, which shows the change without a clone. `git diff` against the integration branch in a clone that has fetched the branch shows the same. Where the repository runs ATC and you run its check of the trace comments yourself, a clone at the pull request's branch and `atc-lab`, as [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) gives. Without them, the build's `atc/quality-gates` status on the Overview page is the check.
- For the team lead's approval or a project lead's, membership of the group the settings file names on the `team_lead_group` or `project_lead_group` line of its `code` section. The groups are `Team Leads` and `Project Leads` unless the lines name others, and the server writes a group as `[<project>]\Team Leads`. The project administrator adds you to the group. A vote from an account outside the group counts as a reviewer's, and not as the lead's. Each group needs a voter other than the author among its members. A member of both groups gives one vote, which the server counts for both, and the unit test audit then names that person as team lead and project lead.

## Steps

### Check The Linked Work Item

Open the pull request on the server, on its Overview page. Under Work items, check that the linked work item is the one the work was done under. The kit follows that link to the change, so a link to work under another Feature ties the commits to the wrong approval.

### Read The Definition Of Done

Read the definition of done in the description. Each item is checked, and the unit test evidence item is filled with no angle brackets left, in this form.

```text
- [x] Unit test evidence: plan tests/RouteFilterTests.cs, run by Pat Lee on 2026-10-24, pass
```

Where an item is open, or the evidence item still has a value in angle brackets, ask the developer to fill it before you vote. The unit test audit reads each open item as `definition of done items open`, and an evidence item left unfilled as `unit test evidence missing`.

An evidence item left unchecked, with the plan's file, then `not run` and the reason, is the developer's answer where no run of the test exists yet. The same item with `not applicable` and the reason answers for a change with no code to test, such as a pipeline file. [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives both forms under Fill The Definition Of Done. Read the reason. Where it stands, say so in a comment, with what you read in place of the run, and vote. The audit reads the item as `definition of done items open`, and the developer gives the configuration management lead the same reason.

The item on the integration branch merge is true once the developer has merged the integration branch into the branch and pushed the merge, and that push comes before your vote, as [Developer Guide](../Overviews/Developer-Guide.md) gives under Integration Branch Changes.

### Check The Work

On the Files page, check the work. The change does what the work item asks. The unit tests are in the pull request and cover the change. The trace comments name the right requirement, and the ATC files are there, where you run ATC. [Trace Comments](../Reference/Trace-Comments.md) lists under Reviewer Checks the mistakes ATC accepts and a reviewer looks for. Where the evidence item says the test is written and not run, read the test as the plan, and check that its cases are the ones the requirement names.

A pull request with no code is read against its own page.

| The pull request changes | What you read it against |
| --- | --- |
| A database script | The items of the Feature's description, as [Make A Database Change](Make-A-Database-Change.md) gives where you open the pull request. Its evidence item is the script's proving run |
| A requirement file | Its lines, as [ATC Artifacts](../Reference/ATC-Artifacts.md) shows them under Requirements, and its safety and security lines against the description's account of who answered them |
| A pipeline file | The steps [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) gives |

### Check The Build

On the Overview page, check that the pull request's build passed. Where it failed, do not vote. The developer follows the Failures of [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) and queues the build again. The build you read can be older than the last push and still count. A push that leaves the merge result as it was, which a merge of the integration branch into the branch often does, starts no build, and the server keeps the last build as current.

### Write The Findings

Write each finding as a comment on the pull request. Where the change does not do what the work item asks, a trace comment names the wrong requirement, or the build failed, wait for the developer's answer or fix before you vote. A finding the developer can act on after the merge, such as the wording of a test case, goes as a comment with Approve with suggestions, under Vote. A push after your vote means a new review, as Vote says.

### Vote

Vote. Select Approve, or Approve with suggestions where you have comments the developer can act on after the merge. The kit counts those two votes as approvals and no other. Wait for author and Reject are not approvals. Give your vote after the developer's last push, which is the merge of the integration branch into the branch. A vote given before a later push does not cover that push's changes, and the unit test audit reads it as `approval before the last push`.

## Check

The pull request's Overview page shows your vote beside your name, and the branch's required reviewer policy reads as met. After the pull request completes and the configuration management lead runs the loads, the unit test audit's `Approvers` column names you, with `team lead` or `project lead` in brackets where your vote counted for the group.

## Failures

| Finding of the unit test audit | Cause | Fix |
| --- | --- | --- |
| `team lead approval missing`, or `project lead approval missing` | No vote from a member of the group approved the pull request, the voter opened the pull request, or the group's name on the server is not the one the settings file names | A member of the group reads the merged work, and the configuration management lead notes it, as [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) gives under Completed Without Review. Where you are in the group and your vote did not count, have the configuration management lead check the group's name in the settings file |
| `approval before the last push` | The developer pushed after you approved | Read the changes of the last push, and have the lead note it |
| `self-approved`, or `no approval` | The one approval is the developer's own, or no reviewer approved | Another person reads the merged work, and the lead notes it |
| `definition of done items open` | An item in the description was left unchecked | Ask the developer why, and have the lead note it |
| `unit test evidence missing` | The evidence item was not filled, or was checked with a value still in angle brackets | Ask the developer for the unit test plan and its run, and have the lead note it |
| Your vote is not offered, or the server refuses it | You lack `Contribute to pull requests` on the repository | Have the project administrator give it |
| Your vote counts for no group, and you are in the group | You voted before the project administrator added you to the group. The server records the groups a vote counts for when the vote is given | Select `Reset feedback` in the vote menu and vote again. A push after your vote resets it for you, and the fresh vote counts for your groups |
