# Branch And Open A Pull Request That Traces

Do your work so the kit can tie your commits to the change they were made for. A developer does this for each Story, Task, or Bug they work. You run no kit command. The kit reads one thing you leave on the server, which is the link from your pull request to your work item. Your branch's name, your commit messages, and the pull request's title are yours to word. [Change](../Overviews/Change.md) explains what the kit does with the link.

## Prerequisites

- A clone of the repository, and Git on your computer. A credential for the push, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git.
- `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository. [Server Requirements](../Reference/Server-Requirements.md) lists them under Permissions.
- The id of the work item you are working, which is the number beside its title on the server. It can be a Story, a Task, or a Bug under a Feature, or the Feature itself, or a Bug with no parent. Where your piece of work has no work item yet, add a Story under its Feature, as Add A Story Under The Feature gives.

## Steps

### Add A Story Under The Feature

Where your piece of work has no work item on the server yet, add a User Story for it under the Feature it is work on. Where you have the work item's id, go on to Check The Change Above Your Work Item.

On the server, open the Feature. In its Related Work group, select Add link, then New item. Choose `User Story` as the work item type and `Child` as the link type, and give the Story a title that says the piece of work. Select OK, then save the Story.

The Story's page shows its id beside its title. Use the Story's id as the work item's id from here on. The Story is work on the Feature, and the Feature stays the change, so the Story needs no approval of its own.

### Check The Change Above Your Work Item

On the server, open your work item and look at the change above it. Open Boards, then Work items, type the work item's id in the Search box at the top of the page, and press Enter. The server opens the work item. The change is the Feature your work item is under, or the work item itself when it is a Feature or a Bug with no parent. The work item's page has a group named Related Work, and the line under `Parent` there is the work item above yours. Select that line to open the parent, and go up the same way until you reach the Feature.

Check that the product owner has approved the change. The `State` box at the top of the change's page has its state. An approved change can be in the approved state or in a later one, such as a state that says work has started. Your team names the approved state. The settings file gives it on the `approved_state` line of its `work_tracking` section, shown here with `<approved-state>` for the name.

```toml
[work_tracking]
approved_state = "<approved-state>"
```

A copy of the manual that was filled with your values shows the line a second time, under `With your values:`, with the state's name in it. Where your copy has the line once, ask the configuration management lead, who keeps the settings file. A settings file without the line means the state is named `Approved`.

The History tab, which is the clock symbol beside the Details tab, shows the approval itself. Its list has a line that reads `changed state from`, then the earlier state, `to`, and the approved state, with the name of the person who made the move before it and the time beside it.

Work on a change that is still to be approved can be reviewed and merged. The branch check then lists its commits as `unapproved`, and a build that runs the gate on that merge stops, until the product owner approves the change.

### Fetch The Branches

Fetch the branches from the server.

PowerShell:

```powershell
git fetch origin
```

Bash:

```bash
git fetch origin
```

The command prints the branches it fetched, or no line when your clone has them. A repository can keep large files in Git Large File Storage, and the checkout under Make Your Branch can then wait with no prompt. [Developer Guide](../Overviews/Developer-Guide.md) shows under Large File Setting how to tell, and gives the setting to make first.

### Make Your Branch

Make your branch from the integration branch. `<branch>` is a name you choose, and `<integration-branch>` is the branch pull requests complete into. A copy of the manual that was filled with your values shows the command a second time with the integration branch's name in it. Where your copy shows it once, [Developer Guide](../Overviews/Developer-Guide.md) says under Branch Checkout where to read the name.

PowerShell:

```powershell
git checkout -b <branch> origin/<integration-branch>
```

Bash:

```bash
git checkout -b <branch> origin/<integration-branch>
```

Git prints that the branch is set up to track `origin/<integration-branch>`, and `Switched to a new branch` with the branch's name.

### Commit The Work

Do the work and commit it. [Write The ATC Files For A Change](Write-The-ATC-Files-For-A-Change.md) gives the files a change needs and the commit, and says under Prerequisites how you fill the change's requirement field.

### Push The Branch

Push the branch. First check that `git log -1` prints your commit. The server accepts a push of a branch with no commit of its own, and a pull request completed from such a branch has no commit for the kit to tie to the change, so each later unit test audit reads it `no change linked`.

PowerShell:

```powershell
git push -u origin <branch>
```

Bash:

```bash
git push -u origin <branch>
```

Git prints `* [new branch]` and the branch's name. Where it prints `! [remote rejected]` and `TF402455`, the server refused the push, and the Failures table has the row. A line that reads `Locking support detected on remote` is advice from Git Large File Storage and no fault, and [Server Connection Faults](../Reference/Server-Connection-Faults.md) has its row under Git.

### Start The Pull Request

On the server, open the repository's Pull requests page and select New pull request. Choose your branch as the source and the integration branch as the target. The kit reads the pull requests into the integration branch and no others, so a review done on a pull request into another branch does not show in its reports.

### Link The Work Item

In the form's `Work items to link` box, type your work item's id and select the work item when the server lists it. Then select Create.

### Fill The Definition Of Done

Fill the definition of done in the pull request's description. The server put it there from the repository's template. A pull request opened another way than the server's form starts with no template text, as [Add The Pull Request Templates](Add-The-Pull-Request-Templates.md) says, so paste the template's items into the description first.

Check each item that is true, and write the unit test evidence item with your values in place of the angle brackets. On a pull request from the feature branch, the item on the linked work item is true once the build's link step has added the link, so check that item after the build passes. The server accepts a description of 4000 characters at most, and the Failures table has its message, so keep the long account of what you changed for the commit messages.

| In the template | Your value |
| --- | --- |
| `<file>` | The unit test plan's file |
| `<person>` | Who ran the plan |
| `<YYYY-MM-DD>` | The day it ran |
| `<outcome>` | Its result, such as `pass` |

```text
- [x] Unit test evidence: plan tests/RouteFilterTests.cs, run by Pat Lee on 2026-10-24, pass
```

The unit test audit, which the configuration management lead runs, reads each item. An item left unchecked reads `definition of done items open`. An evidence item left out, or checked with a value still in angle brackets, reads `unit test evidence missing`.

Where you wrote the test and no run of it exists yet, because the build has no step that runs the tests and your computer has no tool that runs them, write the item with the plan's file, then `not run` and the reason in place of the person, the day, and the outcome, and leave it unchecked.

```text
- [ ] Unit test evidence: plan tests/RouteFilterTests.cs, not run, the build has no step that runs the tests
```

Where the change has no code to test and no run that proves it, such as a pipeline or configuration file, write `not applicable` and what the change is in place of the plan and the run, and leave the item unchecked in the same way. A change with a proving run and no unit test, such as a requirement file that `pre_build` checked, names the files the run checked as the plan and the run's exit code as the outcome, and checks the item, as its own task page gives.

The reviewer reads the reason in the item. The unit test audit reads such a pull request as `definition of done items open` and `unit test evidence missing`, since no checked item gives the evidence. When the configuration management lead asks about either, give the same reason.

### Wait For The Build

Wait for the pull request's build. Its step named `Link the pull request to its change` follows your link up to the change and passes.

### Ask For The Review

Ask for the review. First merge the integration branch into your branch and push, as [Developer Guide](../Overviews/Developer-Guide.md) gives under Integration Branch Changes, and then check the item of the definition of done on that merge, since the votes follow your last push. Then tell the team lead and the project lead that the pull request waits for their votes. The server lists it for the members of each reviewer group and names a group and no person.

### Complete The Pull Request

When the team lead and a project lead have approved and the build has passed, complete the pull request as a squash. Select `Complete`, select `Squash changes when merging` in the dialog, and complete the merge. Where the branch's Limit merge types policy allows Squash alone, the `Require a merge strategy` row reads rejected until you choose `Squash changes when merging` in that dialog, and then clears. It is no fault.

## Check

The pull request's Overview page shows your work item under Work items. The build's link step prints a line like this one, where `<id>` is the pull request's id, `<work-item>` is your work item, and `<change-id>` is the Feature or Bug above it.

```text
Pull request <id> is linked to <work-item> by hand; its change is <change-id>
```

For a pull request from the feature branch, which Feature Branch below describes, the step adds the link itself. It prints the first of these lines on the build that adds the link, and the second on a later build, where the link is there already.

```text
Pull request <id> linked to <work-item> (Feature)
Pull request <id> is linked to <work-item> already
```

The second line also shows on the first build where another pipeline on the branch added the link before the kit's step ran. The link is there, and the line reports no fault.

After the pull request is completed, the branch check lists your commits with the change's id and the status `authorized`, as long as the change is approved.

## Feature Branch

A Feature made from a customer change request has a branch on the server already, named by the Feature's id. A pull request from that branch needs no link from you, since the build's link step adds the link to the Feature. `<change-id>` is the Feature's id. A push to the feature branch can be refused with `TF402455` where a blocking policy covers every branch of the repository, and the Failures table has the row.

PowerShell:

```powershell
git checkout <change-id>
```

Bash:

```bash
git checkout <change-id>
```

Git prints `Switched to a new branch`, then the id, and `set up to track`, then `origin/` and the id. Where the clone has the branch already, it prints `Switched to branch`, then the id.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `TF402455: Pushes to this branch are not permitted; you must use a pull request to update this branch.`, at the push | A blocking branch policy, such as a build policy whose scope is every branch of the repository, covers the branch you pushed to. The server refuses a push to a branch under such a policy, and accepts a push that makes a new branch | Tell the project administrator, who narrows the policy to the integration branch. Until then, push your commits as a new branch of your own. Open a pull request from it into the feature branch and complete that. Then open the pull request into the integration branch from the feature branch |
| `Branch <name> names no work item` | The pull request has no link to a work item under a change | Add the link, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows, then select Re-queue beside the build on the pull request |
| `<id> is a <type>; its change is <change-id>; link the pull request by hand` | The source branch is named by the id of a Story, a Task, or a Bug under a Feature, and the pull request has no link | Add the link by hand, then select Re-queue beside the build |
| `refused the credential (401)` | The pipeline's token has expired. Each pull request's build fails until it is replaced | Tell the pipeline engineer |
| The build waits and does not start | The build agent is offline | Tell the pipeline engineer |
| `A description for a pull request must not be longer than 4000 characters.`, when the pull request is created or its description saved | The description is over the server's limit | Shorten it. Keep the definition of done and the unit test evidence item, and put the long account of the change in the commit messages |
