# Server Project

Set up the project on Azure DevOps Server so the kits can read the team's work from it. Two kit commands do most of the work. `cm project setup` adds the states, fields, approval rule, groups, and permissions the settings file needs, and `cm pipeline policies --write` adds the branch policies. Each first shows what the server has, and leaves the server as it was. With `--write`, each adds what is missing and leaves alone what is there. You add the people and take away the rights the team keeps from them on the server's web pages. The configuration management lead does this with the project administrator, after [Installation](../Installation.md). After this page, the server has each state, field, group, permission, and policy the kits read, and `cm pipeline policies` shows each policy `present`.

The project administrator does this once for each domain's project, with the configuration management lead, after [Tokens](../Installation/Tokens.md), before [Pipelines](Pipelines.md). Do it again when the settings file names another state, field, group, repository, or policy. [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the project and why. [Glossary](../Reference/Glossary.md) gives the server's words this page uses, such as process and branch policy.

## Before You Begin

- Membership of the project's Project Administrators group, which makes groups and changes members, policies, and permissions, and of Project Collection Administrators, which changes the process. To see your groups, open the collection's home page, select Collection Settings, then Security, and each group's Members tab.
- A token of your own account with the scopes Work Items (Read and write), Project and Team (Read), Code (Read and write), Build (Read), Identity (Read and manage), and Security (Manage), set in the terminal. See [Tokens](../Installation/Tokens.md). A token made for the loads lacks some of them. Keep this one in the terminal, and revoke it when the page is done.
- A terminal in cm-kit's workspace folder, whose settings file has the `work_tracking` section and the `code` section. See [Workspaces](../Installation/Workspaces.md).
- For Policies and Policy Check, the settings file's `policies` section, and each repository's `build` line, which names the pipeline that validates its pull requests. See Policies. Where the pipeline engineer has not made a pipeline yet, the line has the name it will have, and its row reads `absent` until the pipeline exists. Policy Check alone reads the server, so a token with the scopes Code (Read), Build (Read), and Identity (Read) is enough for it. The check reads the reviewer groups' names, and the server refuses a token that lacks Identity (Read).

## Groups

### Group Names

The kit makes each group the settings file names that the project lacks. Where the team has a group by another name, put its name on the line in `<workspace-folder>\settings.toml`. Ask the lead which names to use. Where the lead keeps the names in the third column, leave the lines out.

| Group | Line | Name where the line is absent | Its members |
| --- | --- | --- | --- |
| Product owners | `approver_group` in the `work_tracking` section | `Product Owners` | The people who approve changes. `cm project setup` adds a rule that only this group can move a change into the approved state |
| Team lead group | `team_lead_group` in the `code` section | `Team Leads` | The team leads. The kit reads their approval of each pull request |
| Project lead group | `project_lead_group` in the `code` section | `Project Leads` | The project leads |
| Tag groups | `tag_groups` in the `code` section, a list | `["Build Engineers", "Configuration Management"]` | The build engineers, the lead, and the analysts, who tag releases. The kit gives each group `Read` and `Create tag` on each repository |
| DBA group | The `group` line of a `policies.required_reviewers` section, under Policies | Named by the line alone | The database administrators, two at least, so one can approve the other's script |
| Decision group | The same, as `<decision-group>` | Named by the line alone | The chief engineer, and each person the team names to decide with the chief engineer. Its vote approves each change to the decisions file |

The server shows a group's name two ways, `Team Leads` on the group's page and `[<project>]\Team Leads` in a policy and a vote. The settings file takes either.

### Members

The kit makes the groups, and you add their members. Open the project, select Project settings at the bottom left, then Permissions. Some versions of the server name that page Security, under General. Open each group the kit made, select its Members tab, then Add, and add each person the lead names. Add the members the lead names afterward the same way.

A person's own vote on their pull request does not count, so a group that approves pull requests needs a member besides the author. A person in a group the kit made is a member of Contributors through it. Add each other person who works in the repositories, such as a developer or a reviewer, to Contributors itself, under Project settings, then Permissions, then Contributors, then Members, then Add. A person outside the project's groups cannot open a Feature or vote on a pull request.

## Project Setup

### Project Reading

This run only reads the server.

PowerShell:

```powershell
cm project setup
```

Git Bash:

```bash
cm project setup
```

The first line names the process and the projects on it, such as `Process Agile Enhanced, on the projects <project>, Other`. The tables below it each have a Result column that reads `present` where the server has the item, `absent` where it lacks it, and `different` where it has it another way, and a Detail column that says what differs. The command exits 0 when each row reads `present`, and 1 otherwise.

| Table | Its rows |
| --- | --- |
| The first, with a Type column | Each work item type the settings file needs, and on each type the states, fields, and approval rule, such as `State Approved` or `Rule on Approved` |
| Groups | Each group the settings file names, and its membership of the project's Contributors group. The server refuses the vote of a person outside Contributors, so the kit puts each group in Contributors |
| Repository permissions | For each repository the settings file names, the permissions the tag groups, the build service, and Contributors need. A row also names a group or person with a right the team keeps from them, which reads `different` |

