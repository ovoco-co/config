# Run The Unit Test Audit

The unit test audit checks the approval of each pull request into the integration branch by the team lead and a project lead, whom the server adds as required reviewers. List each completed pull request into the integration branch with its review, so a person can see whether the team lead and a project lead approved it after its last push, whether its definition of done is complete with its unit test evidence, and whether it is linked to one change. Where you run ATC, the list also shows the result of each pull request's latest ATC run. ATC is the traceability tool your builds run. The configuration management lead or an analyst does this before integration testing. [Pipeline](../Overviews/Pipeline.md) describes the module.

The audit reads the pull requests and ATC's run records. It reads no test and no test file, whatever its name suggests. It tells you these things about a completed pull request.

- The person who completed it, the count of other people who approved it, and each approver with the role their vote counted for.
- A team lead's or a project lead's approval given before the last push.
- The definition of done in its description: an item still open, and the checked item that gives the unit test evidence.
- The change its linked work items lead to, and each change where they lead to more than one.
- The result of the build job that ran ATC on it, where you run ATC.

It leaves these questions to other places.

| Question | Where the answer is |
| --- | --- |
| Which tests verify each requirement, and what was each test's latest result? | The test trace, which [Produce The Trace Reports Of A Release](Produce-The-Trace-Reports-Of-A-Release.md) prints for a release |
| Does a build that passed ATC have a passing test for each requirement? | [ATC](../Concepts/ATC.md) says under Run Result why `passed` does not mean that |
| Is there a unit test for each changed file? | The kit has no command for it. [Questions](../Reference/Questions.md) lists it under Questions With No Command. The audit reads the unit test evidence the team lead and a project lead approve, in the pull request's definition of done |

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section.
- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names, for the loads in the first step. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable.
- For the `ATC` column, the `atc` section in the settings file and ATC's runs collected into the store. [Use ATC With The Kit](Use-ATC-With-The-Kit.md) gives the steps.
- The team lead group and the project lead group as required reviewers on the integration branch, and the repository's pull request templates with their definition of done, as [Add The Pull Request Templates](Add-The-Pull-Request-Templates.md) shows. Where the groups have other names than `Team Leads` and `Project Leads`, the settings file's `code` section names them, as [Settings File](../Reference/Settings-File.md) gives.

## Steps

1. Load the work items, then the commits and the pull requests. [Load The Work Items](Load-The-Work-Items.md) gives the first load, and [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) gives the second in its step that loads the commits on the integration branch. Where both ran in this session already, the step is done. The `Read` line of the code load reads like `Read: commit 13, pull_request 4`, and the `pull_request` figure counts the pull requests into the integration branch, active, completed, and abandoned together. [Record Store](../Concepts/Record-Store.md) gives the loads in one sequence under Record Update.

2. Run the audit.

   PowerShell:

   ```powershell
   cm pipeline audit
   ```

   Bash:

   ```bash
   cm pipeline audit
   ```

   The first line reads `As of`, then the time of the code load. The table has one row for a completed pull request into the integration branch, newest first. The last line gives the path of the CSV file the kit wrote.

   The table can have fewer rows than the `pull_request` figure of the code load, since an active or an abandoned pull request has no row. The difference is the count of those pull requests. To see them, open the repository's Pull requests page on the server and choose `Active`, then `Abandoned`. Where such a pull request links work under a change, `cm change show <change-id>` lists it under that change with its status. `<change-id>` is the change's work item id.

## Check

A pull request that was reviewed and linked has an empty `Finding` column. `cm pipeline audit` exits 0 when no row has a finding, and 1 otherwise.

| Finding | Meaning | Next action |
| --- | --- | --- |
| `policies bypassed` | The pull request was completed with the branch policies bypassed | Ask the person in the `Completed by` column why. The audit names any bypass, also where the change is approved and the branch list reads `authorized` |
| `no change linked` | The pull request links no work item that leads to a change, which is a work item of a type the `change_types` line names, a Feature where the file has no line, or a parentless Bug | Link it to work under a change, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows. Where the project keeps its changes as work items of another type, the configuration management lead names the type in the `change_types` line, as [Settings File](../Reference/Settings-File.md) says under Work Tracking Section |
| `self-approved` | The one approval is from the person who opened the pull request | Have another person review the merged work, as Completed Without Review says |
| `more than one change:`, then ids | Its linked work items lead to more than one change | Remove the links to work under the wrong change, then run both loads again. A pull request is for one change |
| `no approval` | The pull request was completed with no approving vote | Have another person review the merged work, as Completed Without Review says |
| `team lead approval missing` | No reviewer other than its author approved it with a vote that counted for the team lead group | Have the team lead read the merged work, as Completed Without Review says. Where a member of the group did approve, Votes That Count says why the vote did not count |
| `project lead approval missing` | The same, for the project lead group | Have a project lead read the merged work, as Completed Without Review says |
| `approval before the last push` | A lead approved, then a developer pushed to the pull request again, so the approval did not cover the last changes | Have that lead read the changes of the last push, and note it as Completed Without Review says |
| `definition of done items open` | The description's definition of done has an item not checked | Ask the person in the `Completed by` column why, and note it |
| `unit test evidence missing` | No checked item of the definition of done gives the unit test evidence. Where the evidence item is there and left open, such as one that reads `not run`, the row reads this finding beside `definition of done items open`, and the item's own words explain both. A description with no definition of done reads this finding and no other about the definition of done | Ask the developer for the unit test plan and its run, and note it |
| `ATC gates failed` | The pull request's latest ATC run failed, and the pull request was completed all the same. Shown where you run ATC | Ask the person in the `Completed by` column why |
| `no ATC run` | The store has no ATC run of the pull request | Collect the runs, as [Use ATC With The Kit](Use-ATC-With-The-Kit.md) shows. A pull request that brought no commit had no build, so no collect clears the finding on it. Write its entry as Completed Without Review says of such a pull request |

