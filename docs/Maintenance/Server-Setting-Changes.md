# Server Setting Changes

Change a setting of the project on Azure DevOps Server after its setup, and check the change with the kit. A setting here is one the kit reads, such as a field of the process, a group, or a branch policy. The project administrator makes the change with the configuration management lead, who keeps the settings file and the evidence. [Server Project](../Configuration/Server-Project.md) is the first setup, and this page is each change after it.

The kit compares the server with the settings file. So a change starts in the settings file, and the kit then reads what the server lacks, adds it, and reads the server again.

## Before You Begin

- A Feature for the change, approved as the team approves a change.
- A terminal in cm-kit's workspace folder. See [Workspaces](../Installation/Workspaces.md).
- A token of your own account with the scopes Server Project names under Before You Begin, set in the terminal. A reading of the policies alone takes the scopes Code (Read), Build (Read), and Identity (Read).
- Membership of Project Administrators, and of Project Collection Administrators for a change to the process.

## Settings File

Write the change in `<workspace-folder>\settings.toml` first. The table gives the lines for each kind of change. [Settings File](../Reference/Settings-File.md) gives each line's values.

| Change | Lines of the settings file | Command that checks it |
| --- | --- | --- |
| A state or a field of a work item type | The `work_tracking` section, and the `intake.fields` section for a change request field | `cm project setup` |
| A group, or the group that approves changes | `approver_group`, `team_lead_group`, `project_lead_group`, and `tag_groups` | `cm project setup` |
| A repository | A table under `code.repositories`. See Added Repository on [Workspaces](../Installation/Workspaces.md). | Both commands |
| A branch policy on the integration branch | The `policies` section | `cm pipeline policies` |
| A required reviewer group | A `policies.required_reviewers` section | `cm pipeline policies` |
| A branch that takes pull requests alone | The repository's `protected_branches` and `release_branches` lines | `cm pipeline policies` |
| A pipeline's name | The repository's `build` line | `cm pipeline policies` |

The kit checks the settings that have a line in the settings file. Change any other setting on the server's page, and write what you changed on the Feature.

A group renamed on the server keeps its members and the policies that name it, since the server keeps the group's identity. The kit reads groups by name. After a rename, `cm project setup` reads the settings file's name `absent`, and its `--write` makes a group of that name. `cm pipeline policies` reads that name's policy `absent`, and the policy of the name the server shows `not stated`. Change the group's line in the settings file to the name the server shows. Then run either command with `--write`.

## Project Settings

### Reading

Read what the project lacks for the settings file as it stands. This run only reads the server.

PowerShell:

```powershell
cm project setup
```

Git Bash:

```bash
cm project setup
```

A row reads `absent` for each item the changed lines ask for and the server lacks. This example is a field and a tag group that two added lines name.

```text
Type     Item                  Result   Detail
Feature  Field Custom.Site     absent   the kit makes the text field Site

Groups
Group             Item                    Result   Detail
Release Managers  Group                   absent   the kit makes it
Release Managers  Member of Contributors  absent

Repository permissions
Repository    Holder            Permission  Result   Detail
<repository>  Release Managers  Read        absent   the kit gives it once the group is made
<repository>  Release Managers  Create tag  absent   the kit gives it once the group is made
```

The command exits 1 while a row reads `absent` or `different`. The first line names each project on the process, since a state or a field you add reaches each of them.

### Change

Add what is absent.

PowerShell:

```powershell
cm project setup --write
```

Git Bash:

```bash
cm project setup --write
```

Each row that read `absent` reads `added`. The permission rows of a group the kit made in this run read `present`. The kit adds rights and items, and leaves each right and item the server has as it is. A row that reads `different` is yours to settle on the server's page. See Permissions on [Server Project](../Configuration/Server-Project.md). Add the members of a group the kit made. See Members on the same page.

Run `cm project setup` again. Each row reads `present`, and the command exits 0.

## Branch Policies

### Reading

Read the policies the server has against the `policies` section and each repository's branch lines. This run only reads the server.

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

A row reads `absent` for each policy the changed lines ask for. This example is a branch added to a repository's `protected_branches` line. `<branch>` is that branch's name.

```text
<repository>  Minimum number of reviewers on <branch>   absent
<repository>  Work item linking on <branch>             absent
```

The command exits 1, and its last line names the evidence file it wrote.

### Change

Add the missing policies.

PowerShell:

```powershell
cm pipeline policies --write
```

Git Bash:

```bash
cm pipeline policies --write
```

Each row that read `absent` reads `added`, and the command exits 0. Run `cm pipeline policies` again. Each row reads `present`.

### Policy Changed On The Server

The kit adds each missing policy, and leaves each policy the server has as it is. The reading shows the difference for a policy a person changed on the server's Policies page.

```text
<repository>  Minimum number of reviewers on <branch>   different  minimumApproverCount 2 on the server, 1 in the settings file
```

`cm pipeline policies --write` leaves the row as it is. Decide which value the team wants. Set the policy back on the server when the settings file has that value. Open Project settings, then Repositories, select the repository, then Policies, then the branch under Branch Policies. Type the value in its box. The page saves it when you leave the box. Change the line in the settings file when the server has the value. Then run `cm pipeline policies` again, and the row reads `present`.

A policy the team takes away is deleted on the same page, and its line is deleted from the settings file. The kit's `--write` adds policies, and leaves each policy the server has as it is.

## Pipelines

Read a repository's pipeline after a change to its file, its pool, or its name. `<integration-branch>` is the repository's integration branch, and `<repository>` its name in the settings file.

PowerShell:

```powershell
cm pipeline create --branch <integration-branch> --repository <repository>
```

Git Bash:

```bash
cm pipeline create --branch <integration-branch> --repository <repository>
```

A repository whose pipeline file is not `cm-pipeline.yml`, such as one with ATC, takes `--file <pipeline-file>` too. `<pipeline-file>` is the file's name, such as `azure-pipelines-atc-windows.yml`. A command that leaves it out shows `Branch <integration-branch> of repository <repository> has no cm-pipeline.yml`, and exits 2.

The command shows a row for the pipeline, a row for its trigger, and a row for its agent pool, and each reads `present`.

```text
Part                     Result   Detail
Pipeline <pipeline>      present
Trigger from the file    present
Agent pool <agent-pool>  present
```

The server keeps a pipeline's variables apart from its file, so change a variable there, under Pipelines, the pipeline, Edit, then Variables. The build's token, `cm-token`, is a variable of each pipeline. See [Pipeline Changes](Pipeline-Changes.md) for the pool, the token, and the settings file's copy.

A change to a pipeline file comes in by a pull request. The `Gate step` row of `cm pipeline policies` reads `absent` or `continues on error` where that change took the gate out of the build.

## Shared Settings

The builds read the app's settings from the settings repository's integration branch, `<settings-branch>`. Bring a change of the app's file into the line by a pull request, and the next build of each repository reads it. See Settings Branch on [Upgrades](Upgrades.md). Fill the manual again where a `manual` line or a repository changed. See [Filled Manuals](../Installation/Filled-Manuals.md).

## Pull Request Audit

After a change to a reviewer group or a review policy, check that the completed pull requests still read as the team expects. Load the code first, since the audit reads the store. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md).

PowerShell:

```powershell
cm record load code
cm pipeline audit
```

Git Bash:

```bash
cm record load code
cm pipeline audit
```

The audit shows each completed pull request with its approvers, each with the role the server recorded the vote for, and a Finding column. The last line names the CSV file it wrote under `output/reports`. A row reads `team lead approval missing` or `project lead approval missing` where the votes the server recorded leave out that group. See Policies Section on [Server Project](../Configuration/Server-Project.md). The command exits 1 while a row has a finding.

## Record Of The Change

The kit and the server each keep a part of the record.

| Record | Where it is |
| --- | --- |
| The reason for the change, and who approved it | The change's Feature on the server |
| The settings the team states | The settings file, and each repository's copy with the pull request that changed it |
| The policies as the server had them, at each reading | A file named `policies-` and the time, under `output/evidence` in the workspace folder |
| The pull requests with their approvals | The audit's CSV file under `output/reports` |

`cm project setup` shows its rows in the terminal alone. Copy what it shows, before and after the change, into a comment on the Feature. Keep the `policies-` file of the reading before the change and of the reading after it.

## Examples

On the development computer, the readings ran in the workspaces of the projects `Proto` and `CM-System`, with the settings files as they were. The server's settings stayed as they were. In `C:\cm\projects\proto-workspace`, `cm project setup` read each row `present` and exited 0.

