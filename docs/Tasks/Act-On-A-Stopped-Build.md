# Act On A Stopped Build

Find out why the gate stopped a build, send the problem to the person who can fix it, and run the build again. The build engineer does this when a build fails at the step named `Stop the build when the change is not approved`. You run no kit command. [Change](../Overviews/Change.md) explains what the gate checks.

## Prerequisites

- The names of the pipelines that run the gate, from the pipeline engineer, who gives you each name when the pipeline gains the gate's step.
- `View builds` and `Queue builds` on the pipeline, which [Server Requirements](../Reference/Server-Requirements.md) lists under Permissions.

## Steps

### Open The Gate Step

Open the failed build on the server and select the step named `Stop the build when the change is not approved`.

The log ends with a table of one row, which is the commit the build was made from, and a line that starts with `Evidence:`. The row names the pull request that brought the commit, the change behind it, and the change's state. Its last column is the status. Where the log has the line `Flagged commits beneath it:`, the rows under it are earlier commits of the branch that stop the build.

### Send Each Row

Read the status of each row that does not read `authorized`, `before control`, `accepted`, or `converted`, and send the row to the person the table in the Check section names for it.

The first build after the kit comes to a branch flags each commit made before the kit's rule applied to the branch, and most of those rows read `unauthorized`. The configuration management lead clears them together by recording the control day, which is the day from which the rule governs the branch. Send the `unauthorized` rows of such a build to the lead together, as one request for the control day, and the `unlinked` and `bypassed` rows one by one.

### Queue The Pipeline Again

When that person has acted, queue the pipeline again on the integration branch, as Queue A Build Of A Commit says. A commit stays on the branch whatever is done later, so the builds of the branch stay stopped until its cause is fixed or the commit is accepted. For `unauthorized`, and for a commit whose change is not going to be approved, that means the chief engineer accepts the commit and the configuration management lead brings the decisions file to the branch.

The gate reads the server afresh in each build, so it sees the fix with no other action from you.

## Check

For `unapproved`, `bypassed`, and `unlinked`, the step passes in the new build once the cause is fixed, and the row in its log reads `authorized`. A queued build is made from the newest commit on the branch, which is the same commit when no pull request was completed in between.

| Status | Meaning | Person who acts | Action |
| --- | --- | --- | --- |
| `unapproved` | The commit's change has no approval that stands | The product owner | Approves the change on the server. Where the owner will not approve it, the commit goes to the chief engineer, who has the work reverted by a new pull request and accepts the commit, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) shows |
| `bypassed` | The commit's pull request was completed with the branch policies bypassed, and no approved change is behind it | The product owner, once the row names a change | Approves the change on the server. Where the row's `Change` column is empty, the developer who opened the pull request adds the link first, as in the row below. Where the owner will not approve the change, the commit goes to the chief engineer as in the row above |
| `unlinked` | The commit's pull request links no work item under a change | The developer who opened the pull request | Adds the link, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows. Where the pull request's work items have no Feature above them, there is no change to link yet. Send the row to the configuration management lead, who has the requirements developer make a Feature, as [Server Requirements](../Reference/Server-Requirements.md) says under Work Items |
| `unauthorized` | The commit was pushed to the integration branch without a pull request | The configuration management lead | Finds who pushed it and takes it to the chief engineer. Where the engineer accepts it, the lead records that, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) shows. For a commit older than the rule, the lead records the control day in its place, as [Record The Control Change](Record-The-Control-Change.md) shows, and brings the decisions file to the branch |

The gate judges the commit a build is made from and each commit of the integration branch beneath it. After a direct push, the pushed commit stays on the branch, so each later build stops on it, and the branch check and the release audit flag it, until it is accepted.

The gate reads the decisions file in the repository in each build. Under the table its log has the line `Decisions:` with the file, then a line for each part of the branch's policy in effect, as [Reports](../Reference/Reports.md) gives under Control Day. The evidence file kept with the build records the decisions too. Where the configuration management lead's branch check flags a commit the gate passed, compare those lines with `cm governance control` in the lead's workspace: the file in the repository and the lead's store disagree. The last row of the Failures table says what to do.

Inside an approved report period, a gate that meets a flagged commit prints `Reported, not stopped:` with the period's acceptance and end day, and the build goes on, as [Report For A Set Period](Report-For-A-Set-Period.md) gives. The row still names the commit's status, so act on it as the table above gives. After the end day, the gate prints that the period ended and stops the build.

Where the log has a line that starts `Closed release`, the gate stopped because the closed release's commit left the branch or its tag moved. Send it to the configuration management lead, as [Close An Audited Release](Close-An-Audited-Release.md) gives under Failures.

The build has an artifact named `cm-evidence`, with a file that records the commit, the status, and the time. It is kept for a stopped build too.

## Queue A Build Of A Commit

The configuration management lead asks you for a build of the integration branch at a commit when the store has no run of that commit, such as the commit a release's tag marks. Open Pipelines, select the pipeline, then Run pipeline. Under Branch/tag, select the integration branch. Open Advanced options in the same panel, paste the commit's id in the Commit box, and select Run. The build is made from that commit, on the integration branch. Tell the lead when the build has ended, so the lead can collect its runs.

Queue the build on the branch with the commit's id also where the commit has a tag. A build queued on the tag itself records its run under `refs/tags/<tag>`, and `cm release status <tag>` reads the runs of the commit on the integration branch alone, so its `ATC` row goes on reading `not run` after such a build.

Where a pull request completed and no build of the integration branch followed, queue one the same way at the merge commit, and tell the pipeline engineer that the pipeline's trigger started no build.

## Failures

| Message in the step's log | Cause | Fix |
| --- | --- | --- |
| `refused the credential (401)` | The pipeline's token has expired | Ask the pipeline engineer to put a new token in the pipeline's `cm-token` variable |
| `Commit <sha> is not on <integration-branch> in the store` | The build was made from another branch | Run the pipeline on the integration branch |
| `Could not reach`, then the address | The agent cannot reach the server | Ask the pipeline engineer to check the agent |
| `is not a decisions file for <integration-branch>` | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so an earlier version of the kit wrote it` | The `cm-decisions.json` in the repository was written by an earlier version of the kit | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as the folder of another project, or on another network | Ask the configuration management lead to write the file in the project's own folder and bring it to the branch |
| The step passes a commit that the lead's branch check flags | The repository's `cm-decisions.json` has a decision, such as a control day, that the lead's store lacks, and the gate reads the file in each build | Ask the configuration management lead to write the file again and bring it to the branch, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) shows |