The `ATC` column has the result of the pull request's latest ATC run, which reads `passed`, `passed with issues`, or `failed`. It reads `none` where the store has no run of that pull request. The table has the column where the settings file has the `evidence_store` line of the `atc` section.

In that column, `passed` means the build job succeeded and the quality gates in the repository's ATC configuration passed. A build can pass its gates while a requirement has no passing test, as [ATC](../Concepts/ATC.md) explains under Run Result.

Under the table the audit prints `Not completed:` with the count of pull requests into the integration branch that are still active and the count that were abandoned, where there is one. Neither is in the table, since neither changed the branch.

A row lists every finding it has, in the order of the table above, joined by `; `. A pull request that links no change and also has no approval reads `no change linked; no approval`. Run the code load before the audit, as the first step says, so each row has the findings from `more than one change` to `unit test evidence missing`. [Reports](../Reference/Reports.md) says under Unit Test Audit where the load reads them from.

The audit reads each checked and each open item in the description, under the `Definition of Done` heading or elsewhere in it.

The `Approvers` column names the author too, where the author approved, with the groups the server counted the vote for. The `Approvals` count and the findings leave the author's approval out. So a row can read `Approvals 0` and name its author under `Approvers`.

## Votes That Count

A vote counts for a group only where the server recorded the group on the vote, which it does when the group is a reviewer on the pull request, as the required reviewers policy makes it. So a member's approval does not count on a pull request completed before the policy existed, or where the member was added as an individual reviewer, or where the group's name in the settings file differs from the server's. Such a row reads `team lead approval missing` or `project lead approval missing` although a member approved, and it stays in each later audit like a `no approval` row. Where the server has no group by the names the settings file gives, every row reads both findings, and `approval before the last push` does not appear.

## Completed Without Review

A row that reads `self-approved` or `no approval` is a pull request that is completed, and its work can be in a release. The server accepts no vote on a completed pull request. So the row stays in each later audit, and `cm pipeline audit` exits 1 on each run. The row is the record that the pull request was completed that way.

The kit records no review made after a pull request is completed, and it has no command that clears the row. The acceptances the kit records are for the commits the branch check and the release audit flag. [Approvals](../Concepts/Approvals.md) lists them under Recorded Decisions, and [Limits](../Concepts/Limits.md) names this limit under Records.

Ask the person in the `Completed by` column why the pull request was completed without the review. Have another person read the merged work. Then write a note of the review yourself, since the note is the one record of it. Where one person opens and completes every pull request, every row reads `self-approved` or `no approval`, and the audit exits 1 on each run until another person reviews the pull requests. The notes record the later readings and clear no row.

| In the note | Contents |
| --- | --- |
| The pull request | Its id, and the finding in its row |
| The reason | The person in the `Completed by` column, and why that person completed it without the review |
| The later review | The person who read the merged work, the day, and what that person found. Where the reading is still to come, as for a pull request completed before the kit, write `Reading pending` and the person you asked, and write the reading in its place when it comes |

Keep the note where you keep your controlled files, beside `settings.toml` and your sheets, in a file such as `review-notes.md`, one entry a pull request in this form. The second entry shows the form while the reading is pending.

```text
Pull request 324, self-approved. Completed by Pat Lee, since no second reviewer was on the team that week. Read by Kim Osei on 2026-10-25: the change does what Feature 662 asks, and the tests cover it.
Pull request 104, no approval. Completed by Pat Lee before the team used the kit, with one account on the team. Reading pending, asked of Kim Osei.
```

A pull request that brought no commit, such as one completed from a branch with no commit of its own, reads `no commit brought` in each later audit, and no other finding, since the server completed it with no merge commit and the integration branch stayed as it was. No load clears the finding. Write its entry in the same form, with the finding, who completed it, and why. In place of the later review, write which later pull request brought the work.

When a later audit exits 1, compare its rows that read `self-approved` or `no approval` with your notes. A row with a note is one you have dealt with, and a row without one is the work to do. An entry that reads `Reading pending` is work to do too, until the reading is written.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No code load has run; run cm record load code` | The code load has not run | Run the code load, as [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows in its step that loads the commits |
| `Settings file has no section pipeline` | The settings file has a `pipeline` section, and the kit knows no section of that name | Take the section out of `settings.toml`, as [Set Up The Settings File](Set-Up-The-Settings-File.md) gives under Failures |
| The table has no `ATC` column | The settings file lacks the `evidence_store` line of the `atc` section | Add the section, as [Use ATC With The Kit](Use-ATC-With-The-Kit.md) shows |