Where the settings file names repositories of more than one project, the command runs once for each project. Each project's part starts with a line `Project <project>`, then that project's first line and tables, and the command exits with the highest code of the parts. To run one project alone, give `--project` before the module, as `cm --project <project> project setup`.

Where the first line names other projects, a state or field you add reaches them too. Where they are not to have it, give this project an inherited process of its own first, as the next paragraph gives, and run the command again.

Where the command shows `uses the system process <process>, which takes no change`, give the project an inherited process. Select Collection Settings at the bottom left of the collection's home page, then Process. Select the three dots beside the process the message names, then Create inherited process, type a name such as `<project> process`, and select Create process. Then select the process the message names, open its Projects tab, select the three dots beside your project, then Change process, choose the inherited process, and select Save. Run the command again.

### Project Changes

PowerShell:

```powershell
cm project setup --write
```

Git Bash:

```bash
cm project setup --write
```

Each row that read `absent` now reads `added`. Rows that read `different` stay as they are, and the command exits 1 while one is left. The next two steps settle the people and the rights the kit leaves. See Troubleshooting for the other rows.

The kit makes these.

| What | How the kit makes it |
| --- | --- |
| Groups | First, so the approval rule can name the product owners' group in the same run. Each group's description names the settings line it serves |
| Fields | As text fields, on the work item's page in a group named Configuration management. A rich text field the collection has, such as the Proposed Fix and the Workaround the `svd` section asks for, goes in a group of its own named for it, since the server gives each rich text field a group of its own |
| Approval rule | The server refuses a move into the approved state by a person outside the product owners' group |
| Build service rights | `Read` and `Contribute to pull requests` on each repository, so a build links a pull request and posts the gate's status on it |

A permission a group takes through another group reads `present`, and the kit leaves it. A group in Contributors has `Read` that way, so the kit gives a tag group `Create tag` alone.

### Change Record Type

Add the work item type the change records take. The configuration management lead names the type and its fields.

## Permissions

A release tag comes from the tag groups alone, and the kit leaves each holder's rights as they are. A Repository permissions row that reads `different` for `Create tag` or `Force push` names a holder with a right the team keeps from it. A list whose rows each read other than `different` means the tag groups alone hold either right, so go on to the bypass rights below.

The row's Detail column says where to take the right away.

- On the repository, which gives it. Open Project settings, then Repositories, select the repository, then Security.
- On All Repositories, where the project's level gives it. Open Project settings, then Repositories, select All Repositories at the top of the list, then Security.

The server gives a project's Contributors, Build Administrators, Project Administrators, and build service `Create tag` on All Repositories when it makes the project. The person who made a repository has `Force push` on that repository.

The page lists the groups and the people on the left. Select the holder the row names. The holder's permissions show on the right, each with a list beside it that reads Allow, Deny, or Not set. Choose Not set in the list beside the permission. The page saves the choice at once and shows a green check mark beside the list.

![The All Repositories Security page, with Contributors selected on the left and Create tag at Not set on the right](../../src/setup/examples/screenshots/all-repositories-security-create-tag-not-set.png)

Leave the bin icon beside the holder's name alone. It takes away each permission the holder has on that page, `Read` among them. Where you selected it by mistake, run `cm project setup --write`, which gives back the permissions the kit checks.

A right set to Not set on the repository's own page stays in force where All Repositories gives it, so set it where the Detail column says. Leave it at Not set rather than Deny. A build engineer is also in Contributors, and a Deny for Contributors stops the build engineer too.

Give `Bypass policies when completing pull requests` and `Bypass policies when pushing` to as few people as you can, since they skip the branch policies. `cm project setup` lists each holder of either right in a row that reads `held`, with the place the right is set, as in this example. A `held` row does not fail the check, since a team may want a person with the right.

```text
Repository    Holder                            Permission                    Result  Detail
<repository>  [<project>]\Build Administrators  Bypass policies when pushing  held    set it to Not set on the repository, which gives it
```
 Read the rows, and take the right from a holder who should not have it. A Project Collection Administrator keeps these rights whatever this page says. [Server Requirements](../Reference/Server-Requirements.md) lists the permissions by role under Permissions, for a role this page does not name.

Run `cm project setup` again. A tag group took `Create tag` through Contributors until you took it from Contributors, so its row now reads `absent`. Run `cm project setup --write`, which gives it to the tag group itself, and the row reads `added`. Run `cm project setup` again. Each row reads `present`.

## Policies

### Pipeline Names

Name the pull request pipeline each repository is to have. With the split layout, the repository's team writes the `build` line under `repository` in its `cm-repository.toml`. With one settings file, open `settings.toml` in a text editor, and add a `build` line to each repository's table under `code.repositories`, with the pipeline's name in place of `<pipeline>`, such as `<repository> pull request build`. The pipelines need not exist yet. [Pipelines](Pipelines.md) makes each one under this name.

```toml
[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
build = "<pipeline>"
```

Give each repository a pipeline of its own, with a name of its own. Each repository's pipeline runs from the pipeline file in that repository.

### Policies Section

Add the `policies` section at the end of `settings.toml`. The section asks the server for one approval from a reviewer other than the author, with the votes cleared on each push, and a work item linked to each pull request. The same policies apply on each repository's integration branch, each with its own pipeline.

```toml
[policies]
```

