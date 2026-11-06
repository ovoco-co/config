# Server Project

Set up the project on Azure DevOps Server so the kits can read the team's work from it. Two kit commands do most of the work. `cm project setup` adds the states, fields, approval rule, groups, and permissions the settings file needs, and `cm pipeline policies --write` adds the branch policies. Each first prints what the server has, without changing it, and with `--write` adds what is missing and leaves alone what is there. You add the people and take away the rights the team keeps from them on the server's web pages.

The project administrator does this once for each domain's project, with the configuration management lead, after [Tokens](Tokens.md), before [Pipelines](Pipelines.md). Do it again when the settings file names a new state, field, group, repository, or policy. [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the project and why.

## Words On This Page

| Word | What it is |
| --- | --- |
| Process | The set of work item types, states, and fields a project uses. Several projects can share one, and a change to it reaches them all |
| System process | A process the server ships, such as Agile. The server refuses a change to it |
| Inherited process | A copy of a system process that you can change |
| Reference name | The name the server uses for a field in its interface for programs, such as `Custom.FormalNumber` |
| Build service | The account the project's pipelines run as, `<project> Build Service (<collection>)` |
| Branch policy | A rule the server applies before a pull request can complete into a branch, such as a reviewer's approval |

## Prerequisites

- Membership of the project's Project Administrators group, which makes groups and changes members, policies, and permissions, and of Project Collection Administrators, which changes the process. To see your groups, open the collection's home page, select Collection Settings, then Security, and each group's Members tab.
- A token of your own account with the scopes Work Items (Read and write), Project and Team (Read), Code (Read and write), Build (Read), Identity (Read and manage), and Security (Manage), set in the terminal, as [Tokens](Tokens.md) gives. A token made for the loads lacks some of them. Keep this one in the terminal, and revoke it when the page is done.
- A terminal in cm-kit's workspace, as [Workspaces](Workspaces.md) gives.

## Steps

### Name The Groups In The Settings File (A/B)

The kit makes each group the settings file names that the project lacks. Where the team has a group by another name, put its name on the line in `<workspace-folder>\settings.toml`. Ask the lead which names to use. Where the lead keeps the names in the third column, leave the lines out.

| Group | Line | Name where the line is absent | Its members |
| --- | --- | --- | --- |
| Product owners | `approver_group` in the `work_tracking` section | `Product Owners` | The people who approve changes. `cm project setup` adds a rule that only this group can move a change into the approved state |
| Team lead group | `team_lead_group` in the `code` section | `Team Leads` | The team leads. The kit reads their approval of each pull request |
| Project lead group | `project_lead_group` in the `code` section | `Project Leads` | The project leads |
| Tag groups | `tag_groups` in the `code` section, a list | `["Build Engineers", "Configuration Management"]` | The build engineers, the lead, and the analysts, who tag releases. The kit gives each group `Read` and `Create tag` on each repository |
| DBA group | The `group` line of a `policies.required_reviewers` section, under Add The Policies Section | None | The database administrators, two at least, so one can approve the other's script |
| Decision group | The same, as `<decision-group>` | None | The chief engineer, and anyone the team names to decide with the chief engineer. Its vote approves each change to the decisions file |

The server shows a group's name two ways, `Team Leads` on the group's page and `[<project>]\Team Leads` in a policy and a vote. The settings file takes either.

### Add The Policies Section (A/B)

Add the `policies` section at the end of `settings.toml`, with the name the pull request pipeline is to have in place of `<pipeline>`, such as `<project> pull request build`. The pipeline need not exist yet. The section asks the server for one approval from a reviewer other than the author, with the votes cleared on a new push, and a work item linked to each pull request.