```text
Process Agile Enhanced, on the projects Proto
Type     Item                                   Result   Detail
Feature  Work item type                         present
...
Groups
Group                     Item                    Result   Detail
Product Owners            Group                   present
...
Repository permissions
Repository  Holder                                   Permission                   Result   Detail
Proto       Build Engineers                          Read                         present
...
```

`cm pipeline policies` read each row `present`, with the gate step in `/azure-pipelines-atc-windows.yml`, and exited 0. `cm pipeline create --branch DevMaster` showed `Branch DevMaster of repository Proto has no cm-pipeline.yml` and exited 2. With `--file azure-pipelines-atc-windows.yml` it read the pipeline, its trigger, and its pool.

```text
Part                      Result   Detail
Pipeline Proto ATC build  present
Trigger from the file     present
Agent pool Windows        present
```

In `C:\cm\projects\cm-workspace`, `cm record load code` read the four repositories and added one pull request. `cm pipeline audit` then exited 1, since 8 of the first pull requests read `team lead approval missing` or `project lead approval missing`.

```text
As of 2026-11-14T16:19:19Z (code load)
Pull request  Title                                     Change  Completed by  Approvals  Approvers                                        ATC     Finding
1442          Move the pipeline to additions 0.2.10     3658    cm-lead       1          ProjectLead (team lead, project lead)            passed
1407          Move the pipeline to additions 0.2.8      3560    cm-lead       1          ProjectLead (team lead, project lead)            passed
...
704           Run ATC and the kit in the pull reque...  1458    cm-lead       1          ProjectLead                                      passed  team lead approval missing; project lead approval missing; unit test evidence missing
File: C:\cm\projects\cm-workspace\output\reports\pipeline-audit-20261114-161920.csv
```

Items were then taken from `CM-System` on the server, and the kit added them back. The run is in the Examples of [Server Project](../Configuration/Server-Project.md). `cm project setup` read each item it checks and the server lacked `absent`, and `--write` read each `added`. `cm pipeline policies --write` added the deleted policy, and the next reading exited 0.

On the Policies page of `Workflow-Control-Dev`, the minimum number of reviewers was set to 2. The page saved it when the box was left. The reading showed the difference and exited 1, and `--write` left the row as it was.

```text
Workflow-Control  Minimum number of reviewers                different  minimumApproverCount 2 on the server, 1 in the settings file
```

The value was set back to 1 on the same page, and the next reading exited 0.

The group Team Leads was renamed to `Lead Reviewers` on the project's Security page, from the group's Edit menu, then Edit profile. The server kept its members. Both readings, run as reads alone, then exited 1.

```text
Group                     Item                    Result   Detail
Team Leads                Group                   absent   the kit makes it
Team Leads                Member of Contributors  absent

Repository        Policy                                         Result      Detail
CM-System         Required reviewers Team Leads                  absent
CM-System         Required reviewers [CM-System]\Lead Reviewers  not stated  policy 797
```

The policy check read the same rows for each repository. The group was renamed back to Team Leads on the same page, and both readings exited 0.

## Check

`cm project setup` reads each row `present` and exits 0. `cm pipeline policies` reads each stated policy and each `Gate step` row `present` and exits 0. The folder `output/evidence` has a `policies-` file with the time of that last reading, and its `exit` line is 0.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| A policy row reads `different` after `--write` | The kit's `--write` adds policies, and leaves each policy the server has as it is | Set the policy on the server's page, or change the settings file's line. See Policy Changed On The Server. |
| A group's rows read `absent` and a policy row names `[<project>]\` and another name, `not stated`, after a rename | The group was renamed on the server, and the settings file has the name from before the rename | Change the group's line to the name the server shows, and read again. Then run `--write`. A `--write` before the change makes a group of the settings file's name |
| A policy row reads `not stated` | The server has a policy that the settings file leaves out | Add its line where the kit is to check it. The row does not change the exit code |
| A policy row reads `absent` with `make the group` and the group's name | The project lacks a reviewer group the settings file names | Run `cm project setup --write`, then `cm pipeline policies --write` again |
| `refused the credential (403)` on a run with `--write` | Your account lacks the right for that change | Have the right added. See Before You Begin on [Server Project](../Configuration/Server-Project.md). |
| `refused the credential (401)` | The token expired, or lacks a scope | Make a token. See [Token Renewal](Token-Renewal.md). |
| Another message of `cm project setup` or `cm pipeline policies` | The cause is one the setup page lists | See Troubleshooting on [Server Project](../Configuration/Server-Project.md). |