On Bravo, where the database scripts and the decisions file are, add a required reviewer for each. The DBA group reviews the scripts' folder. The decision group approves each change to the decisions file the builds read.

```toml
[[policies.required_reviewers]]
group = "DBA"
filename_patterns = ["/<scripts-folder>/*"]

[[policies.required_reviewers]]
group = "<decision-group>"
filename_patterns = ["/cm-decisions.json"]
```

Where the team requires a merge type, add its lines. This example allows a squash merge alone. [Settings File](../Reference/Settings-File.md) gives each line under Policies Section. Leave out a line where the policy is to have the value in its `Default` column.

```toml
allow_squash = true
allow_no_fast_forward = false
allow_rebase = false
allow_rebase_merge = false
```

Where a reviewer group reviews each pull request, such as the team lead group, add a `policies.required_reviewers` section with its `group` line alone, leaving `filename_patterns` out. Add one for the team lead group and one for the project lead group. The server then records which group a lead's vote counts for, and `cm pipeline audit` reads the team lead's and the project lead's approval from that. Until the two sections are there, the audit shows `team lead approval missing` and `project lead approval missing` on a pull request both leads approved.

```toml
[[policies.required_reviewers]]
group = "Team Leads"

[[policies.required_reviewers]]
group = "Project Leads"
```

### Reviewer For The Pipeline Files

Do this on Bravo.

The gate runs from the pull request pipeline's file, so a change to that file can take the gate out of the build. Require the configuration management group's review of the pipeline files, so a change to them is seen before it completes. `<pipeline-file>` is the name of a pipeline file at the top of the repository. Add a section for each.

```toml
[[policies.required_reviewers]]
group = "Configuration Management"
filename_patterns = ["/<pipeline-file>"]
```

`cm pipeline policies` also reads the gate step in the pipeline file the Build policy names, and its `Gate step` row reads `absent` or `continues on error` where a change took the gate out.

### Policy Reading

Do this on both networks.

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

The first line reads `As of`, then the time the kit read the server. The table has a row for each policy the `policies` section asks for, on the integration branch of each repository the settings file names. The minimum number of reviewers, the work item linking, and the build always have a row.

Where the settings file has a branching scheme, the table also has rows for each protected branch. Each such row ends in `on` and the branch, as in `Minimum number of reviewers on main`. The rows are the minimum number of reviewers and the work item linking, since a branch with either policy takes a push from a pull request alone. A row for a name that ends in `*` reads `present` under one policy of the server that matches by the start of the name. See Branching Scheme on [Repositories](Repositories.md). Then comes a `Gate step` row for each repository, then a row for each other policy on the branch, which reads `not stated`. The last line gives the path of the evidence file, `output/evidence/policies-` and the time.

### Missing Policies

PowerShell:

```powershell
cm pipeline policies --write
```

Git Bash:

```bash
cm pipeline policies --write
```

Each row that read `absent` reads `added`. The kit adds the integration branch's rows on that branch alone. It adds a protected branch's rows on that branch, or on each branch whose name starts as its item does. The `Build` row and the `Gate step` row stay `absent`, and the command exits 1. The pull request pipeline does not exist yet. [Pipelines](Pipelines.md) makes the pipeline and runs the command again.

A row that read `different` stays as the server has it. Change it on the server. Or change the settings file's line, to keep the server's value. See Different Policy.

### Different Policy

Change a policy on the branch's policies page. The page saves each value as you leave its box.

Open Project settings, then Repositories, and select the repository. Select Policies, then the branch under Branch Policies. Change the box of the policy the row names.

A required reviewer's policy has a panel of its own. Its row is under Automatically included reviewers. The row shows the policy's message in place of the group's name, such as `A team lead approves each pull request`.

Select the row. Change the box in the panel that opens, such as Allow requestors to approve their own changes. Select Save in the panel.

Read the policies again.

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

The row you changed reads `present`.

## Build Authorization

### Job Authorization Scope

Limit each pipeline's build token to the project, so a build cannot reach another project's repositories. The configuration management lead names these settings.

### Repository Authorization

Allow each pipeline to read the repositories it checks out, and those alone. The configuration management lead names these settings.

## Increment Iterations

Make an iteration for each program increment, with an iteration for each of its sprints under it, and give each its first and last days. The kit reads the days from the server, and the metrics count an iteration once it has its days. See Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md). The project administrator does this before the increment's planning, with the days the release train gives.

### Layout

The increment's iteration is a child of the project's top iteration, and each sprint is a child of the increment's. This example is an increment of six sprints of two weeks each.

| Iteration path | First day | Last day |
| --- | --- | --- |
| `<project>\<increment>` | The first day of the first sprint | The last day of the last sprint |
| `<project>\<increment>\<sprint>` | The sprint's first day | The sprint's last day |

`<increment>` is the increment's name, as a Feature's increment field names it. `<sprint>` is a sprint's name, such as `Sprint 1`. Name the increment's iteration as the increment, so the path and the Feature's field read the same.

### Increment