```toml
[policies]
build = "<pipeline>"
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

Where the team requires a merge type, add its lines, such as `allow_squash = true` with `allow_no_fast_forward`, `allow_rebase`, and `allow_rebase_merge` each `false` for a squash merge alone. [Settings File](../Reference/Settings-File.md) gives each line under Policies Section.

### Require A CM Reviewer On The Pipeline Files (B)

The gate runs from the pull request pipeline's file, so a change to that file can take the gate out of the build. Require the configuration management group's review of the pipeline files, so a change to them is seen before it completes. `<pull-requests-pipeline-file>` is the name of a pipeline file at the top of the repository. Add a section for each.

```toml
[[policies.required_reviewers]]
group = "Configuration Management"
filename_patterns = ["/<pull-requests-pipeline-file>"]
```

`cm pipeline policies` also reads the gate step in the pipeline file the Build policy names, and its `Gate step` row reads `absent` or `continues on error` where a change took the gate out.

### Read What The Project Lacks (A/B)

This run only reads the server.

PowerShell:

```powershell
cm project setup
```

Bash:

```bash
cm project setup
```

The first line names the process and the projects on it, such as `Process Agile Enhanced, on the projects <project>, Other`. The tables below it each have a Result column that reads `present` where the server has the item, `absent` where it lacks it, and `different` where it has it another way, and a Detail column that says what differs. The command exits 0 when each row reads `present`, and 1 otherwise.

| Table | Its rows |
| --- | --- |
| The first, with a Type column | Each work item type the settings file needs, and on each type the states, fields, and approval rule, such as `State Approved` or `Rule on Approved` |
| Groups | Each group the settings file names, and its membership of the project's Contributors group. The server refuses the vote of a person outside Contributors, so the kit puts each group in Contributors |
| Repository permissions | For each repository the settings file names, the permissions the tag groups, the build service, and Contributors need. A row also names a group or person with a right the team keeps from them, which reads `different` |

Where the first line names other projects, a state or field you add reaches them too. Where they are not to have it, give this project an inherited process of its own first, as the next paragraph gives, and run the command again.

Where the command prints `uses the system process <process>, which takes no change`, give the project an inherited process. Select Collection Settings at the bottom left of the collection's home page, then Process. Select the three dots beside the process the message names, then Create inherited process, type a name such as `<project> process`, and select Create process. Then select the process the message names, open its Projects tab, select the three dots beside your project, then Change process, choose the inherited process, and select Save. Run the command again.

### Add What Is Absent (A/B)

PowerShell:

```powershell
cm project setup --write
```

Bash:

```bash
cm project setup --write
```

Each row that read `absent` now reads `added`. The kit makes the groups first, so the approval rule can name the product owners' group in the same run. A field the kit makes is a text field, on the work item's page in a group named Configuration management. The rule it adds makes the server refuse a move into the approved state by anyone outside the product owners' group. The build service gets `Read` and `Contribute to pull requests` on each repository, which lets a build link a pull request and post the gate's status on it. A permission a group takes through another group reads `present`, and the kit leaves it. Rows that read `different` stay as they are, and the command exits 1 while one is left.

### Add The People To The Groups (A/B)

The kit makes the groups empty. Open the project, select Project settings at the bottom left, then Permissions. Open each group the kit made, select its Members tab, then Add, and add each person the lead names.

A person's own vote on their pull request does not count, so a group that approves pull requests needs a member besides the author. A person in a group the kit made is a member of Contributors through it. Add each other person who works in the repositories, such as a developer or a reviewer, to Contributors itself, under Project settings, then Permissions, then Contributors, then Members, then Add. A person outside the project's groups cannot open a Feature or vote on a pull request.

### Take Away The Rights The Kit Leaves (A/B)

A release tag comes from the tag groups alone, and the kit takes no right away. A Repository permissions row that reads `different` for `Create tag` or `Force push` names a holder with a right the team keeps from it, and its Detail column says where to take it away. On All Repositories, open Project settings, then Repositories, select All Repositories at the top of the list, then Security. On the repository, select the repository instead, then Security. Select the holder the row names, and set the permission to Not set. Leave it at Not set rather than Deny, since a build engineer is also in Contributors, and a Deny for Contributors stops the build engineer too.

Give `Bypass policies when completing pull requests` and `Bypass policies when pushing` to as few people as you can, since they skip the branch policies. A Project Collection Administrator keeps these rights whatever this page says.

Run `cm project setup` again. Each row reads `present`.

### Limit The Job Authorization Scope (A/B)

Limit each pipeline's build token to the project, so a build cannot reach another project's repositories. No kit page has these settings yet. The configuration management lead names them.

### Authorize The Repositories (A/B)

Allow each pipeline to read the repositories it checks out, and no others. No kit page has these settings yet. The configuration management lead names them.

### Write The Change Record Type Onto The Process (A/B)

Add the work item type the change records take. No kit page has this yet. The configuration management lead names the type and its fields.

### Read The Branch Policies (A/B)

PowerShell:

```powershell
cm pipeline policies
```

Bash:

```bash
cm pipeline policies
```

The first line reads `As of`, then the time the kit read the server. The table has a row for each policy the `policies` section asks for, on the integration branch of each repository the settings file names. The minimum number of reviewers, the work item linking, and the build always have a row. Then comes a `Gate step` row for each repository, then a row for each other policy on the branch, which reads `not stated`. The last line gives the path of the evidence file, `output/evidence/policies-` and the time.

### Add The Missing Branch Policies (A/B)

PowerShell:

```powershell
cm pipeline policies --write
```

Bash:

```bash
cm pipeline policies --write
```

Each row that read `absent` now reads `added`, on the integration branch alone. A rule that read `different` stays as the server has it. Change it on the branch's policies page, under Project settings, then Repositories, then the repository, then Policies, then the branch, or change the settings file's line where the server's value is the team's choice. The pull request pipeline does not exist yet, so the `Build` row and the `Gate step` row stay `absent`, and the command exits 1. [Pipelines](Pipelines.md) makes the pipeline and runs the command again.

### Publish The Manual As The Wiki (A/B)

Show cm-kit's manual as a wiki in the project, so the team reads it where it works. The server reads the pages from a repository of the project, so this needs the manual in one. On Alpha, push the clone of cm-kit to a repository of the project. On Bravo, commit the `docs` folder that came in the first transfer to a repository of the project. Then, on the server, open the project, then Overview, then Wiki, and select Publish code as wiki. In a project that has a wiki already, the choice is in the menu that opens from the wiki's name.

| Field | Value to choose |
| --- | --- |
| Repository | The repository with the manual |
| Branch | The branch the team reads the manual from |
| Folder | `/docs` |
| Wiki name | A name for the wiki, such as `Kit Manual` |

Select Publish. The server opens the wiki on the page named Manual. The wiki follows the `docs` folder on that branch, and the `.order` file in each folder sets the order of its pages.

### Tell The Lead (A/B)

Where another person is the configuration management lead, tell them the project is set up, with the names of the groups the kit made.

## Check

Run `cm project setup` again. Each row reads `present`, and the command exits 0.

Have a team member outside the product owners' group open a Feature and set its State to the approved state. The server refuses the save with the message the Failures table gives. Set the State back.

Have a member of the team lead group approve another person's pull request. The vote counts for the group, and the server gives no `VS800075`.

Once [Pipelines](Pipelines.md) has made the pipeline, `cm pipeline policies` reads each row `present` and exits 0. A row that reads `continues on error` is a gate step with `continueOnError: true`, which the pipeline engineer removes by a pull request.

## Failures

| Problem | Cause | Fix |
| --- | --- | --- |
| `uses the system process <process>, which takes no change` | The project is on a process the server ships | Give the project an inherited process, as Read What The Project Lacks gives, and run the command again |
| A rule row reads `absent` with `make the group [<project>]\<group> first` | The project had no group of the `approver_group` line's name when the run read the process | Run `cm project setup --write` again. The kit made the group in the run before |
| A rule row reads `different` and names another group | A rule of the process already limits the move to another group | Where that group is the team's approvers, set the `approver_group` line to its name. Otherwise change the rule's group under Collection Settings, then the process, then the work item type, then Rules |
| A field row reads `absent` with `a field of the server's own; the kit adds none` | The settings file names a field whose reference name does not start with `Custom.` | Run `cm record fields Feature`, which lists each field with its reference name, and correct the line |
| A Groups row reads `absent` with `the project has no Contributors` | The project's Contributors group was deleted or renamed | Make a group named Contributors with the permissions the Repository permissions rows name, and run the command again |
| A Repository permissions row reads `absent` with `the server has no user <project> Build Service (<collection>)` | The pipelines run as another build service, such as the collection's | Give that build service `Read` and `Contribute to pull requests` on the repository's Security page |
| A Repository permissions row reads `different` with `denied on the repository` | A person set Deny for the holder on the repository | Where the team wants the holder to have it, set it to Not set, and run the command again |
| `Settings file names no policies section` | The settings file has no `policies` section | Add it as Add The Policies Section gives |
| `Settings file names no policies.build; name the pipeline that validates pull requests` | The `policies` section has no `build` line | Add the line with the pipeline's name |
| `Settings file has no line policies.`, then a line's name | A line in the section is misspelled | Compare it with the lines [Settings File](../Reference/Settings-File.md) gives |
| A policy row reads `absent` with `make the group [<project>]\<group> first` | The project has no group of a `required_reviewers` section's name | Run `cm project setup --write`, which makes it, and run `cm pipeline policies --write` again |
| `Repository <repository> has no branch <integration-branch>; check code.integration_branch` | The `integration_branch` line is misspelled, or the branch is gone | Correct the line to the branch's name on the server's Branches page |
| `refused the credential (403)` on a run with `--write` | Your account lacks the right. A process change needs Project Collection Administrators, and a group, a member, or a permission needs Project Administrators | Have the right added, and run the command again. What the run added before the refusal stays |
| `refused the credential (401)` | The token has expired, or lacks a scope | Make a token with the scopes under Prerequisites, and set the variable again |
| `The field 'State' contains the value 'Approved' that is not in the list of supported values` | The person who saved the change is outside the product owners' group | Add the person to the group, or have a product owner make the move |
| A new pull request's `Require a merge strategy` row reads rejected | The settings file requires a squash merge, and no merge type is chosen until completion | Choose Squash commit as the merge type when you complete the pull request |
| A vote given before the voter joined a group does not count for it | The server reads a voter's groups when the vote is cast | Have the voter reset the vote and approve again |
| The wiki opens on a page other than Manual | The folder in the form was the repository's top folder | Unpublish the wiki from its menu and publish it again with the folder `/docs` |