Make the increment's iteration with the server's own interface for programs. The commands read your token from the token variable. See Before You Begin. `<from>` is the increment's first day and `<to>` its last, each as year-month-day.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
$auth = @{ Authorization = "Basic $pair" }
$body = '{"name": "<increment>", "attributes": {"startDate": "<from>T00:00:00Z", "finishDate": "<to>T00:00:00Z"}}'
(Invoke-RestMethod -Method Post -Headers $auth -ContentType "application/json" -Body $body "<collection>/<project>/_apis/wit/classificationnodes/iterations?api-version=7.0").path
```

Git Bash:

```bash
curl -s -u ":$<token-variable>" -H "Content-Type: application/json" -d '{"name": "<increment>", "attributes": {"startDate": "<from>T00:00:00Z", "finishDate": "<to>T00:00:00Z"}}' "<collection>/<project>/_apis/wit/classificationnodes/iterations?api-version=7.0"
```

PowerShell shows the iteration's path, `\<project>\Iteration\<increment>`. Bash shows the iteration as one line of JSON, with the same path after `"path"`. The level `Iteration` after the project's name is the server's own, and a work item's Iteration field leaves it out.

### Sprints

Make each sprint under the increment's iteration. Run the commands once for each sprint, with the sprint's name and its own first and last days in place of `<from>` and `<to>`. In PowerShell, use the window of the increment's commands, which has `$auth`. In Bash, the first line keeps the increment's name, and the address writes each space of it as `%20`.

PowerShell:

```powershell
$body = '{"name": "<sprint>", "attributes": {"startDate": "<from>T00:00:00Z", "finishDate": "<to>T00:00:00Z"}}'
(Invoke-RestMethod -Method Post -Headers $auth -ContentType "application/json" -Body $body "<collection>/<project>/_apis/wit/classificationnodes/iterations/<increment>?api-version=7.0").path
```

Git Bash:

```bash
increment='<increment>'
curl -s -u ":$<token-variable>" -H "Content-Type: application/json" -d '{"name": "<sprint>", "attributes": {"startDate": "<from>T00:00:00Z", "finishDate": "<to>T00:00:00Z"}}' "<collection>/<project>/_apis/wit/classificationnodes/iterations/${increment// /%20}?api-version=7.0"
```

PowerShell shows the sprint's path, `\<project>\Iteration\<increment>\<sprint>`, and Bash shows the sprint as one line of JSON.

### Days On The Server

Read the increment's sprints with their days.

PowerShell:

```powershell
(Invoke-RestMethod -Headers $auth '<collection>/<project>/_apis/wit/classificationnodes/iterations/<increment>?$depth=1&api-version=7.0').children | Select-Object name, @{n='start';e={$_.attributes.startDate}}, @{n='finish';e={$_.attributes.finishDate}}
```

Git Bash:

```bash
curl -s -u ":$<token-variable>" "<collection>/<project>/_apis/wit/classificationnodes/iterations/${increment// /%20}?\$depth=1&api-version=7.0"
```

PowerShell shows a row for each sprint with its first and last days. Bash shows the increment's iteration and its sprints as one line of JSON.

```text
name     start                finish
----     -----                ------
Sprint 1 2027-02-01T00:00:00Z 2027-02-12T00:00:00Z
Sprint 2 2027-02-15T00:00:00Z 2027-02-26T00:00:00Z
```

The project's settings show the same iterations, under Boards, then Project configuration, then Iterations.

### Increment In The Kit

The Feature type needs the field that names a Feature's increment, such as Planned Program Increment, `Custom.PlannedProgramIncrement`. `cm project setup` adds the fields the `intake.fields` section names, such as CR Type, and not this one. Where `cm record fields Feature` lacks it, add it to the Feature type of the project's process, under Collection Settings, then Process. See Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md).

Tell the configuration management lead the increment's name and its iteration path. The lead adds the increment's line to the settings file's `work_tracking.increments` section. See Increment In The Settings File on [Metrics](../User-Guide/cm-kit/Metrics.md).

Then load the work items, which reads the iterations with their days.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

The report's `New:` line counts the iterations the load added, the increment's and each sprint's.

```text
Read: Feature 38, User Story 44, Bug 9, iteration 36, work_item_field 2
New: work_item 6, work_item_state 2, iteration 7, work_item_field 0
```

## Wiki

Show cm-kit's manual as a wiki in the project, so the team reads it where it works. Publishing a wiki needs permission to create one in the project, which a member of Project Administrators has.

The server reads the pages from a repository of the project, so put the manual in one first. On Alpha, push the clone of cm-kit to a repository of the project. On Bravo, commit the `docs` folder that came in the first transfer to a repository of the project.

Then, on the server, open the project, then Overview, then Wiki, and select Publish code as wiki. In a project that has a wiki already, the choice is in the menu that opens from the wiki's name. The wiki changes each time the `docs` folder changes on the branch you publish.

| Field | Value to choose |
| --- | --- |
| Repository | The repository with the manual |
| Branch | The branch the team reads the manual from |
| Folder | `/docs` |
| Wiki name | A name for the wiki, such as `Kit Manual` |

Select Publish. The server opens the wiki on the page named Manual. The wiki follows the `docs` folder on that branch. A file named `.order` in each folder lists that folder's pages in the order the wiki shows them, one filename to a line, with `.md` left off. A page missing from the file comes after the listed ones, so add a line to the file when you add a page.

## Notice To The Lead (only when another person is the lead)

Where another person is the configuration management lead, tell them the project is set up, with the names of the groups the kit made.

## Policy Check

Check that the server enforces the branch policies the settings file states, on the integration branch of each repository it names, and keep the result as evidence. The configuration management lead does this after a project administrator sets the policies, and again before an audit. This check reads the policies and leaves them as they are. Server Project adds a missing one. [Server Requirements](../Reference/Server-Requirements.md) lists the policies and what each is for.

This section needs the following.

- The workspace folder with its settings file, and the terminal in that folder. [Workspaces](../Installation/Workspaces.md) says what another terminal needs. The settings file has the `work_tracking` section and the `code` section.
- A personal access token kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives, with the scopes Code (Read), Build (Read), and Identity (Read). The command reads the policies, the pipeline's name, and the reviewer groups' names. Work Item Load on [Records](../User-Guide/cm-kit/Records.md) shows how to set the variable.
- The settings file's `policies` section. See Policies.
- Each repository's `build` line, which names the pipeline that validates its pull requests. See Policies. Where the pipeline engineer has not made a pipeline yet, the line has the name it will have, and its row reads `absent` until the pipeline exists.

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

The first line reads `As of`, then the time the kit read the server. The table has a row for each stated policy of each repository. The kit always checks the minimum number of reviewers, the work item linking, and the build, with the defaults [Settings File](../Reference/Settings-File.md) gives, so those rows appear also for a repository whose settings leave those lines out. Then comes a row `Gate step` for each repository, then a row for each other policy on the branch, which reads `not stated`. The last line gives the path of the evidence file.

The `Gate step` row reads the pipeline file of the pipeline the repository's Build policy names, on the integration branch. Where the settings file has a branching scheme, a row `Gate step on`, then a branch, reads the same file on each release branch and protected branch the server has. A row reads `present` where a step runs `cm pipeline gate`, `continues on error` where that step has `continueOnError: true`, and `absent` when `cm pipeline gate` is missing from each step of the file. A change to the pipeline file that removes the gate, or lets the build go on when the gate fails, shows here. The kit keeps the reading, and `cm release status` gives it as its `Gate` row.

Each stated policy and each gate step reads `present`, and the command exits 0. A row that reads `absent`, `different`, or `continues on error` makes it exit 1. [Reports](../Reference/Reports.md) explains the columns under Policy Check.

| Result | Cause | Fix |
| --- | --- | --- |
| `absent` | The branch's policies lack one of the type, by the name [Server Requirements](../Reference/Server-Requirements.md) gives it under Branch Policies. For a build, each Build policy on the branch runs another pipeline than the one the `build` line names. For a required reviewer, each Required reviewers policy on the branch names another group | Have a project administrator add the policy. See [Server Requirements](../Reference/Server-Requirements.md). Where the policy is there, check the line's spelling against the server's Pipelines page or the group's name |
| `different` | The policy is there, but the `Detail` column names a setting whose value on the server differs from the settings file's, or `isEnabled false` or `isBlocking false` | Have a project administrator set the policy as the settings file states it, turn it on, and make it required. Where the server's value is the one your team wants, change the line in the settings file |
| `continues on error` | The pipeline's gate step has `continueOnError: true`, so a flagged commit does not stop the build | Have the pipeline engineer remove the line, by a pull request into the integration branch |
| `not stated` | A policy on the branch that the settings file's lines leave out | The row does not change the exit code. Add a line where the kit is to check the policy |

The folder `output/evidence` has a file named `policies-`, then the time. It names the workspace, the network, and the project, and has the rows, the time the server was read, and the exit code. Keep it with the audit it was run for.

## Examples

On the development computer, the system's project is `CM-System`, on an inherited process of its own, `CM-System process`, with four repositories. The settings file is the system workspace's, and names the integration branch of each repository, its pull request pipeline, and three reviewer groups. `cm project setup` named the process and its one project, and read each row `present`.

```text
Process CM-System process, on the projects CM-System
Type     Item                                   Result   Detail
Feature  Work item type                         present
Feature  State Approved                         present
Feature  Field Custom.ChangeRequestNumber       present
Feature  Rule on Approved                       present

Groups
Group                     Item                    Result   Detail
Product Owners            Group                   present
Product Owners            Member of Contributors  present

Repository permissions
Repository        Holder                                       Permission                   Result   Detail
CM-System         Build Engineers                              Create tag                   present
CM-System         CM-System Build Service (DefaultCollection)  Contribute to pull requests  present
```

The example has a few of the rows. The command exited 0. `cm project setup --write` then read each row `present` again, left the server as it was, and exited 0. Each row read other than `held`, so the Project Collection Administrators alone had a bypass right. The project `Proto`, on the process `Agile Enhanced`, read the same.

The All Repositories Security page of the project showed Contributors with Create tag at Not set, which the tag groups' rows need.

![The All Repositories Security page of CM-System, with Contributors selected on the left and Create tag at Not set on the right](../../src/setup/examples/screenshots/all-repositories-security-create-tag-not-set.png)

`cm pipeline policies` read each policy of the four integration branches `present`, and exited 0. Its first rows were the system repository's.

```text
As of 2026-11-14T16:02:53Z (server read)
Repository        Policy                                     Result   Detail
CM-System         Minimum number of reviewers                present
CM-System         Work item linking                          present
CM-System         Build CM-System ATC build                  present
CM-System         Required reviewers Team Leads              present
CM-System         Required reviewers Project Leads           present
CM-System         Required reviewers Chief Engineers         present
CM-System         Gate step                                  present  CM-System ATC build, /azure-pipelines-atc-windows.yml
Data-Viewer       Gate step                                  present  Data-Viewer pull request build, /cm-pipeline.yml
Evidence: C:\cm\projects\cm-workspace\output\evidence\policies-20261114-160253.json
```

`cm pipeline policies --write` then read each row `present` again, left the policies as they were, and exited 0. The branch policies page of `DevMaster` showed the two policies of the `policies` section.

![The Branch Policies of DevMaster, with Require a minimum number of reviewers on at 1 and Check for linked work items on and required](../../src/setup/examples/screenshots/integration-branch-policies-added-by-the-kit.png)

The increment `PI 26.4` had three sprints. Sprint 4 and Sprint 6 were added with the PowerShell commands of Sprints, and Sprint 5 with the Bash command in Git Bash. The increment `PI 27.2`, whose first day is 2027-04-26 and last day 2027-07-16, and its Sprint 1 were made with the PowerShell commands of Increment and Sprints.

```text
\CM-System\Iteration\PI 27.2
\CM-System\Iteration\PI 27.2\Sprint 1
\CM-System\Iteration\PI 26.4\Sprint 4
```

Bash showed Sprint 5 as one line of JSON that began `{"id":450,"identifier":`. Days On The Server in PowerShell then read the six sprints.

```text
name     start                finish
----     -----                ------
Sprint 1 2026-11-09T00:00:00Z 2026-11-20T00:00:00Z
Sprint 2 2026-11-23T00:00:00Z 2026-12-04T00:00:00Z
Sprint 3 2026-12-07T00:00:00Z 2026-12-18T00:00:00Z
Sprint 4 2026-12-21T00:00:00Z 2027-01-01T00:00:00Z
Sprint 5 2027-01-04T00:00:00Z 2027-01-15T00:00:00Z
Sprint 6 2027-01-18T00:00:00Z 2027-01-29T00:00:00Z
```

`cm record fields Feature` listed Planned Program Increment, `Custom.PlannedProgramIncrement`. The work item load after the iterations read 41 of them. Another load had run in the workspace in between, so the store had the increment's iterations already, and the `New:` line read `iteration 0`.

```text
Read: Feature 45, User Story 44, Bug 10, iteration 41, work_item_field 2
New: work_item 0, work_item_state 0, iteration 0, work_item_field 0
```

A token with the scopes of Before You Begin alone ran each command of this page. A token of Code (Read) and Build (Read) alone was refused by `cm pipeline policies`, with `refused the credential (401)` and exit code 2. With Identity (Read) added, the same check read each row `present`.

To give the kit items to add, items were taken from `CM-System` on the server first. Each read `absent`, and Contributors' Create tag on `Workflow-Control` read `different`. The command exited 1.

```text
Feature  Field Custom.Workaround                absent
Feature  Rule on Approved                       absent
Product Owners            Member of Contributors  absent
Workflow-Control  CM-System Build Service (DefaultCollection)  Contribute to pull requests  absent
Workflow-Control  Contributors                                 Create tag                   different  set it to Not set on the repository, which gives it
```

`cm pipeline policies` read `Workflow-Control  Work item linking  absent`. The project lead's token, of an account outside Project Administrators, was refused by both commands with `--write`.

```text
PS> cm project setup --write
http://<server>/DefaultCollection refused the credential (403)
PS> cm pipeline policies --write
http://<server>/DefaultCollection refused the credential (403)
```

With the lead's token, `cm project setup --write` read each `absent` row `added`. The `different` row stayed, and the command exited 1. `cm pipeline policies --write` read the policy `added` and exited 0.

```text
Feature  Field Custom.Workaround                added
Feature  Rule on Approved                       added
Product Owners            Member of Contributors  added
Workflow-Control  CM-System Build Service (DefaultCollection)  Contribute to pull requests  added
Workflow-Control  Contributors                                 Create tag                   different  set it to Not set on the repository, which gives it
```

On the repository's Security page, Contributors' Create tag was set to Not set. The page showed a green check mark beside the list. `cm project setup` then read each row `present` and exited 0.

![The Security page of the repository Workflow-Control, with Contributors selected and Create tag at Not set, and a green check mark beside it](../../src/setup/examples/screenshots/repository-security-create-tag-not-set.png)

The project's Security page, under General, listed the groups. The Members tab of Team Leads showed its four members, with Add above the list and Remove beside the member under the pointer.

![The Members tab of Team Leads on the project's Security page, with Add and four members](../../src/setup/examples/screenshots/team-leads-members-tab.png)

The increment `PI 27.3` and its Sprint 1 were made with the PowerShell commands of Increment and Sprints, and Sprint 2 with the Bash command in Git Bash. Each ran with the token of Before You Begin.

```text
\CM-System\Iteration\PI 27.3
\CM-System\Iteration\PI 27.3\Sprint 1
```

Bash showed Sprint 2 as one line of JSON that began `{"id":462,"identifier":`. Days On The Server read the two sprints in PowerShell, and Bash showed the increment as one line of JSON. The project's Iterations page, under Boards, then Project configuration, showed each increment with its sprints and their days.

![The Iterations page under Project configuration, with each increment, its sprints, and their start and end dates](../../src/setup/examples/screenshots/project-configuration-iterations.png)

For Check, the project lead's account, which is outside the Product Owners of `Proto`, moved a Feature of `Proto` to Approved. The server refused the save with `The field 'State' contains the value 'Approved' that is not in the list of supported values`. The Feature stayed Active. The same account, a member of Team Leads, approved another person's pull request on `Workflow-Control`. The server took the vote, and it counted for Team Leads and for Project Leads. The pull request was then abandoned and its branch deleted.

For Wiki, a repository named `cm-kit` was made in `CM-System`, and the clone of cm-kit was pushed to it with the token header of Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md). The project had yet to get a wiki, so the Wiki page offered Publish code as wiki beside Create project wiki.

![The Publish code as wiki form, filled for the folder /docs of the repository cm-kit](../../src/setup/examples/screenshots/publish-code-as-wiki-form.png)

Publish opened the wiki on the page Manual, with the parts in the order of `docs/.order`.

![The wiki Kit Manual open on the page Manual, with the parts listed on the left](../../src/setup/examples/screenshots/wiki-opened-on-manual.png)

The form that adds was run on a trial project, made on an inherited process of its own, with one repository and the kit's default settings. The read form showed the approved state and the approval rule as `absent`. It showed each group the same way, with the build service's right. `cm project setup --write` added each one.

```text
Process Setup Trial process, on the projects Setup-Trial
Type     Item              Result   Detail
Feature  Work item type    present
Bug      Work item type    present
Feature  State Approved    added
Feature  State Removed     present
Bug      State Approved    added
Bug      State Removed     added
Feature  Rule on Approved  added
Bug      Rule on Approved  added

Groups
Group                     Item                    Result  Detail
Product Owners            Group                   added
Product Owners            Member of Contributors  added
Team Leads                Group                   added
Team Leads                Member of Contributors  added
```

The other three groups read the same. Under Repository permissions, the build service's `Contribute to pull requests` read `added`, and the tag groups' `Read` and `Create tag` read `present`, since the kit gives them once the groups are made. These rows read `different`: `Create tag` held by Contributors, Build Administrators, Project Administrators, and the build service at the project's level, and the lead's own `Force push`. The command exited 1 for them. A second read showed no row `absent`, and the same rows `different`. Those are the rights Permissions has the administrator take away on the server's pages.

## Check

Run `cm project setup` again. Each row reads `present`, and the command exits 0.

Have a team member outside the product owners' group open a Feature and set its State to the approved state. The server refuses the save with the message the Troubleshooting table gives. Set the State back.

Have a member of the team lead group approve another person's pull request. The server takes the vote, and it counts for the group.

Once [Pipelines](Pipelines.md) has made the pipeline, `cm pipeline policies` reads each row `present` and exits 0. A row that reads `continues on error` is a gate step with `continueOnError: true`, which the pipeline engineer removes by a pull request.

Each stated policy and each gate step reads `present`, and the command exits 0. A row that reads `absent`, `different`, or `continues on error` makes it exit 1. [Reports](../Reference/Reports.md) explains the columns under Policy Check.

| Result | Cause | Fix |
| --- | --- | --- |
| `absent` | The branch's policies lack one of the type, by the name [Server Requirements](../Reference/Server-Requirements.md) gives it under Branch Policies. For a build, each Build policy on the branch runs another pipeline than the one the `build` line names. For a required reviewer, each Required reviewers policy on the branch names another group | Have a project administrator add the policy. See [Server Requirements](../Reference/Server-Requirements.md). Where the policy is there, check the line's spelling against the server's Pipelines page or the group's name |
| `different` | The policy is there, but the `Detail` column names a setting whose value on the server differs from the settings file's, or `isEnabled false` or `isBlocking false` | Have a project administrator set the policy as the settings file states it, turn it on, and make it required. Where the server's value is the one your team wants, change the line in the settings file |
| `continues on error` | The pipeline's gate step has `continueOnError: true`, so a flagged commit does not stop the build | Have the pipeline engineer remove the line, by a pull request into the integration branch |
| `not stated` | A policy on the branch that the settings file's lines leave out | The row does not change the exit code. Add a line where the kit is to check the policy |

The folder `output/evidence` has a file named `policies-`, then the time. It names the workspace, the network, and the project, and has the rows, the time the server was read, and the exit code. Keep it with the audit it was run for.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `uses the system process <process>, which takes no change` | The project is on a process the server ships | Give the project an inherited process, and run the command again. See Project Setup. |
| A rule row reads `absent` with `make the group [<project>]\<group> first` | The group the `approver_group` line names was missing from the project when the run read the process | Run `cm project setup --write` again. The kit made the group in the run before |
| A rule row reads `different` and names another group | A rule of the process already limits the move to another group | Where that group is the team's approvers, set the `approver_group` line to its name. Otherwise change the rule's group under Collection Settings, then the process, then the work item type, then Rules |
| A field row reads `absent` with `a field of the server's own; the kit adds none` | The settings file names a field whose reference name does not start with `Custom.` | Run `cm record fields Feature`, which lists each field with its reference name, and correct the line |
| A Groups row reads `absent` with `the project has no Contributors` | The project's Contributors group was deleted or renamed | Make a group named Contributors with the permissions the Repository permissions rows name, and run the command again |
| A Repository permissions row reads `absent` with `the server has no user <project> Build Service (<collection>)` | The pipelines run as another build service, such as the collection's | Give that build service `Read` and `Contribute to pull requests` on the repository's Security page |
| A Repository permissions row reads `different` with `denied on the repository` | A person set Deny for the holder on the repository | Where the team wants the holder to have it, set it to Not set, and run the command again |
| `Settings file names no policies section` | The `policies` section is missing from the settings file | Add it. See Policies. |
| `Settings file names no code.repositories.<repository>.build; name the pipeline that validates the repository's pull requests, or give it on the build line of <repository>'s cm-repository.toml in the split layout` | The `build` line is missing from the default repository's table | Add the line with the pipeline's name. See Policies |
| `Settings file has no line policies.`, then a line's name | A line in the section is misspelled | Compare it with the lines [Settings File](../Reference/Settings-File.md) gives |
| A policy row reads `absent` with `make the group [<project>]\<group> first` | The group a `required_reviewers` section names is missing from the project | Run `cm project setup --write`, which makes it, and run `cm pipeline policies --write` again |
| `Repository <repository> has no branch <integration-branch>; check its integration_branch line` | The `integration_branch` line is misspelled, or the branch is gone | Correct the line to the branch's name on the server's Branches page |
| `refused the credential (403)` on a run with `--write` | Your account lacks the right. A process change needs Project Collection Administrators, and a group, a member, or a permission needs Project Administrators | Have the right added, and run the command again. What the run added before the refusal stays |
| `refused the credential (401)` | The token expired, or lacks a scope | Make a token with the scopes under Before You Begin, and set the variable again |
| A tag group's `Create tag` row reads `absent` after you set Contributors to Not set | The tag group had the right through Contributors | Run `cm project setup --write`, which gives it to the tag group |
| `The warehouse's last facts load`, a time, then `is before` a day | The increment starts after the last facts load | Run the loads again on or after the increment's first day. See Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md) |
| A person cannot vote, push, or tag | Each group the person is in lacks the permission | Add the person to the group. See Groups. |
| `The field 'State' contains the value 'Approved' that is not in the list of supported values` | The person who saved the change is outside the product owners' group | Add the person to the group, or have a product owner make the move |
| A Feature's State list leaves out `Approved` | The person who opened the Feature is outside the product owners' group of that project | Add the person to the group, or have a product owner make the move |
| An open pull request's `Require a merge strategy` row reads rejected | The settings file requires a squash merge, and the merge type is chosen at completion | Choose Squash commit as the merge type when you complete the pull request |
| A vote given before the voter joined a group does not count for it | The server reads a voter's groups when the vote is cast | Have the voter reset the vote and approve again |
| The wiki form lacks the Publish button | Your account lacks permission to create a wiki | Ask a project administrator to publish it |
| The wiki opens on a page other than Manual | The folder in the form was the repository's top folder | Unpublish the wiki from its menu and publish it again with the folder `/docs` |
| `Settings file names no policies section; state the policies the branch has to have. See Policies Section on Settings File` | The `policies` section is missing from the settings file | Add it, as the steps show |
| `Settings file names no code.repositories.<repository>.build; name the pipeline that validates the repository's pull requests, or give it on the build line of <repository>'s cm-repository.toml in the split layout` | The `build` line is missing from the default repository's table | Add the line. See Policies. |
| `Settings file policies.required_reviewers has no line`, then a line's name | A line under `[[policies.required_reviewers]]` is misspelled | Write `group`, and `filename_patterns` where the group reviews some paths alone |
| `Settings file policies.`, then a line's name and `has to be true or false`, or `has to be a whole number, 1 or more` | The line's value is of the wrong kind, such as `1` for `true` or text in quotation marks | Write the value bare, outside quotation marks, as the table under Policies Section gives |
| `Repository <repository> has no branch <integration-branch>; check its integration_branch line` | The `integration_branch` line is misspelled, or the branch is gone from the server | Correct the line to the branch's name on the server's Branches page |
| `<collection> answered 404 for`, then the address and `TF200016` | The project the `project` line names is missing from the server | Correct the `project` line |
| `<collection> answered 404 for`, then the address and `TF401019` | A repository the settings file names is missing from the project | Correct the `repository` line, or the line under `code.repositories` |
| `<token-variable> is not set, and Credential Manager has no cm-kit/<token-variable>` | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../Installation/Tokens.md). |
| `<collection> refused the credential (401)` | The token expired, or lacks a scope the command needs | Make another token. See [Tokens](../Installation/Tokens.md). |
| `Could not reach <collection>`, then the reason | The server is not reachable from this computer | Check the `collection` line and the network |
